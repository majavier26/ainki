"""the dictionary: grammar_values, form_patterns, lexemes, lexeme_senses, sense_glosses,
lexeme_parts and lexeme_forms, with the lexeme_kind enum

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-15

Reviewed by hand. Autogenerate gets these wrong or leaves them out, so they are written here:
- lexeme_kind is created before the tables and dropped after them; cefr already exists (0001).
- lexemes' unique key is NULLS NOT DISTINCT (Postgres 15+), so a word with no noun class
  can't be inserted twice.
- sense_glosses' lower(term) indexes, and the upos, found_by and num_nonnulls checks.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0002'
down_revision: str | Sequence[str] | None = '0001'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

cefr = postgresql.ENUM(name='cefr', create_type=False)
lexeme_kind = postgresql.ENUM(
    'word', 'expression', 'idiom', 'affix', name='lexeme_kind', create_type=False
)

UPOS = 'ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X'.split()


def _id() -> sa.Column:
    return sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False)


def _created_at() -> sa.Column:
    return sa.Column(
        'created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False
    )


def _language_fk(table: str, column: str = 'language_code') -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column], ['languages.code'], name=op.f(f'fk_{table}_{column}_languages')
    )


def upgrade() -> None:
    lexeme_kind.create(op.get_bind())

    op.create_table(
        'grammar_values',
        _id(),
        sa.Column('language_code', sa.Text(), nullable=False),
        sa.Column('feature', sa.Text(), nullable=False),
        sa.Column('ud_value', sa.Text(), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('hint', sa.Text(), nullable=True),
        sa.Column('pairs_with_id', sa.BigInteger(), nullable=True),
        sa.Column('sort_order', sa.SmallInteger(), nullable=False),
        _language_fk('grammar_values'),
        sa.ForeignKeyConstraint(
            ['pairs_with_id'],
            ['grammar_values.id'],
            name=op.f('fk_grammar_values_pairs_with_id_grammar_values'),
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_grammar_values')),
        sa.UniqueConstraint(
            'language_code',
            'feature',
            'ud_value',
            name=op.f('uq_grammar_values_language_code_feature_ud_value'),
        ),
    )

    op.create_table(
        'form_patterns',
        _id(),
        sa.Column('language_code', sa.Text(), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('feats', postgresql.JSONB(), nullable=False),
        sa.Column('applies_to', postgresql.JSONB(), nullable=False),
        sa.Column('level', cefr, nullable=False),
        sa.Column('sort_order', sa.SmallInteger(), nullable=False),
        _language_fk('form_patterns'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_form_patterns')),
        sa.UniqueConstraint(
            'language_code',
            'feats',
            'applies_to',
            name=op.f('uq_form_patterns_language_code_feats_applies_to'),
        ),
    )

    op.create_table(
        'lexemes',
        _id(),
        sa.Column('language_code', sa.Text(), nullable=False),
        sa.Column('lemma', sa.Text(), nullable=False),
        sa.Column('upos', sa.Text(), nullable=False),
        sa.Column('noun_class_id', sa.BigInteger(), nullable=True),
        sa.Column('feats', postgresql.JSONB(), nullable=True),
        sa.Column('reading', sa.Text(), nullable=True),
        sa.Column('kind', lexeme_kind, nullable=False),
        sa.Column('found_by', sa.Text(), nullable=False),
        _created_at(),
        sa.CheckConstraint(
            f'upos in ({", ".join(repr(u) for u in UPOS)})', name=op.f('ck_lexemes_upos_is_ud')
        ),
        sa.CheckConstraint(
            "found_by in ('tagger', 'claude', 'seed')", name=op.f('ck_lexemes_found_by_known')
        ),
        _language_fk('lexemes'),
        sa.ForeignKeyConstraint(
            ['noun_class_id'],
            ['grammar_values.id'],
            name=op.f('fk_lexemes_noun_class_id_grammar_values'),
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lexemes')),
        sa.UniqueConstraint(
            'language_code',
            'lemma',
            'upos',
            'noun_class_id',
            name=op.f('uq_lexemes_language_code_lemma_upos_noun_class_id'),
            postgresql_nulls_not_distinct=True,
        ),
    )

    op.create_table(
        'lexeme_senses',
        _id(),
        sa.Column('lexeme_id', sa.BigInteger(), nullable=False),
        sa.Column('sense_order', sa.SmallInteger(), nullable=False),
        sa.Column('literal', sa.Text(), nullable=True),
        sa.Column('model', sa.Text(), nullable=False),
        sa.Column('prompt_version', sa.Text(), nullable=False),
        _created_at(),
        sa.ForeignKeyConstraint(
            ['lexeme_id'],
            ['lexemes.id'],
            name=op.f('fk_lexeme_senses_lexeme_id_lexemes'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lexeme_senses')),
        sa.UniqueConstraint(
            'lexeme_id', 'sense_order', name=op.f('uq_lexeme_senses_lexeme_id_sense_order')
        ),
    )

    op.create_table(
        'sense_glosses',
        sa.Column('sense_id', sa.BigInteger(), nullable=False),
        sa.Column('gloss_language', sa.Text(), nullable=False),
        sa.Column('position', sa.SmallInteger(), nullable=False),
        sa.Column('term', sa.Text(), nullable=False),
        sa.Column('note', sa.Text(), nullable=True),
        _language_fk('sense_glosses', 'gloss_language'),
        sa.ForeignKeyConstraint(
            ['sense_id'],
            ['lexeme_senses.id'],
            name=op.f('fk_sense_glosses_sense_id_lexeme_senses'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint(
            'sense_id', 'gloss_language', 'position', name=op.f('pk_sense_glosses')
        ),
    )
    # One meaning can't list the same gloss twice in different case (Hoard, hoard)
    op.create_index(
        'ix_sense_glosses_sense_id_gloss_language_lower_term',
        'sense_glosses',
        ['sense_id', 'gloss_language', sa.literal_column('lower(term)')],
        unique=True,
    )
    # The English lookup: hoard → acaparar, acumular
    op.create_index(
        'ix_sense_glosses_gloss_language_lower_term',
        'sense_glosses',
        ['gloss_language', sa.literal_column('lower(term)')],
    )

    op.create_table(
        'lexeme_parts',
        sa.Column('idiom_id', sa.BigInteger(), nullable=False),
        sa.Column('position', sa.SmallInteger(), nullable=False),
        sa.Column('lexeme_id', sa.BigInteger(), nullable=True),
        sa.Column('slot', sa.Text(), nullable=True),
        sa.CheckConstraint(
            'num_nonnulls(lexeme_id, slot) = 1', name=op.f('ck_lexeme_parts_lexeme_or_slot')
        ),
        sa.ForeignKeyConstraint(
            ['idiom_id'],
            ['lexemes.id'],
            name=op.f('fk_lexeme_parts_idiom_id_lexemes'),
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['lexeme_id'], ['lexemes.id'], name=op.f('fk_lexeme_parts_lexeme_id_lexemes')
        ),
        sa.PrimaryKeyConstraint('idiom_id', 'position', name=op.f('pk_lexeme_parts')),
    )

    op.create_table(
        'lexeme_forms',
        _id(),
        sa.Column('lexeme_id', sa.BigInteger(), nullable=False),
        sa.Column('form', sa.Text(), nullable=False),
        sa.Column('feats', postgresql.JSONB(), nullable=False),
        sa.Column('is_irregular', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('found_by', sa.Text(), nullable=False),
        _created_at(),
        sa.CheckConstraint(
            "found_by in ('library', 'claude')", name=op.f('ck_lexeme_forms_found_by_known')
        ),
        sa.ForeignKeyConstraint(
            ['lexeme_id'],
            ['lexemes.id'],
            name=op.f('fk_lexeme_forms_lexeme_id_lexemes'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lexeme_forms')),
        sa.UniqueConstraint(
            'lexeme_id', 'feats', 'form', name=op.f('uq_lexeme_forms_lexeme_id_feats_form')
        ),
    )


def downgrade() -> None:
    op.drop_table('lexeme_forms')
    op.drop_table('lexeme_parts')
    op.drop_index('ix_sense_glosses_gloss_language_lower_term', table_name='sense_glosses')
    op.drop_index('ix_sense_glosses_sense_id_gloss_language_lower_term', table_name='sense_glosses')
    op.drop_table('sense_glosses')
    op.drop_table('lexeme_senses')
    op.drop_table('lexemes')
    op.drop_table('form_patterns')
    op.drop_table('grammar_values')
    lexeme_kind.drop(op.get_bind())
