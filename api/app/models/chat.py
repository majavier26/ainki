"""Chats: conversations and their messages."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import GlossStatus, MessageRole, gloss_status, message_role


class Conversation(Base):
    """A chat in one language. scenario_id is null for free chat."""

    __tablename__ = 'conversations'
    __table_args__ = (
        Index('ix_conversations_user_language_id_updated_at', 'user_language_id', 'updated_at'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_language_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('user_languages.id', ondelete='CASCADE')
    )
    # No foreign key yet: S4-01 adds scenarios. Always null in Sprint 1
    scenario_id: Mapped[uuid.UUID | None]
    # 'New chat' until the first message, then the start of that message
    title: Mapped[str] = mapped_column(Text)
    # When every roleplay goal was met (S4-01)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Bumped by every message, for sorting the Chats list
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Message(Base):
    """Every turn. A partner message's sentences are rows in sentences."""

    __tablename__ = 'messages'
    __table_args__ = (
        CheckConstraint('body is nfc normalized', name='body_is_nfc'),
        CheckConstraint('length(body) between 1 and 4000', name='body_length'),
        # Only Claude's messages record the model and prompt that wrote them
        CheckConstraint("(role = 'partner') = (model is not null)", name='partner_has_model'),
        CheckConstraint('(model is null) = (prompt_version is null)', name='model_has_prompt'),
        # Only partner messages are glossed (S1-02)
        CheckConstraint(
            "(role = 'partner') = (gloss_status is not null)", name='partner_has_gloss_status'
        ),
        Index('ix_messages_conversation_id_created_at', 'conversation_id', 'created_at'),
    )

    # Made by the browser for learner messages (LOCAL-0605), by the server for partner ones
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('conversations.id', ondelete='CASCADE')
    )
    role: Mapped[MessageRole] = mapped_column(message_role)
    body: Mapped[str] = mapped_column(Text)
    # Words the partner introduced that you might save (S1-02)
    new_terms: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    # pending until the gloss job finishes, then done or failed (S1-02). Null for learner messages
    gloss_status: Mapped[GlossStatus | None] = mapped_column(gloss_status)
    model: Mapped[str | None] = mapped_column(Text)
    prompt_version: Mapped[str | None] = mapped_column(Text)
    # clock_timestamp(), not now(): now() is fixed per transaction, so two messages saved in
    # one transaction would tie and the thread order would be wrong
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text('clock_timestamp()')
    )
