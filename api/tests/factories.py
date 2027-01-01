from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation, Lexeme, LexemeSense, Message, User, UserLanguage
from app.models.enums import Cefr, GlossStatus, LexemeKind, MessageRole


async def make_user(session: AsyncSession, **overrides: Any) -> User:
    fields: dict[str, Any] = {
        'email': 'ian@example.com',
        'display_name': 'Ian',
        'timezone': 'Asia/Manila',
        'password_hash': 'not-a-real-hash',
        **overrides,
    }
    user = User(**fields)
    session.add(user)
    await session.flush()
    return user


async def make_lexeme(session: AsyncSession, **overrides: Any) -> Lexeme:
    fields: dict[str, Any] = {
        'language_code': 'es',
        'lemma': 'andén',
        'upos': 'NOUN',
        'kind': LexemeKind.word,
        'found_by': 'seed',
        **overrides,
    }
    lexeme = Lexeme(**fields)
    session.add(lexeme)
    await session.flush()
    return lexeme


async def make_sense(session: AsyncSession, lexeme: Lexeme, **overrides: Any) -> LexemeSense:
    fields: dict[str, Any] = {
        'lexeme_id': lexeme.id,
        'sense_order': 1,
        'model': 'claude-test',
        'prompt_version': 'test-1',
        **overrides,
    }
    sense = LexemeSense(**fields)
    session.add(sense)
    await session.flush()
    return sense


async def make_user_language(session: AsyncSession, user: User, **overrides: Any) -> UserLanguage:
    fields: dict[str, Any] = {
        'user_id': user.id,
        'language_code': 'es',
        'level': Cefr.B1,
        'is_current': True,
        **overrides,
    }
    user_language = UserLanguage(**fields)
    session.add(user_language)
    await session.flush()
    return user_language


async def make_conversation(
    session: AsyncSession, user_language: UserLanguage, **overrides: Any
) -> Conversation:
    fields: dict[str, Any] = {
        'user_language_id': user_language.id,
        'title': 'New chat',
        **overrides,
    }
    conversation = Conversation(**fields)
    session.add(conversation)
    await session.flush()
    await session.refresh(conversation)
    return conversation


async def make_message(
    session: AsyncSession, conversation: Conversation, **overrides: Any
) -> Message:
    fields: dict[str, Any] = {
        'conversation_id': conversation.id,
        'role': MessageRole.learner,
        'body': 'Mis padres vienen de visita en enero.',
        **overrides,
    }
    if fields['role'] == MessageRole.partner:
        fields.setdefault('model', 'claude-test')
        fields.setdefault('prompt_version', 'chat-test')
        fields.setdefault('gloss_status', GlossStatus.pending)
    message = Message(**fields)
    session.add(message)
    await session.flush()
    await session.refresh(message)
    return message
