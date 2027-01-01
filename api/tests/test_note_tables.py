"""LOCAL-1001: the notes and cards tables enforce their own rules."""

import uuid
from typing import Any

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.functions import now

from app.models import Card, Conversation, Note, UserLanguage
from app.models.enums import CardDirection, NoteSource
from tests.factories import (
    make_conversation,
    make_lexeme,
    make_message,
    make_sense,
    make_user,
    make_user_language,
)


async def spanish(session: AsyncSession) -> UserLanguage:
    return await make_user_language(session, await make_user(session))


def note(user_language: UserLanguage, **overrides: Any) -> Note:
    fields: dict[str, Any] = {
        'user_language_id': user_language.id,
        'front': 'el andén',
        'back': 'platform',
        'source': NoteSource.manual,
        **overrides,
    }
    return Note(**fields)


async def word_note(session: AsyncSession, **overrides: Any) -> tuple[UserLanguage, dict[str, Any]]:
    user_language = await spanish(session)
    lexeme = await make_lexeme(session)
    sense = await make_sense(session, lexeme)
    fields = {'lexeme_id': lexeme.id, 'sense_id': sense.id, **overrides}
    session.add(note(user_language, **fields))
    await session.flush()
    return user_language, fields


async def test_a_second_live_word_note_is_rejected(session: AsyncSession) -> None:
    user_language, fields = await word_note(session)

    session.add(note(user_language, **fields))
    with pytest.raises(IntegrityError, match='ix_notes_user_language_id_lexeme_id_sense_id'):
        await session.flush()


async def test_a_word_note_whose_first_copy_is_deleted_is_accepted(session: AsyncSession) -> None:
    user_language, fields = await word_note(session, deleted_at=now())

    session.add(note(user_language, **fields))
    await session.flush()


async def test_the_same_sentence_front_in_another_case_is_rejected(session: AsyncSession) -> None:
    user_language = await spanish(session)
    session.add(note(user_language, front='Me da igual.', back="I don't mind."))
    await session.flush()

    session.add(note(user_language, front='me da IGUAL.', back="I don't care."))
    with pytest.raises(IntegrityError, match='ix_notes_user_language_id_lower_front'):
        await session.flush()


async def test_a_word_without_a_meaning_is_rejected(session: AsyncSession) -> None:
    user_language = await spanish(session)
    session.add(note(user_language, lexeme_id=(await make_lexeme(session)).id))
    with pytest.raises(IntegrityError, match='ck_notes_word_has_sense'):
        await session.flush()


async def test_a_chat_note_pointing_at_an_article_is_rejected(session: AsyncSession) -> None:
    user_language = await spanish(session)
    session.add(note(user_language, source=NoteSource.chat, source_article_id=uuid.uuid4()))
    with pytest.raises(IntegrityError, match='ck_notes_source_points_right'):
        await session.flush()


async def test_a_manual_note_pointing_at_a_message_is_rejected(session: AsyncSession) -> None:
    user_language = await spanish(session)
    message = await make_message(session, await make_conversation(session, user_language))
    session.add(note(user_language, source=NoteSource.manual, source_message_id=message.id))
    with pytest.raises(IntegrityError, match='ck_notes_source_points_right'):
        await session.flush()


async def test_deleting_the_chat_keeps_the_note(session: AsyncSession) -> None:
    user_language = await spanish(session)
    conversation = await make_conversation(session, user_language)
    message = await make_message(session, conversation)
    saved = note(user_language, source=NoteSource.chat, source_message_id=message.id)
    session.add(saved)
    await session.flush()
    note_id = saved.id

    await session.execute(delete(Conversation).where(Conversation.id == conversation.id))
    session.expunge_all()

    kept = await session.scalar(select(Note).where(Note.id == note_id))
    assert kept is not None
    assert kept.source_message_id is None


async def test_a_second_recognize_card_is_rejected(session: AsyncSession) -> None:
    user_language = await spanish(session)
    saved = note(user_language)
    session.add(saved)
    await session.flush()
    session.add(Card(note_id=saved.id, direction=CardDirection.recognize))
    await session.flush()

    session.add(Card(note_id=saved.id, direction=CardDirection.recognize))
    with pytest.raises(IntegrityError, match='uq_cards_note_id_direction'):
        await session.flush()
