"""messages.gloss_status: pending, done or failed, for partner messages only

Revision ID: 0006
Revises: 0005
Create Date: 2027-01-01

Written by hand (S1-02, LOCAL-0706):
- gloss_status is created before the column and dropped after it.
- Every partner message saved before this story is backfilled to pending, so it gets glossed
  the next time its thread is read. Only then is the check added.
- The check keeps the status on partner messages only.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0006'
down_revision: str | Sequence[str] | None = '0005'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# create_type=False: the enum is created and dropped explicitly below
gloss_status = postgresql.ENUM('pending', 'done', 'failed', name='gloss_status', create_type=False)


def upgrade() -> None:
    gloss_status.create(op.get_bind())
    op.add_column('messages', sa.Column('gloss_status', gloss_status, nullable=True))
    op.execute("update messages set gloss_status = 'pending' where role = 'partner'")
    op.create_check_constraint(
        op.f('ck_messages_partner_has_gloss_status'),
        'messages',
        "(role = 'partner') = (gloss_status is not null)",
    )


def downgrade() -> None:
    op.drop_constraint(op.f('ck_messages_partner_has_gloss_status'), 'messages', type_='check')
    op.drop_column('messages', 'gloss_status')
    gloss_status.drop(op.get_bind())
