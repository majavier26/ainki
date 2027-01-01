"""FSRS scheduling for cards (S2-01), on the fsrs package.

The only module that imports fsrs. Plain functions over our own types: no database, no FastAPI.
A card's state 'new' has no fsrs counterpart: a new card is a fresh fsrs Card (Learning, step
0, no stability), and an answered card never goes back to new.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

import fsrs

from app.models.enums import CardState

Rating = Literal[1, 2, 3, 4]  # Again, Hard, Good, Easy

_TO_FSRS = {
    CardState.learning: fsrs.State.Learning,
    CardState.review: fsrs.State.Review,
    CardState.relearning: fsrs.State.Relearning,
}
_FROM_FSRS = {value: key for key, value in _TO_FSRS.items()}

# fsrs only uses a card's id to seed fuzzing, so any fixed int will do
_CARD_ID = 1

DAY = timedelta(days=1)


@dataclass(frozen=True)
class Schedule:
    """A card's scheduling columns."""

    state: CardState
    step: int | None
    stability: float | None
    difficulty: float | None
    due_at: datetime
    last_review_at: datetime | None


@dataclass(frozen=True)
class Reviewed:
    after: Schedule
    # Days since the last review; 0 for a new card
    elapsed_days: float
    # The chance of recall just before the answer; None for a new card
    predicted_recall: float | None
    # Again on a card in review
    lapsed: bool


_schedulers: dict[tuple[float, bool], fsrs.Scheduler] = {}


def _scheduler(target_retention: float, fuzz: bool) -> fsrs.Scheduler:
    """One scheduler per target retention, built once: the package's default weights, learning
    steps and maximum interval. S6-01 swaps in fitted weights."""
    key = (round(target_retention, 4), fuzz)
    if key not in _schedulers:
        _schedulers[key] = fsrs.Scheduler(desired_retention=key[0], enable_fuzzing=fuzz)
    return _schedulers[key]


def _aware(value: datetime, name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f'{name} must be timezone-aware')


def _to_card(before: Schedule) -> fsrs.Card:
    if before.state == CardState.new:
        return fsrs.Card(card_id=_CARD_ID, due=before.due_at)
    return fsrs.Card(
        card_id=_CARD_ID,
        state=_TO_FSRS[before.state],
        step=before.step,
        stability=before.stability,
        difficulty=before.difficulty,
        due=before.due_at,
        last_review=before.last_review_at,
    )


def review(
    before: Schedule,
    rating: Rating,
    now: datetime,
    *,
    target_retention: float,
    fuzz: bool = True,
) -> Reviewed:
    """Schedules one answer. Datetimes are timezone-aware; the result is in UTC."""
    _aware(now, 'now')
    _aware(before.due_at, 'due_at')
    if before.last_review_at is not None:
        _aware(before.last_review_at, 'last_review_at')
    if rating not in (1, 2, 3, 4):
        raise ValueError(f'rating must be 1 to 4, not {rating}')

    scheduler = _scheduler(target_retention, fuzz)
    card = _to_card(before)
    is_new = before.state == CardState.new or before.last_review_at is None
    predicted_recall = None if is_new else scheduler.get_card_retrievability(card, now)
    elapsed_days = (
        0.0 if before.last_review_at is None else max(0.0, (now - before.last_review_at) / DAY)
    )

    after, _log = scheduler.review_card(card, fsrs.Rating(rating), now.astimezone(UTC))
    assert after.stability is not None and after.difficulty is not None
    return Reviewed(
        after=Schedule(
            state=_FROM_FSRS[after.state],
            step=after.step,
            stability=after.stability,
            difficulty=after.difficulty,
            due_at=after.due,
            last_review_at=after.last_review,
        ),
        elapsed_days=elapsed_days,
        predicted_recall=predicted_recall,
        lapsed=before.state == CardState.review and rating == 1,
    )
