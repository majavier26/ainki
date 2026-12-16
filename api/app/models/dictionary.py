"""The shared dictionary: one row per base form in a language, its meanings and their glosses."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import Cefr, LexemeKind, cefr, lexeme_kind

# The 17 Universal Dependencies part-of-speech tags. Affixes use X
UPOS = 'ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X'.split()


def _in(column: str, values: tuple[str, ...] | list[str]) -> str:
    return f'{column} in ({", ".join(repr(v) for v in values)})'


class GrammarValue(Base):
    """Every gender, noun class, case and other grammar value a language uses."""

    __tablename__ = 'grammar_values'
    __table_args__ = (UniqueConstraint('language_code', 'feature', 'ud_value'),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    language_code: Mapped[str] = mapped_column(Text, ForeignKey('languages.code'))
    # Gender, NounClass, Case, Number, Polarity, Form…
    feature: Mapped[str] = mapped_column(Text)
    # The Universal Dependencies value a tagger outputs (Masc, Loc, Bantu1)
    ud_value: Mapped[str] = mapped_column(Text)
    # What learners see (Masculine, Locative)
    label: Mapped[str] = mapped_column(Text)
    # What shows the value (el, -de / -da)
    hint: Mapped[str | None] = mapped_column(Text)
    # A noun class's plural partner
    pairs_with_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey('grammar_values.id'))
    sort_order: Mapped[int] = mapped_column(SmallInteger)


class FormPattern(Base):
    """A pattern a language's forms are grouped by: a tense, a case, a verb-chain step."""

    __tablename__ = 'form_patterns'
    __table_args__ = (UniqueConstraint('language_code', 'feats', 'applies_to'),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    language_code: Mapped[str] = mapped_column(Text, ForeignKey('languages.code'))
    label: Mapped[str] = mapped_column(Text)
    # The features the pattern sets, such as {"Mood": "Sub", "Tense": "Imp"}
    feats: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # Which words, such as {"upos": "VERB"}
    applies_to: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # The level it's introduced at
    level: Mapped[Cefr] = mapped_column(cefr)
    sort_order: Mapped[int] = mapped_column(SmallInteger)


class Lexeme(Base):
    """One row per base form: a word, an expression, an idiom or an affix."""

    __tablename__ = 'lexemes'
    __table_args__ = (
        # NULLs must collide too, or every word with no noun class could be inserted twice
        UniqueConstraint(
            'language_code',
            'lemma',
            'upos',
            'noun_class_id',
            postgresql_nulls_not_distinct=True,
        ),
        CheckConstraint(_in('upos', UPOS), name='upos_is_ud'),
        CheckConstraint(_in('found_by', ('tagger', 'claude', 'seed')), name='found_by_known'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    language_code: Mapped[str] = mapped_column(Text, ForeignKey('languages.code'))
    # NFC, without an article (andén, echar de menos, -ssa)
    lemma: Mapped[str] = mapped_column(Text)
    upos: Mapped[str] = mapped_column(Text)
    # A noun's gender or class
    noun_class_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey('grammar_values.id'))
    # Grammar the word always carries, such as {"Case": "Acc"} for を
    feats: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    # For scripts that need it (駅 → えき)
    reading: Mapped[str | None] = mapped_column(Text)
    kind: Mapped[LexemeKind] = mapped_column(lexeme_kind)
    found_by: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LexemeSense(Base):
    """One row per meaning, most common first."""

    __tablename__ = 'lexeme_senses'
    __table_args__ = (UniqueConstraint('lexeme_id', 'sense_order'),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    lexeme_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('lexemes.id', ondelete='CASCADE'))
    sense_order: Mapped[int] = mapped_column(SmallInteger)
    # The word-for-word reading of an idiom (throw of less)
    literal: Mapped[str | None] = mapped_column(Text)
    # The model that wrote the meaning and its glosses
    model: Mapped[str] = mapped_column(Text)
    prompt_version: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SenseGloss(Base):
    """One row per gloss, in bubble order. Read backwards, they answer an English search."""

    __tablename__ = 'sense_glosses'
    __table_args__ = (
        Index(
            'ix_sense_glosses_sense_id_gloss_language_lower_term',
            'sense_id',
            'gloss_language',
            text('lower(term)'),
            unique=True,
        ),
        Index('ix_sense_glosses_gloss_language_lower_term', 'gloss_language', text('lower(term)')),
    )

    sense_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey('lexeme_senses.id', ondelete='CASCADE'), primary_key=True
    )
    gloss_language: Mapped[str] = mapped_column(
        Text, ForeignKey('languages.code'), primary_key=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    # NFC, a base form without "to"
    term: Mapped[str] = mapped_column(Text)
    # The hint shown in brackets (of a river)
    note: Mapped[str | None] = mapped_column(Text)


class LexemePart(Base):
    """The words an idiom or expression is made of, with open slots."""

    __tablename__ = 'lexeme_parts'
    __table_args__ = (CheckConstraint('num_nonnulls(lexeme_id, slot) = 1', name='lexeme_or_slot'),)

    idiom_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey('lexemes.id', ondelete='CASCADE'), primary_key=True
    )
    # The word's place in the idiom, from 0
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    # Empty for an open slot
    lexeme_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey('lexemes.id'))
    # What fills an open slot (a person)
    slot: Mapped[str | None] = mapped_column(Text)


class LexemeForm(Base):
    """Every form of a word, cached the first time anyone opens its table (filled from S2-04)."""

    __tablename__ = 'lexeme_forms'
    __table_args__ = (
        UniqueConstraint('lexeme_id', 'feats', 'form'),
        CheckConstraint(_in('found_by', ('library', 'claude')), name='found_by_known'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    lexeme_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('lexemes.id', ondelete='CASCADE'))
    # NFC
    form: Mapped[str] = mapped_column(Text)
    feats: Mapped[dict[str, Any]] = mapped_column(JSONB)
    is_irregular: Mapped[bool] = mapped_column(server_default=false())
    found_by: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
