"""The 0008 tables (LOCAL-0906): mistake_types, grammar_points, corrections, correction_items."""

from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Correction, CorrectionItem, GrammarPoint, MistakeType
from app.models.enums import MISTAKE_CODES, CorrectionOp, GrammarPointSource
from tests.factories import make_conversation, make_message, make_user, make_user_language


def topic(**overrides: Any) -> GrammarPoint:
    fields: dict[str, Any] = {
        'language_code': 'es',
        'name': 'Test topic',
        'source': GrammarPointSource.seed,
        **overrides,
    }
    return GrammarPoint(**fields)


async def make_correction(session: AsyncSession) -> Correction:
    user_language = await make_user_language(session, await make_user(session))
    message = await make_message(session, await make_conversation(session, user_language))
    correction = Correction(
        message_id=message.id,
        better='Mis padres vienen de visita en enero.',
        model='claude-test',
        prompt_version='correction-test',
    )
    session.add(correction)
    await session.flush()
    return correction


def item(correction: Correction, **overrides: Any) -> CorrectionItem:
    fields: dict[str, Any] = {
        'correction_id': correction.message_id,
        'position': 0,
        'operation': CorrectionOp.replaced,
        'start': 0,
        'end': 3,
        'better_start': 0,
        'better_end': 3,
        'original': 'Mis',
        'replacement': 'Los',
        'mistake_type_id': 6,
        'note': 'A note.',
        **overrides,
    }
    return CorrectionItem(**fields)


async def test_the_seven_mistake_types_exist(session: AsyncSession) -> None:
    rows = (await session.scalars(select(MistakeType).order_by(MistakeType.id))).all()
    assert [(r.id, r.code) for r in rows] == list(enumerate(MISTAKE_CODES, start=1))
    assert [r.name for r in rows] == [
        'Form',
        'Agreement',
        'Word choice',
        'Function word',
        'Word order',
        'Spelling',
        'Naturalness',
    ]


async def test_rule_without_a_mistake_type_is_refused(session: AsyncSession) -> None:
    parent = topic()
    session.add(parent)
    await session.flush()
    session.add(topic(parent_id=parent.id, name='A rule'))
    with pytest.raises(IntegrityError, match='ck_grammar_points_rule_has_mistake_type'):
        await session.flush()


async def test_topic_with_a_mistake_type_is_refused(session: AsyncSession) -> None:
    session.add(topic(mistake_type_id=1))
    with pytest.raises(IntegrityError, match='ck_grammar_points_rule_has_mistake_type'):
        await session.flush()


async def test_claude_point_needs_model_and_prompt_version(session: AsyncSession) -> None:
    session.add(topic(source=GrammarPointSource.claude))
    with pytest.raises(IntegrityError, match='ck_grammar_points_claude_has_model'):
        await session.flush()


async def test_same_topic_twice_in_any_case_is_refused(session: AsyncSession) -> None:
    session.add(topic(name='Ser vs estar test'))
    await session.flush()
    session.add(topic(name='SER VS ESTAR TEST'))
    with pytest.raises(
        IntegrityError, match='uq_grammar_points_language_code_parent_id_lower_name'
    ):
        await session.flush()


async def test_missing_item_with_start_before_end_is_refused(session: AsyncSession) -> None:
    correction = await make_correction(session)
    session.add(item(correction, operation=CorrectionOp.missing, original=''))
    with pytest.raises(IntegrityError, match='ck_correction_items_missing_is_empty'):
        await session.flush()


async def test_unnecessary_item_with_a_replacement_is_refused(session: AsyncSession) -> None:
    correction = await make_correction(session)
    session.add(item(correction, operation=CorrectionOp.unnecessary))
    with pytest.raises(IntegrityError, match='ck_correction_items_unnecessary_has_no_replacement'):
        await session.flush()


async def test_valid_items_are_saved(session: AsyncSession) -> None:
    correction = await make_correction(session)
    session.add_all(
        [
            item(correction),
            item(
                correction,
                position=1,
                operation=CorrectionOp.missing,
                start=4,
                end=4,
                original='',
                replacement='dos',
            ),
            item(correction, position=2, operation=CorrectionOp.unnecessary, replacement=''),
        ]
    )
    await session.flush()
