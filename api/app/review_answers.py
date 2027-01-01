"""Answering a card (S2-01): the scheduler's verdict, a review log and the card's new schedule."""

import unicodedata
import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import scheduler
from app.models import Card, Note, ReviewLog, UserLanguage
from app.schemas.review import ReviewAnswer


@dataclass(frozen=True)
class Answered:
    log: ReviewLog
    card: Card


async def lock_card(
    session: AsyncSession, user_id: uuid.UUID, card_id: uuid.UUID
) -> tuple[Card, float] | None:
    """The card with its row locked, and its language's target retention. None unless it's a
    card of one of the user's languages on a live note."""
    row = (
        await session.execute(
            select(Card, UserLanguage.target_retention)
            .join(Note, Note.id == Card.note_id)
            .join(UserLanguage, UserLanguage.id == Note.user_language_id)
            .where(
                Card.id == card_id,
                UserLanguage.user_id == user_id,
                Note.deleted_at.is_(None),
            )
            .with_for_update(of=Card)
            # A card already in the session is read again, now that its row is locked
            .execution_options(populate_existing=True)
        )
    ).first()
    if row is None:
        return None
    card, target_retention = row
    return card, float(target_retention)


async def insert_log(session: AsyncSession, log: ReviewLog) -> None:
    session.add(log)
    await session.flush()


async def answer_card(
    session: AsyncSession, card: Card, target_retention: float, body: ReviewAnswer, now: datetime
) -> Answered:
    """Schedules the answer, writes its log and updates the card. The caller commits."""
    reviewed = scheduler.review(
        scheduler.Schedule(
            state=card.state,
            step=card.step,
            stability=card.stability,
            difficulty=card.difficulty,
            due_at=card.due_at,
            last_review_at=card.last_review_at,
        ),
        body.rating,
        now,
        target_retention=target_retention,
    )
    after = reviewed.after
    assert after.stability is not None and after.difficulty is not None
    log = ReviewLog(
        card_id=card.id,
        rating=body.rating,
        exercise=body.exercise,
        answer=None if body.answer is None else unicodedata.normalize('NFC', body.answer),
        reviewed_at=now,
        elapsed_days=reviewed.elapsed_days,
        predicted_recall=reviewed.predicted_recall,
        state_before=card.state,
        state_after=after.state,
        stability_before=card.stability,
        difficulty_before=card.difficulty,
        stability_after=after.stability,
        difficulty_after=after.difficulty,
        duration_ms=body.duration_ms,
    )
    # The card first, then the log: a failed insert then proves the card's update rolls back too
    card.state = after.state
    card.step = after.step
    card.stability = after.stability
    card.difficulty = after.difficulty
    card.due_at = after.due_at
    card.last_review_at = now
    card.reps += 1
    if reviewed.lapsed:
        card.lapses += 1
    await session.flush()
    await insert_log(session, log)
    return Answered(log=log, card=card)
