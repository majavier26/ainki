"""corrections: mistake_types (7 rows), grammar_points, corrections and correction_items

Revision ID: 0008
Revises: 0007
Create Date: 2027-01-01

Written by hand (S1-04, LOCAL-0906):
- correction_op and grammar_point_source are created before the tables and dropped after them.
- mistake_types gets its 7 rows here, and nothing else ever writes to it.
- grammar_points: a topic has no parent and no mistake type, a rule has both. The unique index
  is on lower(name) with nulls not distinct, so a topic (parent_id null) can't be added twice in
  any case. No proposed status (Q11): what Claude adds is active at once.
- correction_items' checks tie each operation to its empty side.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0008'
down_revision: str | Sequence[str] | None = '0007'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# create_type=False: the enums are created and dropped explicitly below
correction_op = postgresql.ENUM(
    'missing', 'unnecessary', 'replaced', name='correction_op', create_type=False
)
grammar_point_source = postgresql.ENUM(
    'seed', 'claude', name='grammar_point_source', create_type=False
)

MISTAKE_TYPES = [
    {'id': 1, 'code': 'form', 'name': 'Form'},
    {'id': 2, 'code': 'agreement', 'name': 'Agreement'},
    {'id': 3, 'code': 'word_choice', 'name': 'Word choice'},
    {'id': 4, 'code': 'function_word', 'name': 'Function word'},
    {'id': 5, 'code': 'order', 'name': 'Word order'},
    {'id': 6, 'code': 'spelling', 'name': 'Spelling'},
    {'id': 7, 'code': 'naturalness', 'name': 'Naturalness'},
]


def upgrade() -> None:
    correction_op.create(op.get_bind())
    grammar_point_source.create(op.get_bind())

    mistake_types = op.create_table(
        'mistake_types',
        sa.Column('id', sa.SmallInteger(), autoincrement=False, nullable=False),
        sa.Column('code', sa.Text(), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_mistake_types')),
        sa.UniqueConstraint('code', name=op.f('uq_mistake_types_code')),
    )
    op.bulk_insert(mistake_types, MISTAKE_TYPES)

    op.create_table(
        'grammar_points',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column('language_code', sa.Text(), nullable=False),
        sa.Column('parent_id', sa.BigInteger(), nullable=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('mistake_type_id', sa.SmallInteger(), nullable=True),
        sa.Column('source', grammar_point_source, nullable=False),
        sa.Column('model', sa.Text(), nullable=True),
        sa.Column('prompt_version', sa.Text(), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.CheckConstraint(
            '(parent_id is null) = (mistake_type_id is null)',
            name=op.f('ck_grammar_points_rule_has_mistake_type'),
        ),
        sa.CheckConstraint(
            "(source = 'claude') = (model is not null)",
            name=op.f('ck_grammar_points_claude_has_model'),
        ),
        sa.CheckConstraint(
            '(model is null) = (prompt_version is null)',
            name=op.f('ck_grammar_points_model_has_prompt'),
        ),
        sa.ForeignKeyConstraint(
            ['language_code'],
            ['languages.code'],
            name=op.f('fk_grammar_points_language_code_languages'),
        ),
        sa.ForeignKeyConstraint(
            ['parent_id'],
            ['grammar_points.id'],
            name=op.f('fk_grammar_points_parent_id_grammar_points'),
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['mistake_type_id'],
            ['mistake_types.id'],
            name=op.f('fk_grammar_points_mistake_type_id_mistake_types'),
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_grammar_points')),
    )
    op.create_index(
        'uq_grammar_points_language_code_parent_id_lower_name',
        'grammar_points',
        ['language_code', 'parent_id', sa.text('lower(name)')],
        unique=True,
        postgresql_nulls_not_distinct=True,
    )

    op.create_table(
        'corrections',
        sa.Column('message_id', sa.Uuid(), nullable=False),
        sa.Column('better', sa.Text(), nullable=False),
        sa.Column('explained_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('model', sa.Text(), nullable=False),
        sa.Column('prompt_version', sa.Text(), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.CheckConstraint('better is nfc normalized', name=op.f('ck_corrections_better_is_nfc')),
        sa.ForeignKeyConstraint(
            ['message_id'],
            ['messages.id'],
            name=op.f('fk_corrections_message_id_messages'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('message_id', name=op.f('pk_corrections')),
    )

    op.create_table(
        'correction_items',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column('correction_id', sa.Uuid(), nullable=False),
        sa.Column('position', sa.SmallInteger(), nullable=False),
        sa.Column('operation', correction_op, nullable=False),
        sa.Column('start', sa.Integer(), nullable=False),
        sa.Column('end', sa.Integer(), nullable=False),
        sa.Column('better_start', sa.Integer(), nullable=False),
        sa.Column('better_end', sa.Integer(), nullable=False),
        sa.Column('original', sa.Text(), nullable=False),
        sa.Column('replacement', sa.Text(), nullable=False),
        sa.Column('mistake_type_id', sa.SmallInteger(), nullable=False),
        sa.Column('grammar_point_id', sa.BigInteger(), nullable=True),
        sa.Column('note', sa.Text(), nullable=False),
        sa.Column('feats_changed', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.CheckConstraint(
            '0 <= start and start <= "end"', name=op.f('ck_correction_items_start_end')
        ),
        sa.CheckConstraint(
            "(operation = 'missing') = (start = \"end\" and original = '')",
            name=op.f('ck_correction_items_missing_is_empty'),
        ),
        sa.CheckConstraint(
            "(operation = 'unnecessary') = (replacement = '')",
            name=op.f('ck_correction_items_unnecessary_has_no_replacement'),
        ),
        sa.CheckConstraint(
            "operation <> 'replaced' or (original <> '' and replacement <> '')",
            name=op.f('ck_correction_items_replaced_has_both'),
        ),
        sa.ForeignKeyConstraint(
            ['correction_id'],
            ['corrections.message_id'],
            name=op.f('fk_correction_items_correction_id_corrections'),
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['mistake_type_id'],
            ['mistake_types.id'],
            name=op.f('fk_correction_items_mistake_type_id_mistake_types'),
        ),
        sa.ForeignKeyConstraint(
            ['grammar_point_id'],
            ['grammar_points.id'],
            name=op.f('fk_correction_items_grammar_point_id_grammar_points'),
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_correction_items')),
        sa.UniqueConstraint(
            'correction_id', 'position', name=op.f('uq_correction_items_correction_id_position')
        ),
    )


def downgrade() -> None:
    op.drop_table('correction_items')
    op.drop_table('corrections')
    op.drop_index(
        'uq_grammar_points_language_code_parent_id_lower_name', table_name='grammar_points'
    )
    op.drop_table('grammar_points')
    op.drop_table('mistake_types')
    grammar_point_source.drop(op.get_bind())
    correction_op.drop(op.get_bind())
