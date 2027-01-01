"""Seed reference data. Idempotent: every row is an upsert on its key, so running it twice
changes nothing.

Run with: uv run python -m app.seed
"""

import asyncio
import json
from pathlib import Path
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_engine, get_sessionmaker
from app.grammar_points import ensure_grammar_point
from app.models import FormPattern, GrammarValue, Language
from app.models.enums import GrammarPointSource

SEED_DATA = Path(__file__).resolve().parent / 'seed_data'

# Keys in the JSON files that are notes for people, not columns
NOTE_KEYS = {'provisional'}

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


def load_rows(name: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = json.loads((SEED_DATA / name).read_text(encoding='utf-8'))
    return [{k: v for k, v in row.items() if k not in NOTE_KEYS} for row in rows]


async def seed_grammar_values(session: AsyncSession) -> None:
    # The Japanese Form values are our own key, not Universal Dependencies (Q9): their rows are
    # marked provisional in the JSON until the analyser is chosen in Sprint 1
    stmt = insert(GrammarValue).values(load_rows('grammar_values.json'))
    stmt = stmt.on_conflict_do_update(
        index_elements=[GrammarValue.language_code, GrammarValue.feature, GrammarValue.ud_value],
        set_={col: stmt.excluded[col] for col in ('label', 'hint', 'sort_order')},
    )
    await session.execute(stmt)


async def seed_form_patterns(session: AsyncSession) -> None:
    stmt = insert(FormPattern).values(load_rows('form_patterns.json'))
    stmt = stmt.on_conflict_do_update(
        index_elements=[FormPattern.language_code, FormPattern.feats, FormPattern.applies_to],
        set_={col: stmt.excluded[col] for col in ('label', 'level', 'sort_order')},
    )
    await session.execute(stmt)


async def seed_grammar_points(session: AsyncSession) -> None:
    """Each language's starting topics and rules (S1-04). Claude adds more as it corrects. A row
    already there, in any case, is left alone."""
    rows = json.loads((SEED_DATA / 'grammar_points.json').read_text(encoding='utf-8'))
    for row in rows:
        topic = await ensure_grammar_point(
            session,
            language_code=row['language_code'],
            name=row['topic'],
            source=GrammarPointSource.seed,
        )
        for rule in row['rules']:
            await ensure_grammar_point(
                session,
                language_code=row['language_code'],
                name=rule['name'],
                parent_id=topic,
                mistake_type=rule['type'],
                source=GrammarPointSource.seed,
            )


async def seed(session: AsyncSession) -> None:
    await seed_languages(session)
    await seed_grammar_values(session)
    await seed_form_patterns(session)
    await seed_grammar_points(session)


async def main() -> None:
    async with get_sessionmaker()() as session, session.begin():
        await seed(session)
    await get_engine().dispose()
    print('Seeded reference data.')


if __name__ == '__main__':
    asyncio.run(main())
