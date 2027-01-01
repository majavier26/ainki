"""Reviewing cards (S2-01): what's up now, and the queue S2-02's session works through."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.auth import CurrentUser, Session
from app.clock import Now
from app.me import CurrentUserLanguage
from app.review_queue import queue, summary
from app.schemas.review import QueueCard, QueueNote, ReviewQueue, ReviewSummary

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
