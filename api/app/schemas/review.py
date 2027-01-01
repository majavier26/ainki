from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import CardDirection, CardState


class ReviewSummary(BaseModel):
    """How many cards are up now: the one count Practice, Home and Cards show."""

    due: int
    new: int
    total: int
    next_due_at: datetime | None = None


class QueueNote(BaseModel):
    front: str
    back: str
    reading: str | None = None
    lexeme_id: int | None = None
    sense_id: int | None = None
    example_sentence_id: int | None = None


class QueueCard(BaseModel):
    card_id: UUID
    note_id: UUID
    direction: CardDirection
    state: CardState
    step: int | None = None
    stability: float | None = None
    due_at: datetime
    reps: int
    lapses: int
    note: QueueNote


class ReviewQueue(BaseModel):
    items: list[QueueCard]
    due: int
    new: int
