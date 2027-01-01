from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Card,
    Conversation,
    Lexeme,
    LexemeSense,
    Message,
    Note,
    ReviewLog,
    User,
    UserLanguage,
)
from app.models.enums import (
    CardDirection,
    CardState,
    Cefr,
    ExerciseType,
    GlossStatus,
    LexemeKind,
    MessageRole,
    NoteSource,
)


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


async def make_note(session: AsyncSession, user_language: UserLanguage, **overrides: Any) -> Note:
    """A manual note with its two cards, as S1-05 makes them: new and due now."""
    fields: dict[str, Any] = {
        'user_language_id': user_language.id,
        'front': 'el andén',
        'back': 'platform',
        'source': NoteSource.manual,
        **overrides,
    }
    note = Note(**fields)
    session.add(note)
    await session.flush()
    session.add_all(
        Card(note_id=note.id, direction=direction)
        for direction in (CardDirection.recognize, CardDirection.produce)
    )
    await session.flush()
    return note


async def cards_of(session: AsyncSession, note: Note) -> dict[CardDirection, Card]:
    rows = await session.scalars(select(Card).where(Card.note_id == note.id))
    return {card.direction: card for card in rows}


async def make_review_log(session: AsyncSession, card: Card, **overrides: Any) -> ReviewLog:
    """A first answer to a new card, unless overridden."""
    fields: dict[str, Any] = {
        'card_id': card.id,
        'rating': 3,
        'exercise': ExerciseType.flashcard,
        'elapsed_days': 0.0,
        'state_before': CardState.new,
        'state_after': CardState.learning,
        'stability_after': 2.3,
        'difficulty_after': 2.1,
        **overrides,
    }
    log = ReviewLog(**fields)
    session.add(log)
    await session.flush()
    return log
