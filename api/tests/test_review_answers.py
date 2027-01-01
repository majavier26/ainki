"""LOCAL-1103: answering a card writes a review log and moves the card's schedule."""

import functools
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app import review_answers, scheduler
from app.models import Card, Note, ReviewLog, UserLanguage
from app.models.enums import CardDirection, CardState, ExerciseType
from tests.conftest import OTHER_ALLOWED_EMAIL, Clock
from tests.factories import cards_of, make_note, make_user, make_user_language
from tests.test_conversations import signed_in_with, user_language

NOW = datetime(2027, 1, 1, 9, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def no_fuzz(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exact due dates: the scheduler's fuzzing off."""
    monkeypatch.setattr(scheduler, 'review', functools.partial(scheduler.review, fuzz=False))


async def mine(client: AsyncClient, session: AsyncSession, clock: Clock) -> UserLanguage:
    clock.now = NOW
    (spanish,) = await signed_in_with(client, 'es')
    return await user_language(session, spanish)


async def a_card(session: AsyncSession, language: UserLanguage, front: str = 'el andén') -> Card:
    return (await cards_of(session, await make_note(session, language, front=front)))[
        CardDirection.recognize
    ]


async def in_review(session: AsyncSession, card: Card, *, days_ago: int = 10) -> None:
    await session.execute(
        update(Card)
        .where(Card.id == card.id)
        .values(
            state=CardState.review,
            stability=8.0,
            difficulty=5.0,
            due_at=NOW - timedelta(hours=1),
            last_review_at=NOW - timedelta(days=days_ago),
            reps=3,
        )
    )


async def answer(client: AsyncClient, card: Card | str, **body: Any) -> Any:
    card_id = card if isinstance(card, str) else str(card.id)
    return await client.post(
        '/api/review/answers',
        json={'card_id': card_id, 'rating': 3, 'exercise': 'choose', **body},
    )


async def logs_of(session: AsyncSession, card: Card) -> list[ReviewLog]:
    return list(await session.scalars(select(ReviewLog).where(ReviewLog.card_id == card.id)))


async def fresh(session: AsyncSession, card: Card) -> Card:
    await session.refresh(card)
    return card


async def test_good_on_a_new_card(client: AsyncClient, session: AsyncSession, clock: Clock) -> None:
    card = await a_card(session, await mine(client, session, clock))

    res = await answer(client, card, answer='plata\u0301forma', duration_ms=4210)

    assert res.status_code == 201, res.text
    body = res.json()
    (log,) = await logs_of(session, card)
    assert body['log_id'] == log.id
    assert log.state_before == CardState.new
    assert log.state_after == CardState.learning
    assert log.stability_before is None and log.difficulty_before is None
    assert log.stability_after is not None and log.difficulty_after is not None
    assert log.elapsed_days == 0
    assert log.predicted_recall is None
    assert log.exercise == ExerciseType.choose
    assert log.answer == 'platáforma'  # stored in NFC
    assert log.duration_ms == 4210
    assert log.reviewed_at == NOW
    assert log.model_id is None

    card = await fresh(session, card)
    assert card.state == CardState.learning
    assert card.step == 1
    assert card.reps == 1
    assert card.lapses == 0
    assert card.last_review_at == NOW
    assert card.due_at == NOW + timedelta(minutes=10)
    assert body['card'] == {
        'id': str(card.id),
        'state': 'learning',
        'step': 1,
        'stability': pytest.approx(card.stability),
        'difficulty': pytest.approx(card.difficulty),
        'due_at': '2027-01-01T09:10:00Z',
        'reps': 1,
        'lapses': 0,
    }


async def test_again_on_a_review_card_is_a_lapse(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    card = await a_card(session, await mine(client, session, clock))
    await in_review(session, card)

    res = await answer(client, card, rating=1)

    assert res.status_code == 201, res.text
    (log,) = await logs_of(session, card)
    assert log.state_before == CardState.review
    assert log.state_after == CardState.relearning
    assert log.elapsed_days == pytest.approx(10)
    assert log.predicted_recall is not None and 0 < log.predicted_recall < 1
    card = await fresh(session, card)
    assert card.state == CardState.relearning
    assert card.lapses == 1
    assert card.reps == 4
    assert card.due_at <= NOW + timedelta(hours=1)
    assert res.json()['card']['lapses'] == 1


async def due_after_good(
    client: AsyncClient, session: AsyncSession, language: UserLanguage, retention: str, front: str
) -> datetime:
    await session.execute(
        update(UserLanguage)
        .where(UserLanguage.id == language.id)
        .values(target_retention=Decimal(retention))
    )
    card = await a_card(session, language, front=front)
    await in_review(session, card)
    res = await answer(client, card, rating=3)
    assert res.status_code == 201, res.text
    return datetime.fromisoformat(res.json()['card']['due_at'])


async def test_a_lower_target_retention_schedules_later(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)

    at_80 = await due_after_good(client, session, spanish, '0.80', 'a')
    at_95 = await due_after_good(client, session, spanish, '0.95', 'b')

    assert at_80 > at_95


async def test_someone_elses_card_is_not_found(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    await mine(client, session, clock)
    stranger = await make_user(session, email=OTHER_ALLOWED_EMAIL)
    theirs = await a_card(session, await make_user_language(session, stranger))

    res = await answer(client, theirs)

    assert res.status_code == 404
    assert await logs_of(session, theirs) == []


async def test_a_deleted_notes_card_is_not_found(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    card = await a_card(session, await mine(client, session, clock))
    await session.execute(update(Note).where(Note.id == card.note_id).values(deleted_at=NOW))

    res = await answer(client, card)

    assert res.status_code == 404
    assert await logs_of(session, card) == []


async def test_a_missing_card_is_not_found(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    await mine(client, session, clock)

    res = await answer(client, '00000000-0000-4000-8000-000000000000')

    assert res.status_code == 404


@pytest.mark.parametrize(
    'body',
    [
        {'rating': 5},
        {'rating': 0},
        {'exercise': 'guess'},
        {'exercise': 'inflect'},
        {'surprise': True},
        {'answer': 'x' * 501},
        {'duration_ms': -1},
    ],
)
async def test_bad_answers_are_refused_and_change_nothing(
    client: AsyncClient, session: AsyncSession, clock: Clock, body: dict[str, Any]
) -> None:
    card = await a_card(session, await mine(client, session, clock))

    res = await answer(client, card, **body)

    assert res.status_code == 422, res.text
    assert await logs_of(session, card) == []
    card = await fresh(session, card)
    assert card.state == CardState.new
    assert card.reps == 0


async def test_a_failed_log_insert_leaves_the_card_unchanged(
    client: AsyncClient, session: AsyncSession, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    card = await a_card(session, await mine(client, session, clock))
    await in_review(session, card)
    await session.commit()

    async def broken(session: AsyncSession, log: ReviewLog) -> None:
        raise RuntimeError('insert failed')

    monkeypatch.setattr(review_answers, 'insert_log', broken)

    with pytest.raises(RuntimeError, match='insert failed'):
        await answer(client, card, rating=1)
    # What the request's session does when it closes without a commit
    await session.rollback()

    card = await fresh(session, card)
    assert card.state == CardState.review
    assert card.reps == 3
    assert card.lapses == 0
    assert card.last_review_at == NOW - timedelta(days=10)
    count = await session.scalar(select(func.count()).select_from(ReviewLog))
    assert count == 0


async def summary(client: AsyncClient) -> Any:
    res = await client.get('/api/review/summary')
    assert res.status_code == 200, res.text
    return res.json()


async def test_answers_take_cards_off_the_summary(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)
    due = await a_card(session, spanish, 'a')
    await in_review(session, due)
    new = await a_card(session, spanish, 'b')
    before = await summary(client)
    # a's produce card is unlocked (a is in review); b's produce card waits for b
    assert (before['due'], before['new']) == (1, 2)

    assert (await answer(client, due, rating=3)).status_code == 201
    assert (await summary(client))['due'] == 0

    assert (await answer(client, new, rating=3)).status_code == 201
    after = await summary(client)
    assert after['new'] == 1  # only a's produce card is left
    assert after['due'] == 0  # b's learning card is due in 10 minutes

    # Later that day, the started card is still counted against today's new cards
    clock.now = NOW + timedelta(hours=2)
    later = await summary(client)
    assert later['new'] == 1  # b, started today, doesn't come back as new
    assert later['due'] == 1


async def test_a_card_in_my_other_language_can_be_answered(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    clock.now = NOW
    turkish, _spanish = await signed_in_with(client, 'tr', 'es')
    card = await a_card(session, await user_language(session, turkish), 'elma')

    res = await answer(client, card)

    assert res.status_code == 201, res.text
    assert len(await logs_of(session, card)) == 1
