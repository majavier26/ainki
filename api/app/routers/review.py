"""Reviewing cards (S2-01): what's up now, and the queue S2-02's session works through."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.auth import CurrentUser, Session
from app.clock import Now
from app.me import CurrentUserLanguage
from app.models.enums import ExerciseType
from app.review_answers import answer_card, lock_card
from app.review_queue import queue, summary
from app.schemas.review import (
    AnsweredCard,
    QueueCard,
    QueueNote,
    ReviewAnswer,
    ReviewQueue,
    ReviewResult,
    ReviewSummary,
)

router = APIRouter(prefix='/review', tags=['review'])


@router.get('/summary', response_model=ReviewSummary, response_model_exclude_none=True)
async def review_summary(
    user: CurrentUser, user_language: CurrentUserLanguage, session: Session, now: Now
) -> ReviewSummary:
    counts = await summary(session, user_language.id, now, user.timezone)
    return ReviewSummary(
        due=counts.due, new=counts.new, total=counts.total, next_due_at=counts.next_due_at
    )


@router.get('/queue', response_model=ReviewQueue, response_model_exclude_none=True)
async def review_queue(
    user: CurrentUser,
    user_language: CurrentUserLanguage,
    session: Session,
    now: Now,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> ReviewQueue:
    rows, counts = await queue(session, user_language.id, now, user.timezone, limit)
    return ReviewQueue(
        items=[
            QueueCard(
                card_id=card.id,
                note_id=note.id,
                direction=card.direction,
                state=card.state,
                step=card.step,
                stability=card.stability,
                due_at=card.due_at,
                reps=card.reps,
                lapses=card.lapses,
                note=QueueNote(
                    front=note.front,
                    back=note.back,
                    reading=note.reading,
                    lexeme_id=note.lexeme_id,
                    sense_id=note.sense_id,
                    example_sentence_id=note.example_sentence_id,
                ),
            )
            for card, note in rows
        ],
        due=counts.due,
        new=counts.new,
    )


@router.post(
    '/answers',
    response_model=ReviewResult,
    response_model_exclude_none=True,
    status_code=status.HTTP_201_CREATED,
)
async def answer(body: ReviewAnswer, user: CurrentUser, session: Session, now: Now) -> ReviewResult:
    """One rating: the scheduler's verdict, a review log and the card's new schedule, in one
    transaction. The card's row is locked, so two answers to one card apply one after the other.
    Any of my languages will do, not only the current one. Nothing is committed until the end,
    so a failure part way leaves the card as it was: the session rolls back when it closes."""
    locked = await lock_card(session, user.id, body.card_id)
    # Someone else's card, a missing one and a deleted note's all answer 404, so ids
    # can't be probed
    if locked is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Card not found')
    if body.exercise == ExerciseType.inflect:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, 'inflect drills a form, not a card'
        )
    card, target_retention = locked
    answered = await answer_card(session, card, target_retention, body, now)
    result = ReviewResult(
        log_id=answered.log.id,
        card=AnsweredCard(
            id=card.id,
            state=card.state,
            step=card.step,
            stability=card.stability,
            difficulty=card.difficulty,
            due_at=card.due_at,
            reps=card.reps,
            lapses=card.lapses,
        ),
    )
    await session.commit()
    return result
