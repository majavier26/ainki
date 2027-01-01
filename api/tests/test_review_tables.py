"""LOCAL-1101: review_logs and cards.step enforce their own rules."""

from typing import Any

import pytest
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Card, Note, ReviewLog, UserLanguage
from app.models.enums import CardDirection, CardState
from tests.factories import (
    cards_of,
    make_note,
    make_review_log,
    make_user,
    make_user_language,
)


async def a_card(session: AsyncSession) -> tuple[UserLanguage, Note, Card]:
    user_language = await make_user_language(session, await make_user(session))
    note = await make_note(session, user_language)
    return user_language, note, (await cards_of(session, note))[CardDirection.recognize]


@pytest.mark.parametrize(
    ('overrides', 'constraint'),
    [
        ({'rating': 0}, 'ck_review_logs_rating_range'),
        ({'rating': 5}, 'ck_review_logs_rating_range'),
        ({'state_after': CardState.new}, 'ck_review_logs_after_not_new'),
        ({'card_id': None}, 'ck_review_logs_has_card'),
        ({'stability_before': 1.0}, 'ck_review_logs_new_has_no_before'),
        ({'predicted_recall': 1.5}, 'ck_review_logs_recall_range'),
        ({'elapsed_days': -1.0}, 'ck_review_logs_elapsed_not_negative'),
    ],
)
async def test_a_bad_log_is_rejected(
    session: AsyncSession, overrides: dict[str, Any], constraint: str
) -> None:
    _, _, card = await a_card(session)

    with pytest.raises(IntegrityError, match=constraint):
        await make_review_log(session, card, **overrides)


async def test_a_review_card_log_needs_its_before_values(session: AsyncSession) -> None:
    _, _, card = await a_card(session)

    with pytest.raises(IntegrityError, match='ck_review_logs_new_has_no_before'):
        await make_review_log(session, card, state_before=CardState.review)


async def test_a_negative_step_is_rejected(session: AsyncSession) -> None:
    _, _, card = await a_card(session)

    with pytest.raises(IntegrityError, match='ck_cards_step_not_negative'):
        await session.execute(update(Card).where(Card.id == card.id).values(step=-1))


async def test_removing_the_language_removes_its_logs(session: AsyncSession) -> None:
    user_language, _, card = await a_card(session)
    await make_review_log(session, card)

    await session.execute(delete(UserLanguage).where(UserLanguage.id == user_language.id))

    assert await session.scalar(select(func.count()).select_from(ReviewLog)) == 0


async def test_a_soft_deleted_note_keeps_its_logs(session: AsyncSession) -> None:
    _, note, card = await a_card(session)
    await make_review_log(session, card)

    await session.execute(update(Note).where(Note.id == note.id).values(deleted_at=func.now()))

    assert await session.scalar(select(func.count()).select_from(ReviewLog)) == 1
