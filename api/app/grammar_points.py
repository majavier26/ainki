"""Finding or adding a grammar point (S1-04): the seed and the correction job both go through
here. Inserting with on conflict do nothing on the unique key, then selecting, means two writers
racing on one name, or one name given twice in any case, end with a single row."""

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import GrammarPoint
from app.models.enums import MISTAKE_CODES, GrammarPointSource, MistakeCode


def mistake_type_id(code: MistakeCode) -> int:
    """mistake_types' ids are fixed by the 0008 migration: 1 for form … 7 for naturalness."""
    return MISTAKE_CODES.index(code) + 1


async def ensure_grammar_point(
    session: AsyncSession,
    *,
    language_code: str,
    name: str,
    parent_id: int | None = None,
    mistake_type: MistakeCode | None = None,
    source: GrammarPointSource,
    model: str | None = None,
    prompt_version: str | None = None,
) -> int:
    """The id of the topic (no parent) or rule (with parent_id and mistake_type) with this name,
    in any case, adding it first if it doesn't exist. An existing row is kept as it is."""
    await session.execute(
        insert(GrammarPoint)
        .values(
            language_code=language_code,
            parent_id=parent_id,
            name=name,
            mistake_type_id=None if mistake_type is None else mistake_type_id(mistake_type),
            source=source,
            model=model,
            prompt_version=prompt_version,
        )
        .on_conflict_do_nothing(
            index_elements=[
                GrammarPoint.language_code,
                GrammarPoint.parent_id,
                func.lower(GrammarPoint.name),
            ]
        )
    )
    found = await session.scalar(
        select(GrammarPoint.id).where(
            GrammarPoint.language_code == language_code,
            GrammarPoint.parent_id.is_not_distinct_from(parent_id),
            func.lower(GrammarPoint.name) == func.lower(name),
        )
    )
    assert found is not None  # inserted, or there already
    return found
