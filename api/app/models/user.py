import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import Cefr, GlossView, cefr, gloss_view


class User(Base):
    """One person."""

    __tablename__ = 'users'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    # Stored lower-cased
    email: Mapped[str] = mapped_column(Text, unique=True)
    display_name: Mapped[str] = mapped_column(Text)
    # argon2, from pwdlib. Never compared with ==
    password_hash: Mapped[str] = mapped_column(Text)
    # An IANA name such as Asia/Manila. Streaks count days in this zone
    timezone: Mapped[str] = mapped_column(Text)
    # The language glosses are written in
    gloss_language: Mapped[str] = mapped_column(
        Text, ForeignKey('languages.code'), server_default='en'
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserLanguage(Base):
    """Each language a user studies. Almost everything they own hangs off this row."""

    __tablename__ = 'user_languages'
    __table_args__ = (
        UniqueConstraint('user_id', 'language_code'),
        CheckConstraint('target_retention between 0.70 and 0.97', name='target_retention_range'),
        # At most one current language per user: the switcher depends on it
        Index(
            'ix_user_languages_one_current',
            'user_id',
            unique=True,
            postgresql_where=text('is_current'),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'))
    language_code: Mapped[str] = mapped_column(Text, ForeignKey('languages.code'))
    level: Mapped[Cefr] = mapped_column(cefr)
    target_retention: Mapped[Decimal] = mapped_column(Numeric(3, 2), server_default='0.90')
    gloss_view: Mapped[GlossView] = mapped_column(gloss_view, server_default='meaning')
    is_current: Mapped[bool] = mapped_column(server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
