"""LOCAL-0802: the thread lists every meaning its sentences point at, once."""

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import GrammarValue, Sentence
from app.models.enums import GlossStatus
from tests.factories import make_lexeme, make_sense
from tests.fakes import FakeLLM
from tests.test_conversations import new_chat, signed_in_with
from tests.test_gloss_match import gloss
from tests.test_send_message import messages_of, send


async def test_two_sentences_sharing_a_sense_list_it_once(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('La verdad. La verdad.')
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
    user_language_id = (await client.get('/api/me')).json()['current_language']['id']
    word = {'start': 3, 'end': 9, 'gloss': 'truth', 'lexeme': verdad.id, 'sense': truth.id}
    for position in (0, 1):
        session.add(
            Sentence(
                language_code='es',
                text='La verdad.',
                translation='The truth.',
                message_id=partner.id,
                user_language_id=user_language_id,
                position=position,
                model='m',
                prompt_version='v',
                segments=[{'id': 's1', 'gloss': 'the truth', 'feats': {}, 'words': [word]}],
            )
        )
    partner.gloss_status = GlossStatus.done
    partner.new_terms = []
    await session.flush()

    thread = (await client.get(f'/api/conversations/{chat["id"]}')).json()

    assert thread['senses'] == [
        {
            'id': truth.id,
            'lexeme_id': verdad.id,
            'lemma': 'verdad',
            'upos': 'NOUN',
            'noun_class_hint': 'la',
            'glosses': ['truth', 'fact'],
            'saved': False,
        }
    ]


async def test_a_thread_without_glossed_replies_has_no_senses(
    client: AsyncClient, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)

    thread = (await client.get(f'/api/conversations/{chat["id"]}')).json()

    assert thread['senses'] == []
