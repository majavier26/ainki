import unicodedata
import uuid
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Sentence, UserLanguage
from app.models.enums import Cefr
from tests.factories import make_conversation, make_message, make_user


async def make_user_language(session: AsyncSession) -> UserLanguage:
    user = await make_user(session)
    user_language = UserLanguage(user_id=user.id, language_code='es', level=Cefr.A2)
    session.add(user_language)
    await session.flush()
    return user_language


def sentence(**overrides: Any) -> Sentence:
    fields: dict[str, Any] = {
        'language_code': 'es',
        'text': 'Le echo mucho de menos.',
        'position': 0,
        'model': 'claude-test',
        'prompt_version': 'test-1',
        **overrides,
    }
    return Sentence(**fields)


async def test_sentence_with_two_sources_is_rejected(session: AsyncSession) -> None:
    user_language = await make_user_language(session)
    session.add(
        sentence(
            message_id=uuid.uuid4(),
            article_id=uuid.uuid4(),
            paragraph=2,
            user_language_id=user_language.id,
        )
    )
    with pytest.raises(IntegrityError, match='ck_sentences_one_source'):
        await session.flush()


async def test_sentence_in_nfd_is_rejected(session: AsyncSession) -> None:
    session.add(sentence(text=unicodedata.normalize('NFD', 'andén')))
    with pytest.raises(IntegrityError, match='ck_sentences_text_is_nfc'):
        await session.flush()


async def test_duplicate_message_position_is_rejected(session: AsyncSession) -> None:
    user_language = await make_user_language(session)
    # A real message: sentences.message_id has a foreign key since 0005
    message = await make_message(session, await make_conversation(session, user_language))
    message_id = message.id
    session.add(sentence(message_id=message_id, user_language_id=user_language.id))
    await session.flush()

    session.add(sentence(message_id=message_id, user_language_id=user_language.id))
    with pytest.raises(IntegrityError, match='uq_sentences_message_id_position'):
        await session.flush()


async def test_chat_sentence_without_user_language_is_rejected(session: AsyncSession) -> None:
    session.add(sentence(message_id=uuid.uuid4()))
    with pytest.raises(IntegrityError, match='ck_sentences_chat_is_private'):
        await session.flush()


async def test_two_shared_sentences_with_no_source_are_accepted(session: AsyncSession) -> None:
    session.add_all([sentence(), sentence()])
    await session.flush()
