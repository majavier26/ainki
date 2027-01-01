"""S1-04: the correction job, with hand-written answers and the real Spanish tagger, the
thread's correction and Explain my mistake."""

import json
import logging
import uuid
from collections.abc import AsyncIterator, Coroutine
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.corrections import build_better, check_answer, correct_message, split_words
from app.db import SessionFactory
from app.llm import LLMError
from app.models import Conversation, Correction, CorrectionItem, GrammarPoint, Message
from app.models.enums import CorrectionOp, MessageRole
from app.prompts.correction import (
    Change,
    CorrectionAnswer,
    CorrectionRequest,
    OfferedRule,
    OfferedTopic,
)
from app.settings import Settings
from tests.conftest import OTHER_ALLOWED_EMAIL
from tests.factories import make_conversation, make_message, make_user, make_user_language
from tests.fakes import FakeLLM
from tests.test_conversations import new_chat, signed_in_with
from tests.test_send_message import send

FIXTURES = Path(__file__).parent / 'fixtures/llm/correction'
YO_QUIERO = 'Yo quiero que visito Kioto y Tokio.'


async def rule_id(session: AsyncSession, name: str, topic: bool = False) -> int:
    found = await session.scalar(
        select(GrammarPoint.id).where(
            GrammarPoint.language_code == 'es',
            GrammarPoint.name == name,
            GrammarPoint.parent_id.is_(None) if topic else GrammarPoint.parent_id.is_not(None),
        )
    )
    assert found is not None, name
    return found


async def recorded(session: AsyncSession, name: str) -> CorrectionAnswer:
    """A fixture, with rules and topics named by their text replaced with their ids."""
    data = json.loads((FIXTURES / f'{name}.json').read_text(encoding='utf-8'))
    for change in data['changes']:
        if isinstance(change.get('rule'), str):
            change['rule'] = await rule_id(session, change['rule'])
        new_rule = change.get('new_rule') or {}
        if isinstance(new_rule.get('topic'), str):
            new_rule['topic'] = await rule_id(session, new_rule['topic'], topic=True)
    return CorrectionAnswer.model_validate(data)


@pytest.fixture
def session_factory(session: AsyncSession) -> SessionFactory:
    @asynccontextmanager
    async def factory() -> AsyncIterator[AsyncSession]:
        yield session

    return factory


async def learner_message(
    session: AsyncSession, body: str = YO_QUIERO, language: str = 'es'
) -> uuid.UUID:
    """The message's id: the job's rollback expires the objects in the session."""
    user = await make_user(session)
    user_language = await make_user_language(session, user, language_code=language)
    conversation = await make_conversation(session, user_language)
    await make_message(
        session, conversation, role=MessageRole.partner, body='¿Qué ciudades quieres visitar?'
    )
    message = await make_message(session, conversation, body=body)
    # Committed (a savepoint in tests), so a failed job's rollback keeps it
    await session.commit()
    return message.id


async def run(
    message: uuid.UUID, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    await correct_message(message, llm=llm, settings=settings, session_factory=session_factory)


async def items_of(session: AsyncSession, message: uuid.UUID) -> list[CorrectionItem]:
    rows = await session.scalars(
        select(CorrectionItem)
        .where(CorrectionItem.correction_id == message)
        .order_by(CorrectionItem.position)
    )
    return list(rows)


async def corrections_count(session: AsyncSession) -> int | None:
    return await session.scalar(select(func.count()).select_from(Correction))


# The job


async def test_yo_quiero_saves_the_items_and_builds_better(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session)
    llm.answer(await recorded(session, 'yo_quiero'))

    await run(message, llm, settings, session_factory)

    correction = await session.get(Correction, message)
    assert correction is not None
    assert correction.better == 'Quiero visitar Kioto y Tokio.'
    assert correction.model == 'claude-haiku-5-5'
    assert correction.prompt_version == 'correction-v1'
    assert correction.explained_at is None
    yo, que_visito = await items_of(session, message)
    assert yo.operation == CorrectionOp.unnecessary
    assert YO_QUIERO[yo.start : yo.end] == 'Yo' == yo.original
    assert (yo.better_start, yo.better_end) == (0, 0)
    assert yo.replacement == ''
    assert yo.mistake_type_id == 7  # naturalness
    assert que_visito.operation == CorrectionOp.replaced
    assert YO_QUIERO[que_visito.start : que_visito.end] == 'que visito' == que_visito.original
    assert correction.better[que_visito.better_start : que_visito.better_end] == 'visitar'
    assert que_visito.mistake_type_id == 1  # form
    assert que_visito.grammar_point_id == await rule_id(
        session, 'After querer with the same subject, use the infinitive, not que + verb'
    )
    assert que_visito.note.startswith('After "quiero"')


async def test_the_prompt_numbers_the_words_and_offers_the_rules(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session)
    llm.answer(await recorded(session, 'natural'))

    await run(message, llm, settings, session_factory)

    call = llm.calls[-1]
    assert call['model'] == 'claude-haiku-5-5'
    assert call['effort'] == 'low'
    assert 'learning Spanish at CEFR level B1' in call['system']
    document = json.loads(call['messages'][0]['content'])
    assert document['context'] == '¿Qué ciudades quieres visitar?'
    assert [w['text'] for w in document['message']['words']] == [
        'Yo',
        'quiero',
        'que',
        'visito',
        'Kioto',
        'y',
        'Tokio',
        '.',
    ]
    assert document['message']['words'][0] == {'w': 1, 'text': 'Yo'}
    assert len(document['mistake_types']) == 7
    topics = {t['name']: t for t in document['topics']}
    assert set(topics) >= {'Personal a', 'Subjunctive triggers', 'Articles'}
    assert {r['type'] for r in topics['Subjunctive triggers']['rules']} == {'form'}


async def test_a_natural_message_saves_nothing(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session, 'Quiero visitar Kioto y Tokio.')
    llm.answer(await recorded(session, 'natural'))

    await run(message, llm, settings, session_factory)

    assert await session.get(Correction, message) is None


@pytest.mark.parametrize('fixture', ['overlap', 'unknown_rule'])
async def test_a_broken_answer_is_refused_and_saves_nothing(
    fixture: str,
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    message = await learner_message(session)
    llm.answer(await recorded(session, fixture))

    with caplog.at_level(logging.WARNING, logger='app.corrections'):
        await run(message, llm, settings, session_factory)

    assert await session.get(Correction, message) is None
    assert len(llm.calls) == 1  # one attempt only
    assert 'CorrectionRuleError' in caplog.text


async def test_a_model_error_saves_nothing(
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    message = await learner_message(session)
    llm.answer(LLMError('Claude declined to answer'))

    with caplog.at_level(logging.WARNING, logger='app.corrections'):
        await run(message, llm, settings, session_factory)

    assert await session.get(Correction, message) is None
    assert 'Claude declined to answer' in caplog.text


async def test_a_second_run_adds_no_row(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session)
    llm.answer(await recorded(session, 'yo_quiero'))
    await run(message, llm, settings, session_factory)
    before = await corrections_count(session)

    await run(message, llm, settings, session_factory)  # nothing queued: it mustn't ask

    assert await corrections_count(session) == before
    assert len(await items_of(session, message)) == 2
    assert len(llm.calls) == 1


async def test_a_partner_message_is_never_corrected(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    user_language = await make_user_language(session, await make_user(session))
    conversation = await make_conversation(session, user_language)
    partner = await make_message(session, conversation, role=MessageRole.partner, body='Hola.')
    partner_id = partner.id
    await session.commit()

    await run(partner_id, llm, settings, session_factory)

    assert llm.calls == []
    assert await session.get(Correction, partner_id) is None


async def test_a_language_without_a_tagger_splits_words_and_counts_utf16(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    # 😀 is one code point and two UTF-16 units: positions after it move by one
    body = '😀 I want go home.'
    message = await learner_message(session, body, language='en')
    llm.answer(
        CorrectionAnswer(
            natural=False,
            changes=[
                Change(
                    operation='missing',
                    first=4,
                    replacement='to',
                    type='spelling',
                    note='"want" needs "to" before "go".',
                )
            ],
        )
    )

    await run(message, llm, settings, session_factory)

    document = json.loads(llm.calls[-1]['messages'][0]['content'])
    assert [w['text'] for w in document['message']['words']] == [
        '😀',
        'I',
        'want',
        'go',
        'home',
        '.',
    ]
    correction = await session.get(Correction, message)
    assert correction is not None
    assert correction.better == '😀 I want to go home.'
    (item,) = await items_of(session, message)
    assert (item.start, item.end) == (10, 10)  # before "go", in UTF-16 units
    assert (item.better_start, item.better_end) == (10, 12)
    assert item.grammar_point_id is None  # spelling may have no rule


# Building better


def change(operation: str, first: int, last: int | None = None, replacement: str = '') -> Change:
    return Change.model_validate(
        {
            'operation': operation,
            'first': first,
            'last': last,
            'replacement': replacement,
            'type': 'spelling',
            'note': 'A note.',
        }
    )


def better_of(body: str, *changes: Change) -> tuple[str, list[tuple[str, str]]]:
    """better, and each change's (what I wrote there, what better has there)."""
    words = split_words(body)
    request = CorrectionRequest(system='', content='', words=words, topics=[])
    checked = check_answer(request, CorrectionAnswer(natural=False, changes=list(changes)))
    better, placed = build_better(body, words, checked)
    return better, [(body[p.start : p.end], better[p.better_start : p.better_end]) for p in placed]


def test_replaced_swaps_the_words() -> None:
    assert better_of('Yo quiero que visito Kioto.', change('replaced', 3, 4, 'visitar')) == (
        'Yo quiero visitar Kioto.',
        [('que visito', 'visitar')],
    )


def test_unnecessary_removes_the_words_and_the_space_after_them() -> None:
    assert better_of('Yo quiero mucho café.', change('unnecessary', 3, 3)) == (
        'Yo quiero café.',
        [('mucho', '')],
    )


def test_unnecessary_at_the_end_removes_the_space_before_them() -> None:
    assert better_of('Quiero café ya', change('unnecessary', 3, 3)) == (
        'Quiero café',
        [('ya', '')],
    )
    assert better_of('Quiero café ya.', change('unnecessary', 3, 3))[0] == 'Quiero café.'


def test_missing_at_the_start_puts_the_words_and_a_space_first() -> None:
    assert better_of('visito Kioto.', change('missing', 1, replacement='Yo')) == (
        'Yo visito Kioto.',
        [('', 'Yo')],
    )


def test_missing_at_the_end_puts_a_space_then_the_words() -> None:
    assert better_of('Quiero ir', change('missing', 3, replacement='mañana')) == (
        'Quiero ir mañana',
        [('', 'mañana')],
    )


def test_missing_before_the_full_stop_keeps_the_stop_joined() -> None:
    assert better_of('Quiero ir.', change('missing', 3, replacement='mañana'))[0] == (
        'Quiero ir mañana.'
    )


def test_several_changes_apply_in_text_order() -> None:
    assert better_of(
        'yo quiero que visito Kioto Tokio.',
        change('unnecessary', 1, 1),
        change('missing', 6, replacement='y'),
        change('replaced', 3, 4, 'visitar'),
    ) == (
        'quiero visitar Kioto y Tokio.',
        [('yo', ''), ('que visito', 'visitar'), ('', 'y')],
    )


def test_a_capital_at_the_start_is_kept() -> None:
    assert better_of('Yo quiero café.', change('unnecessary', 1, 1))[0] == 'Quiero café.'


def test_a_text_without_spaces_gets_none() -> None:
    assert better_of('猫が好き。', change('missing', 2, replacement='です'))[0] == '猫が好きです。'


def rule_change(**fields: Any) -> Change:
    return Change.model_validate(
        {
            'operation': 'replaced',
            'first': 1,
            'last': 1,
            'replacement': 'x',
            'type': 'form',
            'note': 'n',
            **fields,
        }
    )


@pytest.mark.parametrize(
    ('fields', 'error'),
    [
        ({}, 'no rule'),
        ({'rule': 1, 'new_rule': {'topic': 10, 'name': 'r'}}, 'both'),
        ({'rule': 2}, 'not offered'),
        ({'new_rule': {'topic': 11, 'name': 'r'}}, 'topic 11 was not offered'),
        ({'new_rule': {'topic': 10, 'topic_name': 't', 'name': 'r'}}, 'exactly one'),
        ({'new_rule': {'name': 'r'}}, 'exactly one'),
        ({'rule': 1, 'first': 3, 'last': 3}, 'not in the message'),
        ({'rule': 1, 'first': 2, 'last': 1}, 'not in the message'),
        ({'rule': 1, 'replacement': '  '}, 'no replacement'),
        ({'rule': 1, 'note': ' '}, 'empty note'),
    ],
)
def test_the_server_checks_every_rule(fields: dict[str, Any], error: str) -> None:
    words = split_words('Hola amigo')
    request = CorrectionRequest(
        system='',
        content='',
        words=words,
        topics=[OfferedTopic(10, 'Topic', [OfferedRule(1, 'Rule', 'form')])],
    )
    with pytest.raises(Exception, match=error):
        check_answer(request, CorrectionAnswer(natural=False, changes=[rule_change(**fields)]))


def test_natural_with_changes_is_refused() -> None:
    request = CorrectionRequest(system='', content='', words=split_words('Hola'), topics=[])
    answer = CorrectionAnswer(natural=True, changes=[change('unnecessary', 1, 1)])
    with pytest.raises(Exception, match='natural'):
        check_answer(request, answer)


# Through the send route and the thread


async def test_a_send_starts_one_correction_and_a_retry_none(
    client: AsyncClient, llm: FakeLLM, correction_jobs: list[Coroutine[Any, Any, None]]
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    message_id = str(uuid.uuid4())
    llm.reply('¡Qué bien!', fail_after=1)  # the reply fails, so Retry is allowed
    llm.reply('¡Qué bien!')

    await send(client, chat['id'], YO_QUIERO, message_id)
    await send(client, chat['id'], YO_QUIERO, message_id)

    assert len(correction_jobs) == 1


async def test_a_model_error_still_saves_the_reply(
    client: AsyncClient,
    session: AsyncSession,
    llm: FakeLLM,
    correction_jobs: list[Coroutine[Any, Any, None]],
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Qué bien!')
    llm.answer(LLMError('Claude API error: overloaded'))

    await send(client, chat['id'], YO_QUIERO)
    await correction_jobs.pop()

    roles = [
        m.role
        for m in await session.scalars(select(Message).where(Message.conversation_id == chat['id']))
    ]
    assert sorted(roles) == [MessageRole.learner, MessageRole.partner]
    assert await corrections_count(session) == 0


async def test_the_thread_carries_the_correction_with_its_items(
    client: AsyncClient,
    session: AsyncSession,
    llm: FakeLLM,
    correction_jobs: list[Coroutine[Any, Any, None]],
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Qué bien!')
    llm.answer(await recorded(session, 'yo_quiero'))
    await send(client, chat['id'], YO_QUIERO)
    await correction_jobs.pop()

    thread = (await client.get(f'/api/conversations/{chat["id"]}')).json()

    learner, partner = thread['messages']
    assert 'correction' not in partner
    correction = learner['correction']
    assert correction['better'] == 'Quiero visitar Kioto y Tokio.'
    assert correction['explained'] is False
    yo, que_visito = correction['items']
    assert yo == {
        'operation': 'unnecessary',
        'start': 0,
        'end': 2,
        'better_start': 0,
        'better_end': 0,
        'original': 'Yo',
        'replacement': '',
        'mistake_type': 'naturalness',
        'topic': 'Subject pronouns',
        'rule': 'Leave out a subject pronoun the verb already shows',
        'note': yo['note'],
    }
    assert que_visito['topic'] == 'Subjunctive triggers'
    assert que_visito['rule'].startswith('After querer')


async def test_a_natural_message_has_no_correction_key(
    client: AsyncClient,
    session: AsyncSession,
    llm: FakeLLM,
    correction_jobs: list[Coroutine[Any, Any, None]],
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Qué bien!')
    llm.answer(await recorded(session, 'natural'))
    await send(client, chat['id'], 'Quiero visitar Kioto y Tokio.')
    await correction_jobs.pop()

    thread = (await client.get(f'/api/conversations/{chat["id"]}')).json()

    assert all('correction' not in m for m in thread['messages'])


# Explain my mistake


async def corrected_chat(
    client: AsyncClient,
    session: AsyncSession,
    llm: FakeLLM,
    correction_jobs: list[Coroutine[Any, Any, None]],
) -> str:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Qué bien!')
    llm.answer(await recorded(session, 'yo_quiero'))
    message_id = str(uuid.uuid4())
    await send(client, chat['id'], YO_QUIERO, message_id)
    await correction_jobs.pop()
    return message_id


async def test_the_first_explained_sets_explained_at_and_a_second_keeps_it(
    client: AsyncClient,
    session: AsyncSession,
    llm: FakeLLM,
    correction_jobs: list[Coroutine[Any, Any, None]],
) -> None:
    message_id = await corrected_chat(client, session, llm, correction_jobs)

    first = await client.post(f'/api/messages/{message_id}/correction/explained', json={})
    correction = await session.get(Correction, uuid.UUID(message_id))
    assert correction is not None
    await session.refresh(correction)
    explained_at = correction.explained_at
    second = await client.post(f'/api/messages/{message_id}/correction/explained', json={})
    await session.refresh(correction)

    assert first.status_code == second.status_code == 204
    assert explained_at is not None
    assert correction.explained_at == explained_at


async def test_explained_answers_404_without_a_correction_or_for_someone_else(
    client: AsyncClient, session: AsyncSession
) -> None:
    stranger = await make_user(session, email=OTHER_ALLOWED_EMAIL)
    conversation = await make_conversation(session, await make_user_language(session, stranger))
    theirs = await make_message(session, conversation, body=YO_QUIERO)
    session.add(
        Correction(
            message_id=theirs.id, better='x', model='claude-test', prompt_version='correction-v1'
        )
    )
    await signed_in_with(client, 'es')
    mine = await make_message(session, await new_conversation_of_mine(client, session))

    someone_else = await client.post(f'/api/messages/{theirs.id}/correction/explained', json={})
    no_correction = await client.post(f'/api/messages/{mine.id}/correction/explained', json={})
    unknown = await client.post(f'/api/messages/{uuid.uuid4()}/correction/explained', json={})

    assert someone_else.status_code == no_correction.status_code == unknown.status_code == 404


async def new_conversation_of_mine(client: AsyncClient, session: AsyncSession) -> Conversation:
    chat = await new_chat(client)
    found = await session.get(Conversation, uuid.UUID(chat['id']))
    assert found is not None
    return found
