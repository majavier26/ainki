"""LOCAL-1002: saving a word from a chat makes one note with two cards, however often I tap."""

import uuid
from datetime import UTC, datetime
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Card, Conversation, GrammarValue, Lexeme, LexemeSense, Note, Sentence
from app.models.enums import CardState, GlossStatus, MessageRole, NoteSource
from tests.conftest import OTHER_ALLOWED_EMAIL
from tests.factories import (
    make_conversation,
    make_lexeme,
    make_message,
    make_sense,
    make_user,
    make_user_language,
)
from tests.test_conversations import signed_in_with
from tests.test_gloss_match import gloss

TEXT = 'El andén está lleno.'


async def chat_sentence(
    session: AsyncSession, conversation: Conversation, anden: Lexeme, sense: LexemeSense
) -> Sentence:
    """El andén está lleno, with andén pointing at one of its meanings."""
    message = await make_message(
        session, conversation, role=MessageRole.partner, body=TEXT, new_terms=[]
    )
    message.gloss_status = GlossStatus.done
    segments: list[dict[str, Any]] = [
        {
            'id': 's1',
            'gloss': 'the platform',
            'feats': {},
            'words': [
                {'start': 0, 'end': 2, 'gloss': 'the', 'feats': {}},
                {'start': 3, 'end': 8, 'gloss': 'platform', 'lexeme': anden.id, 'sense': sense.id},
            ],
        },
        {
            'id': 's2',
            'gloss': 'is full',
            'feats': {},
            'words': [{'start': 9, 'end': 19, 'gloss': 'is full', 'feats': {}}],
        },
    ]
    sentence = Sentence(
        language_code='es',
        text=TEXT,
        translation='The platform is full.',
        message_id=message.id,
        user_language_id=conversation.user_language_id,
        position=0,
        model='m',
        prompt_version='v',
        segments=segments,
    )
    session.add(sentence)
    await session.flush()
    return sentence


async def andén(session: AsyncSession) -> tuple[Lexeme, LexemeSense, LexemeSense]:
    masc = await session.scalar(
        select(GrammarValue.id).where(
            GrammarValue.language_code == 'es', GrammarValue.ud_value == 'Masc'
        )
    )
    anden = await make_lexeme(session, lemma='andén', upos='NOUN', noun_class_id=masc)
    platform = await make_sense(session, anden)
    await gloss(session, platform, 'platform', 'station platform')
    quay = await make_sense(session, anden, sense_order=2)
    await gloss(session, quay, 'quay')
    return anden, platform, quay


async def setup(
    client: AsyncClient, session: AsyncSession
) -> tuple[Sentence, Lexeme, LexemeSense, LexemeSense]:
    (spanish,) = await signed_in_with(client, 'es')
    user_language = uuid.UUID(spanish['id'])
    conversation = Conversation(user_language_id=user_language, title='Trenes')
    session.add(conversation)
    await session.flush()
    anden, platform, quay = await andén(session)
    return await chat_sentence(session, conversation, anden, platform), anden, platform, quay


def body(sentence: Sentence, lexeme: Lexeme, sense: LexemeSense) -> dict[str, int]:
    return {'sentence_id': sentence.id, 'lexeme_id': lexeme.id, 'sense_id': sense.id}


async def notes(session: AsyncSession) -> list[Note]:
    return list((await session.scalars(select(Note).order_by(Note.created_at))).all())


async def cards(session: AsyncSession) -> list[Card]:
    return list((await session.scalars(select(Card).order_by(Card.direction))).all())


async def test_saving_a_word_makes_a_note_with_two_new_cards(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, anden, platform, _ = await setup(client, session)
    res = await client.post('/api/notes', json=body(sentence, anden, platform))

    assert res.status_code == 201
    (note,) = await notes(session)
    assert res.json() == {
        'id': str(note.id),
        'front': 'el andén',
        'back': 'platform, station platform',
    }
    assert (note.lexeme_id, note.sense_id, note.example_sentence_id) == (
        anden.id,
        platform.id,
        sentence.id,
    )
    assert (note.source, note.source_message_id) == (NoteSource.chat, sentence.message_id)
    assert note.user_language_id == sentence.user_language_id
    made = await cards(session)
    assert [(c.direction, c.state, c.note_id) for c in made] == [
        ('recognize', CardState.new, note.id),
        ('produce', CardState.new, note.id),
    ]
    assert all(c.due_at <= datetime.now(UTC) for c in made)


async def test_saving_it_again_answers_200_with_the_same_note(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, anden, platform, _ = await setup(client, session)
    first = await client.post('/api/notes', json=body(sentence, anden, platform))

    again = await client.post('/api/notes', json=body(sentence, anden, platform))

    assert again.status_code == 200
    assert again.json() == first.json()
    assert len(await notes(session)) == 1
    assert len(await cards(session)) == 2


async def test_the_same_word_with_another_meaning_makes_a_second_note(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, anden, platform, quay = await setup(client, session)
    await client.post('/api/notes', json=body(sentence, anden, platform))

    res = await client.post('/api/notes', json=body(sentence, anden, quay))

    assert res.status_code == 201
    assert res.json()['back'] == 'quay'
    assert len(await notes(session)) == 2
    assert len(await cards(session)) == 4


async def test_someone_elses_sentence_answers_404(
    client: AsyncClient, session: AsyncSession
) -> None:
    _, anden, platform, _ = await setup(client, session)
    stranger = await make_user(session, email=OTHER_ALLOWED_EMAIL)
    theirs = await make_conversation(session, await make_user_language(session, stranger))
    their_sentence = await chat_sentence(session, theirs, anden, platform)

    res = await client.post('/api/notes', json=body(their_sentence, anden, platform))

    assert res.status_code == 404
    assert await notes(session) == []


async def test_a_word_or_meaning_not_in_the_sentence_answers_422(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, anden, platform, _ = await setup(client, session)
    tren = await make_lexeme(session, lemma='tren', upos='NOUN')
    train = await make_sense(session, tren)
    await gloss(session, train, 'train')

    for sent in (
        body(sentence, tren, train),  # not a word of the sentence
        body(sentence, anden, train),  # a meaning of another word
        {**body(sentence, anden, platform), 'front': 'x'},  # fields the server works out
    ):
        res = await client.post('/api/notes', json=sent)
        assert res.status_code == 422, sent
    assert await notes(session) == []


async def test_a_sentence_that_isnt_from_a_chat_answers_422(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, anden, platform, _ = await setup(client, session)
    typed = Sentence(
        language_code='es',
        text=TEXT,
        user_language_id=sentence.user_language_id,
        position=0,
        model='m',
        prompt_version='v',
        segments=sentence.segments,
    )
    session.add(typed)
    await session.flush()

    res = await client.post('/api/notes', json=body(typed, anden, platform))

    assert res.status_code == 422
    assert await notes(session) == []


async def test_a_meaning_with_no_gloss_in_my_language_answers_422(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, anden, _, _ = await setup(client, session)
    bare = await make_sense(session, anden, sense_order=3)

    res = await client.post('/api/notes', json=body(sentence, anden, bare))

    assert res.status_code == 422
    assert res.json()['detail'] == 'That meaning has no gloss in your language'


async def test_after_saving_the_threads_sense_is_saved(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, anden, platform, _ = await setup(client, session)
    conversation = await session.scalar(
        select(Conversation.id).where(Conversation.user_language_id == sentence.user_language_id)
    )

    def saved(thread: Any) -> dict[int, bool]:
        return {s['id']: s['saved'] for s in thread['senses']}

    before = (await client.get(f'/api/conversations/{conversation}')).json()
    await client.post('/api/notes', json=body(sentence, anden, platform))
    after = (await client.get(f'/api/conversations/{conversation}')).json()

    assert saved(before) == {platform.id: False}
    assert saved(after) == {platform.id: True}


async def test_saving_needs_sign_in(client: AsyncClient) -> None:
    res = await client.post('/api/notes', json={'sentence_id': 1, 'lexeme_id': 1, 'sense_id': 1})

    assert res.status_code == 401
