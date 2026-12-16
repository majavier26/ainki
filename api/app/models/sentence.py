"""Sentences from any source, and which words they use."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Sentence(Base):
    """One row per sentence, from any source. Chat sentences are private; article and deck
    sentences are shared."""

    __tablename__ = 'sentences'
    __table_args__ = (
        CheckConstraint('text is nfc normalized', name='text_is_nfc'),
        CheckConstraint('position >= 0', name='position_not_negative'),
        CheckConstraint(
            'num_nonnulls(message_id, article_id, deck_entry_id) <= 1', name='one_source'
        ),
        CheckConstraint('(article_id is null) = (paragraph is null)', name='article_has_paragraph'),
        CheckConstraint(
            'message_id is null or user_language_id is not null', name='chat_is_private'
        ),
        # NULLs stay distinct on purpose: sentences without a message don't collide
        UniqueConstraint('message_id', 'position'),
        UniqueConstraint('article_id', 'paragraph', 'position'),
        UniqueConstraint('deck_entry_id', 'position'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    language_code: Mapped[str] = mapped_column(Text, ForeignKey('languages.code'))
    text: Mapped[str] = mapped_column(Text)
    translation: Mapped[str | None] = mapped_column(Text)
    # A list of Segment (app.gloss.contract), stored with exclude_none
    segments: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, server_default=sql_text("'[]'::jsonb")
    )
    message_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('messages.id', ondelete='CASCADE')
    )
    # No foreign keys yet: S3-01 and S4-02 add them with their tables
    article_id: Mapped[uuid.UUID | None]
    # Which paragraph of the article: 0 is the title, 1 the summary
    paragraph: Mapped[int | None] = mapped_column(SmallInteger)
    deck_entry_id: Mapped[uuid.UUID | None]
    # Set for private sentences (chat, typed examples)
    user_language_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('user_languages.id', ondelete='CASCADE'), index=True
    )
    # Order within the message or paragraph
    position: Mapped[int] = mapped_column(SmallInteger)
    model: Mapped[str] = mapped_column(Text)
    prompt_version: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SentenceLexeme(Base):
    """Which words each shared sentence uses."""

    __tablename__ = 'sentence_lexemes'
    __table_args__ = (CheckConstraint('occurrences > 0', name='occurrences_positive'),)

    sentence_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey('sentences.id', ondelete='CASCADE'), primary_key=True
    )
    lexeme_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey('lexemes.id'), primary_key=True, index=True
    )
    occurrences: Mapped[int] = mapped_column(SmallInteger)


class LexemeExposure(Base):
    """How often a learner has met each word (chat sentences count here)."""

    __tablename__ = 'lexeme_exposures'
    __table_args__ = (CheckConstraint('times_seen > 0', name='times_seen_positive'),)

    user_language_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('user_languages.id', ondelete='CASCADE'), primary_key=True
    )
    lexeme_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('lexemes.id'), primary_key=True)
    times_seen: Mapped[int] = mapped_column(Integer)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
