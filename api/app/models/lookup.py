"""Words I looked up in a bubble (S1-03). Insert-only: a signal, never edited."""

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class WordLookup(Base):
    __tablename__ = 'word_lookups'
    __table_args__ = (
        Index('ix_word_lookups_user_language_id_looked_up_at', 'user_language_id', 'looked_up_at'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    user_language_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('user_languages.id', ondelete='CASCADE')
    )
    sentence_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey('sentences.id', ondelete='CASCADE')
    )
    # The looked-up group's id in the sentence's segments, such as s2
    segment: Mapped[str] = mapped_column(Text)
    lexeme_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('lexemes.id'))
    looked_up_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
