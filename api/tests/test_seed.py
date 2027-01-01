from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import FormPattern, GrammarPoint, GrammarValue, Language
from app.models.enums import GrammarPointSource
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
    assert await count(session, GrammarPoint) == 13  # 5 Spanish topics and 8 rules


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


async def test_every_seeded_rule_has_a_topic_and_a_mistake_type(session: AsyncSession) -> None:
    points = (
        await session.scalars(
            select(GrammarPoint).where(GrammarPoint.source == GrammarPointSource.seed)
        )
    ).all()
    topics = {p.id: p for p in points if p.parent_id is None}
    rules = [p for p in points if p.parent_id is not None]

    assert sorted(t.name for t in topics.values()) == [
        'Articles',
        'Personal a',
        'Polite requests',
        'Ser vs estar',
        'Subjunctive triggers',
    ]
    assert len(rules) == 8
    for rule in rules:
        assert rule.parent_id in topics  # a topic, not another rule
        assert rule.mistake_type_id is not None
        assert rule.language_code == 'es'
        assert rule.model is None and rule.prompt_version is None
