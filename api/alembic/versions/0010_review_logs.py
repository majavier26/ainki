"""review_logs, exercise_type and cards.step: reviewing cards with FSRS

Revision ID: 0010
Revises: 0009
Create Date: 2027-01-01

Written by hand (S2-01, LOCAL-1101):
- exercise_type is created whole, inflect included, so S2-04 needs no alter type.
- cards.step keeps the fsrs package's learning step. Every existing card is new, so it needs
  no backfill.
- review_logs is insert-only. card_id is nullable with a check that it's set, so S2-04 can
  swap the check for "a card or a form skill" without altering the column.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0010'
down_revision: str | Sequence[str] | None = '0009'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# create_type=False: created and dropped explicitly below
exercise_type = postgresql.ENUM(
    'flashcard',
    'choose',
    'choose_reverse',
    'match',
    'build_to_english',
    'build_to_target',
    'fill_blank',
    'type_answer',
    'inflect',
    name='exercise_type',
    create_type=False,
)
card_state = postgresql.ENUM(name='card_state', create_type=False)


def upgrade() -> None:
    exercise_type.create(op.get_bind())

    op.add_column('cards', sa.Column('step', sa.SmallInteger(), nullable=True))
    op.create_check_constraint(op.f('ck_cards_step_not_negative'), 'cards', 'step >= 0')

    op.create_table(
        'review_logs',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column('card_id', sa.Uuid(), nullable=True),
        sa.Column('model_id', sa.Uuid(), nullable=True),
        sa.Column('rating', sa.SmallInteger(), nullable=False),
        sa.Column('exercise', exercise_type, nullable=False),
        sa.Column('answer', sa.Text(), nullable=True),
        sa.Column(
            'reviewed_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column('elapsed_days', sa.REAL(), nullable=False),
        sa.Column('predicted_recall', sa.REAL(), nullable=True),
        sa.Column('state_before', card_state, nullable=False),
        sa.Column('state_after', card_state, nullable=False),
        sa.Column('stability_before', sa.REAL(), nullable=True),
        sa.Column('difficulty_before', sa.REAL(), nullable=True),
        sa.Column('stability_after', sa.REAL(), nullable=False),
        sa.Column('difficulty_after', sa.REAL(), nullable=False),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.CheckConstraint('card_id is not null', name=op.f('ck_review_logs_has_card')),
        sa.CheckConstraint('rating between 1 and 4', name=op.f('ck_review_logs_rating_range')),
        sa.CheckConstraint('elapsed_days >= 0', name=op.f('ck_review_logs_elapsed_not_negative')),
        sa.CheckConstraint(
            'predicted_recall between 0 and 1', name=op.f('ck_review_logs_recall_range')
        ),
        sa.CheckConstraint("state_after <> 'new'", name=op.f('ck_review_logs_after_not_new')),
        sa.CheckConstraint(
            "(state_before = 'new') = (stability_before is null and difficulty_before is null)",
            name=op.f('ck_review_logs_new_has_no_before'),
        ),
        sa.CheckConstraint('duration_ms >= 0', name=op.f('ck_review_logs_duration_not_negative')),
        sa.ForeignKeyConstraint(
            ['card_id'],
            ['cards.id'],
            name=op.f('fk_review_logs_card_id_cards'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_review_logs')),
    )
    op.create_index('ix_review_logs_card_id_reviewed_at', 'review_logs', ['card_id', 'reviewed_at'])
    op.create_index('ix_review_logs_reviewed_at', 'review_logs', ['reviewed_at'])


def downgrade() -> None:
    op.drop_index('ix_review_logs_reviewed_at', table_name='review_logs')
    op.drop_index('ix_review_logs_card_id_reviewed_at', table_name='review_logs')
    op.drop_table('review_logs')
    op.drop_constraint(op.f('ck_cards_step_not_negative'), 'cards', type_='check')
    op.drop_column('cards', 'step')
    exercise_type.drop(op.get_bind())
