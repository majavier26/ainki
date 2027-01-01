"""Review logs (S2-01): one row per answer, insert-only."""

import uuid
from datetime import datetime

from sqlalchemy import (
    REAL,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import CardState, ExerciseType, card_state, exercise_type


class ReviewLog(Base):
    """One answer to a card, with its schedule before and after. No route updates or deletes
    a row; it goes only when its card does."""

    __tablename__ = 'review_logs'
    __table_args__ = (
        # Nullable with a check, so S2-04 can swap the check for "card or form skill"
        CheckConstraint('card_id is not null', name='has_card'),
        CheckConstraint('rating between 1 and 4', name='rating_range'),
        CheckConstraint('elapsed_days >= 0', name='elapsed_not_negative'),
        CheckConstraint('predicted_recall between 0 and 1', name='recall_range'),
        CheckConstraint("state_after <> 'new'", name='after_not_new'),
        CheckConstraint(
            "(state_before = 'new') = (stability_before is null and difficulty_before is null)",
            name='new_has_no_before',
        ),
        CheckConstraint('duration_ms >= 0', name='duration_not_negative'),
        Index('ix_review_logs_card_id_reviewed_at', 'card_id', 'reviewed_at'),
        Index('ix_review_logs_reviewed_at', 'reviewed_at'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    card_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('cards.id', ondelete='CASCADE'))
    # No foreign key yet: S6-01 adds memory_models
    model_id: Mapped[uuid.UUID | None]
    rating: Mapped[int] = mapped_column(SmallInteger)
    exercise: Mapped[ExerciseType] = mapped_column(exercise_type)
    answer: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    elapsed_days: Mapped[float] = mapped_column(REAL)
    predicted_recall: Mapped[float | None] = mapped_column(REAL)
    state_before: Mapped[CardState] = mapped_column(card_state)
    state_after: Mapped[CardState] = mapped_column(card_state)
    stability_before: Mapped[float | None] = mapped_column(REAL)
    difficulty_before: Mapped[float | None] = mapped_column(REAL)
    stability_after: Mapped[float] = mapped_column(REAL)
    difficulty_after: Mapped[float] = mapped_column(REAL)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
