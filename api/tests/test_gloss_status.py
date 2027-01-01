"""LOCAL-0706: messages.gloss_status, starting the gloss job, re-running it on read, and the
thread's sentences and new words."""

from collections.abc import Coroutine
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.gloss import job
from app.models import GrammarValue, Message, Sentence
from app.models.enums import GlossStatus, MessageRole
from tests.factories import make_conversation, make_lexeme, make_message, make_sense, make_user
from tests.factories import make_user_language as make_row
from tests.fakes import FakeLLM
from tests.test_conversations import new_chat, signed_in_with
from tests.test_gloss_match import gloss
from tests.test_send_message import messages_of, send

Jobs = list[Coroutine[Any, Any, None]]


def forget_gloss_jobs(gloss_jobs: Jobs) -> None:
    for started in gloss_jobs:
        started.close()
    gloss_jobs.clear()
    job._glossing.clear()


async def test_a_partner_message_without_a_status_is_rejected(session: AsyncSession) -> None:
    conversation = await make_conversation(
        session, await make_row(session, await make_user(session))
    )
    with pytest.raises(IntegrityError, match='partner_has_gloss_status'):
        await make_message(session, conversation, role=MessageRole.partner, gloss_status=None)


async def test_a_learner_message_with_a_status_is_rejected(session: AsyncSession) -> None:
    conversation = await make_conversation(
        session, await make_row(session, await make_user(session))
    )
    with pytest.raises(IntegrityError, match='partner_has_gloss_status'):
        await make_message(session, conversation, gloss_status=GlossStatus.pending)


async def test_a_saved_reply_is_pending_and_starts_the_gloss_job(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM, gloss_jobs: Jobs
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Hola!')

    await send(client, chat['id'], 'Hola')

    learner, partner = await messages_of(session, chat['id'])
    assert learner.gloss_status is None
    assert partner.gloss_status == GlossStatus.pending
    assert len(gloss_jobs) == 1


async def pending_reply(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM, age: timedelta
) -> Any:
    """A chat whose reply has been pending for age, with its gloss job forgotten."""
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Hola!')
    await send(client, chat['id'], 'Hola')
    _, partner = await messages_of(session, chat['id'])
    await session.execute(
        update(Message).where(Message.id == partner.id).values(created_at=func.now() - age)
    )
    return chat


async def test_a_reply_pending_for_two_minutes_is_glossed_again_once(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM, gloss_jobs: Jobs
) -> None:
    chat = await pending_reply(client, session, llm, timedelta(minutes=2))
    forget_gloss_jobs(gloss_jobs)  # the job started by the reply was lost

    await client.get(f'/api/conversations/{chat["id"]}')
    await client.get(f'/api/conversations/{chat["id"]}')  # the job is still running

    assert len(gloss_jobs) == 1


async def test_a_reply_pending_for_a_few_seconds_is_left_alone(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM, gloss_jobs: Jobs
) -> None:
    chat = await pending_reply(client, session, llm, timedelta(seconds=5))
    forget_gloss_jobs(gloss_jobs)

    await client.get(f'/api/conversations/{chat["id"]}')

    assert gloss_jobs == []


async def test_the_thread_returns_sentences_in_order_and_new_words(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('La verdad. Es seria.')
    await send(client, chat['id'], 'Hola')
    _, partner = await messages_of(session, chat['id'])
    fem = await session.scalar(
        select(GrammarValue.id).where(
            GrammarValue.language_code == 'es', GrammarValue.ud_value == 'Fem'
        )
    )
    verdad = await make_lexeme(session, lemma='verdad', upos='NOUN', noun_class_id=fem)
    truth = await make_sense(session, verdad)
    await gloss(session, truth, 'truth', 'fact')
    ser = await make_lexeme(session, lemma='ser', upos='VERB')
    be = await make_sense(session, ser)
    await gloss(session, be, 'be')
    user_language_id = (await client.get('/api/me')).json()['current_language']['id']

    def sentence(position: int, text: str, lexeme: int, sense: int, gloss_: str) -> Sentence:
        word = {
            'start': 0,
            'end': 2,
            'gloss': gloss_,
            'lexeme': lexeme,
            'sense': sense,
            'feats': {},
        }
        return Sentence(
            language_code='es',
            text=text,
            translation='x',
            message_id=partner.id,
            user_language_id=user_language_id,
            position=position,
            model='m',
            prompt_version='v',
            segments=[{'id': 's1', 'gloss': gloss_, 'feats': {}, 'words': [word]}],
        )

    second = sentence(1, 'Es seria.', ser.id, be.id, 'is')
    first = sentence(0, 'La verdad.', verdad.id, truth.id, 'the truth')
    session.add_all([second, first])
    partner.gloss_status = GlossStatus.done
    partner.new_terms = [
        {'lexeme': verdad.id, 'sense': truth.id},
        {'lexeme': ser.id, 'sense': be.id},
    ]
    await session.flush()

    thread = (await client.get(f'/api/conversations/{chat["id"]}')).json()

    learner_out, partner_out = thread['messages']
    assert 'gloss_status' not in learner_out and 'sentences' not in learner_out
    assert partner_out['gloss_status'] == 'done'
    assert [s['position'] for s in partner_out['sentences']] == [0, 1]
    assert [s['text'] for s in partner_out['sentences']] == ['La verdad.', 'Es seria.']
    assert 'null' not in str(partner_out['sentences'])
    assert partner_out['sentences'][0]['segments'][0]['words'][0]['lexeme'] == verdad.id
    assert partner_out['new_terms'] == [
        {
            'lexeme': verdad.id,
            'sense': truth.id,
            'sentence': first.id,
            'lemma': 'verdad',
            'hint': 'la',
            'gloss': 'truth',
        },
        {'lexeme': ser.id, 'sense': be.id, 'sentence': second.id, 'lemma': 'ser', 'gloss': 'be'},
    ]


async def test_a_pending_reply_has_no_sentences_yet(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Hola!')
    await send(client, chat['id'], 'Hola')

    _, partner_out = (await client.get(f'/api/conversations/{chat["id"]}')).json()['messages']

    assert partner_out['gloss_status'] == 'pending'
    assert 'sentences' not in partner_out and 'new_terms' not in partner_out
