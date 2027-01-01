"""Corrections of my messages (S1-04): a correction is made of items, each one change tagged
with a mistake type and a grammar point (a rule under a topic), so that later stories can build
mistake skills from them."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import CorrectionOp, GrammarPointSource, correction_op, grammar_point_source


class MistakeType(Base):
    """The same 7 rows in every language, inserted by the 0008 migration and never after."""

    __tablename__ = 'mistake_types'

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)


class GrammarPoint(Base):
    """A topic (no parent) or a rule (a topic's child), per language. Only two levels: the code
    checks that a parent is a topic. What Claude adds is active at once (Q11)."""

    __tablename__ = 'grammar_points'
    __table_args__ = (
        # A rule has a mistake type, a topic doesn't
        CheckConstraint(
            '(parent_id is null) = (mistake_type_id is null)', name='rule_has_mistake_type'
        ),
        CheckConstraint("(source = 'claude') = (model is not null)", name='claude_has_model'),
        CheckConstraint('(model is null) = (prompt_version is null)', name='model_has_prompt'),
        # So Claude can't add the same topic, or the same rule under a topic, twice
        Index(
            'uq_grammar_points_language_code_parent_id_lower_name',
            'language_code',
            'parent_id',
            text('lower(name)'),
            unique=True,
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    language_code: Mapped[str] = mapped_column(Text, ForeignKey('languages.code'))
    parent_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey('grammar_points.id', ondelete='CASCADE')
    )
    # A topic's name, or a rule's statement
    name: Mapped[str] = mapped_column(Text)
    mistake_type_id: Mapped[int | None] = mapped_column(
        SmallInteger, ForeignKey('mistake_types.id')
    )
    source: Mapped[GrammarPointSource] = mapped_column(grammar_point_source)
    model: Mapped[str | None] = mapped_column(Text)
    prompt_version: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Correction(Base):
    """At most one per learner message (the code checks the role). better is built by the
    server from the items, never taken from Claude as text."""

    __tablename__ = 'corrections'
    __table_args__ = (CheckConstraint('better is nfc normalized', name='better_is_nfc'),)

    message_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('messages.id', ondelete='CASCADE'), primary_key=True
    )
    better: Mapped[str] = mapped_column(Text)
    # The first time I opened Explain my mistake
    explained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    model: Mapped[str] = mapped_column(Text)
    prompt_version: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CorrectionItem(Base):
    """One change. start and end are UTF-16 units in my text, better_start and better_end the
    same change's place in better."""

    __tablename__ = 'correction_items'
    __table_args__ = (
        UniqueConstraint('correction_id', 'position'),
        CheckConstraint('0 <= start and start <= "end"', name='start_end'),
        CheckConstraint(
            "(operation = 'missing') = (start = \"end\" and original = '')",
            name='missing_is_empty',
        ),
        CheckConstraint(
            "(operation = 'unnecessary') = (replacement = '')",
            name='unnecessary_has_no_replacement',
        ),
        CheckConstraint(
            "operation <> 'replaced' or (original <> '' and replacement <> '')",
            name='replaced_has_both',
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    correction_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('corrections.message_id', ondelete='CASCADE')
    )
    # 0, 1, 2… in text order
    position: Mapped[int] = mapped_column(SmallInteger)
    operation: Mapped[CorrectionOp] = mapped_column(correction_op)
    start: Mapped[int] = mapped_column(Integer)
    end: Mapped[int] = mapped_column(Integer)
    better_start: Mapped[int] = mapped_column(Integer)
    better_end: Mapped[int] = mapped_column(Integer)
    original: Mapped[str] = mapped_column(Text)
    replacement: Mapped[str] = mapped_column(Text)
    mistake_type_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey('mistake_types.id'))
    # A rule, never a topic. Null only for spelling
    grammar_point_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey('grammar_points.id')
    )
    # One or two sentences in the gloss language
    note: Mapped[str] = mapped_column(Text)
    # {"Mood": ["Ind", "Sub"]}: each changed feature, old then new. From spaCy (LOCAL-0908)
    feats_changed: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
