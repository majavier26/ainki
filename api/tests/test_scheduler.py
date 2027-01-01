"""LOCAL-1101: our scheduler module over the fsrs package."""

from datetime import UTC, datetime, timedelta

import pytest

from app.models.enums import CardState
from app.scheduler import Rating, Schedule, review

NOW = datetime(2027, 1, 1, 9, tzinfo=UTC)
NEW = Schedule(CardState.new, None, None, None, NOW, None)


def in_review(days_since: float = 10, stability: float = 5.0) -> Schedule:
    return Schedule(CardState.review, None, stability, 5.0, NOW, NOW - timedelta(days=days_since))


def due_after(before: Schedule, rating: Rating, retention: float = 0.9) -> timedelta:
    reviewed = review(before, rating, NOW, target_retention=retention, fuzz=False)
    return reviewed.after.due_at - NOW


def test_a_new_card_rated_good_goes_to_its_second_learning_step() -> None:
    reviewed = review(NEW, 3, NOW, target_retention=0.9, fuzz=False)

    after = reviewed.after
    assert (after.state, after.step) == (CardState.learning, 1)
    assert after.due_at - NOW == timedelta(minutes=10)
    assert after.stability is not None and after.difficulty is not None
    assert after.last_review_at == NOW
    assert reviewed.elapsed_days == 0
    assert reviewed.predicted_recall is None
    assert reviewed.lapsed is False


def test_a_new_card_rated_easy_goes_straight_to_review() -> None:
    after = review(NEW, 4, NOW, target_retention=0.9, fuzz=False).after

    assert (after.state, after.step) == (CardState.review, None)
    assert after.due_at - NOW >= timedelta(days=1)


def test_again_on_a_review_card_is_a_lapse() -> None:
    reviewed = review(in_review(), 1, NOW, target_retention=0.9, fuzz=False)

    assert reviewed.after.state == CardState.relearning
    assert reviewed.after.due_at - NOW <= timedelta(hours=1)
    assert reviewed.lapsed is True


def test_again_on_a_learning_card_is_not_a_lapse() -> None:
    learning = review(NEW, 3, NOW, target_retention=0.9, fuzz=False).after
    later = NOW + timedelta(minutes=10)

    reviewed = review(learning, 1, later, target_retention=0.9, fuzz=False)

    assert reviewed.after.state == CardState.learning
    assert reviewed.lapsed is False


def test_a_review_card_reports_elapsed_days_and_recall() -> None:
    before = in_review(days_since=10)

    reviewed = review(before, 3, NOW, target_retention=0.9, fuzz=False)

    assert reviewed.elapsed_days == pytest.approx(10)
    assert reviewed.predicted_recall is not None and 0 < reviewed.predicted_recall < 1
    assert reviewed.after.due_at - NOW > timedelta(days=10)


def test_a_higher_target_retention_brings_a_card_back_sooner() -> None:
    before = in_review()

    assert due_after(before, 3, 0.80) > due_after(before, 3, 0.90) > due_after(before, 3, 0.95)


@pytest.mark.parametrize('days_since', [1, 10, 60])
def test_better_ratings_are_never_due_sooner(days_since: int) -> None:
    before = in_review(days_since=days_since)

    assert due_after(before, 2) <= due_after(before, 3) <= due_after(before, 4)


def test_a_naive_datetime_is_refused() -> None:
    with pytest.raises(ValueError, match='timezone-aware'):
        review(NEW, 3, datetime(2027, 1, 1, 9), target_retention=0.9)


def test_a_rating_outside_one_to_four_is_refused() -> None:
    with pytest.raises(ValueError, match='rating'):
        review(NEW, 5, NOW, target_retention=0.9)  # type: ignore[arg-type]
