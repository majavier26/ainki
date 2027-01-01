"""Notes (what you learn) and their cards (one per direction), S1-05. Reviewing them is S2-01."""

import uuid
from datetime import datetime

from sqlalchemy import (
    REAL,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import (
    CardDirection,
    CardState,
    NoteSource,
    card_direction,
    card_state,
    note_source,
)

# Which source may point where. "May", not "must": deleting a chat clears source_message_id
SOURCE_POINTS_RIGHT = """case source
    when 'chat' then num_nonnulls(source_article_id, source_entry_id) = 0
    when 'roleplay' then num_nonnulls(source_article_id, source_entry_id) = 0
    when 'news' then num_nonnulls(source_message_id, source_entry_id) = 0
    when 'deck' then num_nonnulls(source_message_id, source_article_id) = 0
    when 'manual' then num_nonnulls(source_message_id, source_article_id, source_entry_id) = 0
end"""

# Word notes are unique by language, word and meaning; sentence notes by their front
WORD_NOTE = 'deleted_at is null and lexeme_id is not null'
SENTENCE_NOTE = 'deleted_at is null and lexeme_id is null'


class Note(Base):
    """What you learn: a word with one meaning, or a sentence."""

    __tablename__ = 'notes'
    __table_args__ = (
        CheckConstraint('(lexeme_id is null) = (sense_id is null)', name='word_has_sense'),
        CheckConstraint(SOURCE_POINTS_RIGHT, name='source_points_right'),
        CheckConstraint('front is nfc normalized', name='front_is_nfc'),
        CheckConstraint("front <> ''", name='front_not_empty'),
        CheckConstraint("back <> ''", name='back_not_empty'),
        Index(
            'ix_notes_user_language_id_lexeme_id_sense_id',
            'user_language_id',
            'lexeme_id',
            'sense_id',
            unique=True,
            postgresql_where=text(WORD_NOTE),
        ),
        Index(
            'ix_notes_user_language_id_lower_front',
            'user_language_id',
            text('lower(front)'),
            unique=True,
            postgresql_where=text(SENTENCE_NOTE),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_language_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('user_languages.id', ondelete='CASCADE')
    )
    # Both set for a word note, both null for a sentence note
    lexeme_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey('lexemes.id'))
    sense_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey('lexeme_senses.id'))
    example_sentence_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey('sentences.id', ondelete='SET NULL')
    )
    front: Mapped[str] = mapped_column(Text)
    back: Mapped[str] = mapped_column(Text)
    reading: Mapped[str | None] = mapped_column(Text)
    source: Mapped[NoteSource] = mapped_column(note_source)
    source_message_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('messages.id', ondelete='SET NULL')
    )
    # No foreign keys yet: S4-01 adds articles, S5-02 decks
    source_article_id: Mapped[uuid.UUID | None]
    source_entry_id: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Card(Base):
    """One direction of a note, with its schedule. Made new and due now."""

    __tablename__ = 'cards'
    __table_args__ = (
        UniqueConstraint('note_id', 'direction'),
        CheckConstraint('reps >= 0', name='reps_not_negative'),
        CheckConstraint('lapses >= 0', name='lapses_not_negative'),
        CheckConstraint('step >= 0', name='step_not_negative'),
        # The review queue (S2-01)
        Index('ix_cards_due_at', 'due_at'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    note_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('notes.id', ondelete='CASCADE'))
    direction: Mapped[CardDirection] = mapped_column(card_direction)
    state: Mapped[CardState] = mapped_column(card_state, server_default=CardState.new.value)
    # The fsrs learning or relearning step; null for new and review cards (S2-01)
    step: Mapped[int | None] = mapped_column(SmallInteger)
    stability: Mapped[float | None] = mapped_column(REAL)
    difficulty: Mapped[float | None] = mapped_column(REAL)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reps: Mapped[int] = mapped_column(Integer, server_default='0')
    lapses: Mapped[int] = mapped_column(Integer, server_default='0')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
