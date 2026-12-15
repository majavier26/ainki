from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import FormPattern, GrammarValue, Language
from app.seed import seed


async def count(session: AsyncSession, model: type) -> int | None:
    return await session.scalar(select(func.count()).select_from(model))


async def test_seeding_twice_changes_nothing(session: AsyncSession) -> None:
    # conftest has seeded once already
    await seed(session)
    await seed(session)

    assert await count(session, Language) == 4
    assert await count(session, GrammarValue) == 14
    assert await count(session, FormPattern) == 15


async def test_seeded_rows_are_correct(session: AsyncSession) -> None:
    ja_past = await session.scalar(
        select(FormPattern).where(
            FormPattern.language_code == 'ja', FormPattern.label == 'Past (た)'
        )
    )
    loc = await session.scalar(
        select(GrammarValue).where(
            GrammarValue.language_code == 'tr', GrammarValue.ud_value == 'Loc'
        )
    )
    tr_patterns = await session.scalar(
        select(func.count()).select_from(FormPattern).where(FormPattern.language_code == 'tr')
    )

    assert ja_past is not None and ja_past.applies_to == {'upos': ['VERB', 'AUX']}
    assert loc is not None and loc.hint == '-de / -da: at, in'
    assert tr_patterns == 0
