"""users.password_hash

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-15

Not null with no default. That's safe because users is still empty: real users sign up from S0-03.
This is an ERD change: the ERD's users table lists password_hash.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0004'
down_revision: str | Sequence[str] | None = '0003'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('users', sa.Column('password_hash', sa.Text(), nullable=False))


def downgrade() -> None:
    op.drop_column('users', 'password_hash')
