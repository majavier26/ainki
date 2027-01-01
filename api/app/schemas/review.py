from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CardDirection, CardState, ExerciseType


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


class ReviewAnswer(BaseModel):
    """One rating of a card, from an exercise (S2-02)."""

    model_config = ConfigDict(extra='forbid')

    card_id: UUID
    rating: Literal[1, 2, 3, 4]
    exercise: ExerciseType
    answer: str | None = Field(default=None, max_length=500)
    duration_ms: int | None = Field(default=None, ge=0, le=3_600_000)


class AnsweredCard(BaseModel):
    id: UUID
    state: CardState
    step: int | None = None
    stability: float | None = None
    difficulty: float | None = None
    due_at: datetime
    reps: int
    lapses: int


class ReviewResult(BaseModel):
    log_id: int
    card: AnsweredCard
