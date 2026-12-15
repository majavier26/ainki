"""Seed reference data. Idempotent: every row is an upsert on its key, so running it twice
changes nothing.

Run with: uv run python -m app.seed
"""

import asyncio

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_engine, get_sessionmaker
from app.models import Language

# Japanese shows paradigms because its verb chains (食べさせられなかった) are drilled this
# phase. The ERD's sample row says false; the ERD is the one that's wrong.
LANGUAGES = [
    {
        'code': 'es',
        'name': 'Spanish',
        'latin_script': True,
        'direction': 'ltr',
        'split_words': False,
        'shows_paradigms': True,
    },
    {
        'code': 'tr',
        'name': 'Turkish',
        'latin_script': True,
        'direction': 'ltr',
        'split_words': True,
        'shows_paradigms': False,
    },
    {
        'code': 'ja',
        'name': 'Japanese',
        'latin_script': False,
        'direction': 'ltr',
        'split_words': False,
        'shows_paradigms': True,
    },
    {
        'code': 'en',
        'name': 'English',
        'latin_script': True,
        'direction': 'ltr',
        'split_words': False,
        'shows_paradigms': False,
    },
]


async def seed_languages(session: AsyncSession) -> None:
    stmt = insert(Language).values(LANGUAGES)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Language.code],
        set_={
            col: stmt.excluded[col]
            for col in ('name', 'latin_script', 'direction', 'split_words', 'shows_paradigms')
        },
    )
    await session.execute(stmt)


async def seed(session: AsyncSession) -> None:
    await seed_languages(session)


async def main() -> None:
    async with get_sessionmaker()() as session, session.begin():
        await seed(session)
    await get_engine().dispose()
    print('Seeded reference data.')


if __name__ == '__main__':
    asyncio.run(main())
