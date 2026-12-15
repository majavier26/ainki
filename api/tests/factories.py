from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Lexeme, LexemeSense, User
from app.models.enums import LexemeKind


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
