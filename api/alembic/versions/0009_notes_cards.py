"""notes and cards: what you learn, and one card per direction

Revision ID: 0009
Revises: 0007 (relinked to 0008 at merge)
Create Date: 2027-01-01

Written by hand (S1-05, LOCAL-1001):
- The three enums are created before the tables and dropped after them.
- The source check is one case on source: each source may point only at its own kind of row.
  "May", not "must": source_message_id is set null when a chat is deleted.
- Two partial unique indexes: word notes by language, word and meaning; sentence notes by
  language and lower(front). Soft-deleted notes don't count.
- cards.due_at is indexed for S2-01's review queue.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0009'
# 0008 (S1-04, corrections) is built on another branch: this is relinked to it at merge
down_revision: str | Sequence[str] | None = '0007'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# create_type=False: the enums are created and dropped explicitly below
note_source = postgresql.ENUM(
    'chat', 'roleplay', 'news', 'deck', 'manual', name='note_source', create_type=False
)
card_direction = postgresql.ENUM('recognize', 'produce', name='card_direction', create_type=False)
card_state = postgresql.ENUM(
    'new', 'learning', 'review', 'relearning', name='card_state', create_type=False
)

SOURCE_POINTS_RIGHT = """case source
    when 'chat' then num_nonnulls(source_article_id, source_entry_id) = 0
    when 'roleplay' then num_nonnulls(source_article_id, source_entry_id) = 0
    when 'news' then num_nonnulls(source_message_id, source_entry_id) = 0
    when 'deck' then num_nonnulls(source_message_id, source_article_id) = 0
    when 'manual' then num_nonnulls(source_message_id, source_article_id, source_entry_id) = 0
end"""


def upgrade() -> None:
    bind = op.get_bind()
    note_source.create(bind)
    card_direction.create(bind)
    card_state.create(bind)

    op.create_table(
        'notes',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_language_id', sa.Uuid(), nullable=False),
        sa.Column('lexeme_id', sa.BigInteger(), nullable=True),
        sa.Column('sense_id', sa.BigInteger(), nullable=True),
        sa.Column('example_sentence_id', sa.BigInteger(), nullable=True),
        sa.Column('front', sa.Text(), nullable=False),
        sa.Column('back', sa.Text(), nullable=False),
        sa.Column('reading', sa.Text(), nullable=True),
        sa.Column('source', note_source, nullable=False),
        sa.Column('source_message_id', sa.Uuid(), nullable=True),
        # No foreign keys yet: S4-01 adds articles, S5-02 decks
        sa.Column('source_article_id', sa.Uuid(), nullable=True),
        sa.Column('source_entry_id', sa.Uuid(), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            '(lexeme_id is null) = (sense_id is null)', name=op.f('ck_notes_word_has_sense')
        ),
        sa.CheckConstraint(SOURCE_POINTS_RIGHT, name=op.f('ck_notes_source_points_right')),
        sa.CheckConstraint('front is nfc normalized', name=op.f('ck_notes_front_is_nfc')),
        sa.CheckConstraint("front <> ''", name=op.f('ck_notes_front_not_empty')),
        sa.CheckConstraint("back <> ''", name=op.f('ck_notes_back_not_empty')),
        sa.ForeignKeyConstraint(
            ['user_language_id'],
            ['user_languages.id'],
            name=op.f('fk_notes_user_language_id_user_languages'),
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['lexeme_id'], ['lexemes.id'], name=op.f('fk_notes_lexeme_id_lexemes')
        ),
        sa.ForeignKeyConstraint(
            ['sense_id'], ['lexeme_senses.id'], name=op.f('fk_notes_sense_id_lexeme_senses')
        ),
        sa.ForeignKeyConstraint(
            ['example_sentence_id'],
            ['sentences.id'],
            name=op.f('fk_notes_example_sentence_id_sentences'),
            ondelete='SET NULL',
        ),
        sa.ForeignKeyConstraint(
            ['source_message_id'],
            ['messages.id'],
            name=op.f('fk_notes_source_message_id_messages'),
            ondelete='SET NULL',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_notes')),
    )
    op.create_index(
        'ix_notes_user_language_id_lexeme_id_sense_id',
        'notes',
        ['user_language_id', 'lexeme_id', 'sense_id'],
        unique=True,
        postgresql_where=sa.text('deleted_at is null and lexeme_id is not null'),
    )
    op.create_index(
        'ix_notes_user_language_id_lower_front',
        'notes',
        ['user_language_id', sa.literal_column('lower(front)')],
        unique=True,
        postgresql_where=sa.text('deleted_at is null and lexeme_id is null'),
    )

    op.create_table(
        'cards',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('note_id', sa.Uuid(), nullable=False),
        sa.Column('direction', card_direction, nullable=False),
        sa.Column('state', card_state, server_default='new', nullable=False),
        sa.Column('stability', sa.REAL(), nullable=True),
        sa.Column('difficulty', sa.REAL(), nullable=True),
        sa.Column(
            'due_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False
        ),
        sa.Column('last_review_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reps', sa.Integer(), server_default='0', nullable=False),
        sa.Column('lapses', sa.Integer(), server_default='0', nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.CheckConstraint('reps >= 0', name=op.f('ck_cards_reps_not_negative')),
        sa.CheckConstraint('lapses >= 0', name=op.f('ck_cards_lapses_not_negative')),
        sa.ForeignKeyConstraint(
            ['note_id'], ['notes.id'], name=op.f('fk_cards_note_id_notes'), ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_cards')),
        sa.UniqueConstraint('note_id', 'direction', name=op.f('uq_cards_note_id_direction')),
    )
    op.create_index('ix_cards_due_at', 'cards', ['due_at'])


def downgrade() -> None:
    op.drop_index('ix_cards_due_at', table_name='cards')
    op.drop_table('cards')
    op.drop_index('ix_notes_user_language_id_lower_front', table_name='notes')
    op.drop_index('ix_notes_user_language_id_lexeme_id_sense_id', table_name='notes')
    op.drop_table('notes')
    bind = op.get_bind()
    card_state.drop(bind)
    card_direction.drop(bind)
    note_source.drop(bind)
