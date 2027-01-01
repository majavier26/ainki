"""Sending a message and streaming Claude's reply."""

import json
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation, Message
from app.models.enums import GlossStatus, MessageRole
from app.prompts.chat import CHAT_PROMPT_VERSION, HISTORY_LIMIT

NEW_CHAT_TITLE = 'New chat'
TITLE_LENGTH = 40


def title_from(body: str) -> str:
    """The start of the first message, cut at a word boundary to 40 characters."""
    text = re.sub(r'\s+', ' ', body).strip()
    if len(text) <= TITLE_LENGTH:
        return text
    cut = text[:TITLE_LENGTH]
    space = cut.rfind(' ')
    return (cut[:space] if space > 0 else cut).rstrip() + '…'


@dataclass(frozen=True)
class Saved:
    """What a send should do once your message is saved."""

    # True only when this request inserted the message, not on a Retry
    inserted: bool
    # Set when the reply was already saved (while you were away): answer done with it
    answered_by: UUID | None = None


async def save_learner_message(
    session: AsyncSession, conversation: Conversation, message_id: UUID, body: str
) -> Saved:
    """Saves your message once, however many times it's sent. The browser makes the id, so a
    double tap or a Retry sends the same one, and the insert ignores an id it already has."""
    inserted = await session.scalar(
        insert(Message)
        .values(
            id=message_id,
            conversation_id=conversation.id,
            role=MessageRole.learner,
            body=body,
        )
        .on_conflict_do_nothing(index_elements=[Message.id])
        .returning(Message.id)
    )
    if inserted is not None:
        if conversation.title == NEW_CHAT_TITLE:
            conversation.title = title_from(body)
        conversation.updated_at = func.clock_timestamp()
        await session.commit()
        return Saved(inserted=True)

    existing = await session.get(Message, message_id)
    if (
        existing is None
        or existing.conversation_id != conversation.id
        or existing.role != MessageRole.learner
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, 'That message id is taken')
    following = await session.scalar(
        select(Message)
        .where(
            Message.conversation_id == conversation.id,
            tuple_(Message.created_at, Message.id) > tuple_(existing.created_at, existing.id),
        )
        .order_by(Message.created_at, Message.id)
        .limit(1)
    )
    if following is None:
        return Saved(inserted=False)  # a Retry of your last message
    if following.role == MessageRole.partner:
        return Saved(inserted=False, answered_by=following.id)
    raise HTTPException(status.HTTP_409_CONFLICT, 'Only your last message can be retried')


async def already_answered(partner_id: UUID) -> AsyncIterator[str]:
    yield sse('done', {'id': str(partner_id)})


def sse(event: str, data: object) -> str:
    return f'event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n'


async def recent_history(session: AsyncSession, conversation_id: UUID) -> list[Message]:
    newest_first = await session.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(HISTORY_LIMIT)
    )
    return list(reversed(newest_first.all()))


async def save_partner_message(
    session: AsyncSession, conversation_id: UUID, body: str, model: str
) -> Message:
    partner = Message(
        conversation_id=conversation_id,
        role=MessageRole.partner,
        body=body,
        model=model,
        prompt_version=CHAT_PROMPT_VERSION,
        gloss_status=GlossStatus.pending,
    )
    session.add(partner)
    conversation = await session.get(Conversation, conversation_id)
    if conversation is not None:
        conversation.updated_at = func.clock_timestamp()
    await session.commit()
    return partner
