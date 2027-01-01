"""word_lookups: each word I looked up in a gloss bubble

Revision ID: 0007
Revises: 0006
Create Date: 2027-01-01

Written by hand (S1-03, LOCAL-0804). Insert-only: no route updates or deletes a row. The
index serves "what did I look up lately" per language.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0007'
down_revision: str | Sequence[str] | None = '0006'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'word_lookups',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column('user_language_id', sa.Uuid(), nullable=False),
        sa.Column('sentence_id', sa.BigInteger(), nullable=False),
        sa.Column('segment', sa.Text(), nullable=False),
        sa.Column('lexeme_id', sa.BigInteger(), nullable=False),
        sa.Column(
            'looked_up_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ['user_language_id'],
            ['user_languages.id'],
            name=op.f('fk_word_lookups_user_language_id_user_languages'),
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['sentence_id'],
            ['sentences.id'],
            name=op.f('fk_word_lookups_sentence_id_sentences'),
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['lexeme_id'], ['lexemes.id'], name=op.f('fk_word_lookups_lexeme_id_lexemes')
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_word_lookups')),
    )
    op.create_index(
        'ix_word_lookups_user_language_id_looked_up_at',
        'word_lookups',
        ['user_language_id', 'looked_up_at'],
    )


def downgrade() -> None:
    op.drop_index('ix_word_lookups_user_language_id_looked_up_at', table_name='word_lookups')
    op.drop_table('word_lookups')
