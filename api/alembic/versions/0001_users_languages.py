"""users, languages and user_languages, with the cefr, text_direction and gloss_view enums

Revision ID: 0001
Revises:
Create Date: 2026-12-15

Reviewed by hand: the enums are created before the tables and dropped after them, the
gen_random_uuid() defaults are present, and the partial unique index allows one current
language per user.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# create_type=False: the enums are created and dropped explicitly below, not by create_table
cefr = postgresql.ENUM('A1', 'A2', 'B1', 'B2', 'C1', 'C2', name='cefr', create_type=False)
text_direction = postgresql.ENUM('ltr', 'rtl', name='text_direction', create_type=False)
gloss_view = postgresql.ENUM('meaning', 'word_by_word', name='gloss_view', create_type=False)


def upgrade() -> None:
    bind = op.get_bind()
    cefr.create(bind)
    text_direction.create(bind)
    gloss_view.create(bind)

    op.create_table(
        'languages',
        sa.Column('code', sa.Text(), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('latin_script', sa.Boolean(), nullable=False),
        sa.Column('direction', text_direction, server_default='ltr', nullable=False),
        sa.Column('split_words', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('shows_paradigms', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.PrimaryKeyConstraint('code', name=op.f('pk_languages')),
    )

    op.create_table(
        'users',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('email', sa.Text(), nullable=False),
        sa.Column('display_name', sa.Text(), nullable=False),
        sa.Column('timezone', sa.Text(), nullable=False),
        sa.Column('gloss_language', sa.Text(), server_default='en', nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ['gloss_language'], ['languages.code'], name=op.f('fk_users_gloss_language_languages')
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
        sa.UniqueConstraint('email', name=op.f('uq_users_email')),
    )

    op.create_table(
        'user_languages',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('language_code', sa.Text(), nullable=False),
        sa.Column('level', cefr, nullable=False),
        sa.Column(
            'target_retention',
            sa.Numeric(precision=3, scale=2),
            server_default='0.90',
            nullable=False,
        ),
        sa.Column('gloss_view', gloss_view, server_default='meaning', nullable=False),
        sa.Column('is_current', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.CheckConstraint(
            'target_retention between 0.70 and 0.97',
            name=op.f('ck_user_languages_target_retention_range'),
        ),
        sa.ForeignKeyConstraint(
            ['language_code'],
            ['languages.code'],
            name=op.f('fk_user_languages_language_code_languages'),
        ),
        sa.ForeignKeyConstraint(
            ['user_id'],
            ['users.id'],
            name=op.f('fk_user_languages_user_id_users'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_user_languages')),
        sa.UniqueConstraint(
            'user_id', 'language_code', name=op.f('uq_user_languages_user_id_language_code')
        ),
    )
    # At most one current language per user. Not in the ERD, but the switcher depends on it
    op.create_index(
        'ix_user_languages_one_current',
        'user_languages',
        ['user_id'],
        unique=True,
        postgresql_where=sa.text('is_current'),
    )


def downgrade() -> None:
    op.drop_index('ix_user_languages_one_current', table_name='user_languages')
    op.drop_table('user_languages')
    op.drop_table('users')
    op.drop_table('languages')

    bind = op.get_bind()
    gloss_view.drop(bind)
    text_direction.drop(bind)
    cefr.drop(bind)
