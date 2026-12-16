"""Sending a message and streaming Claude's reply."""

import json
import re
import unicodedata
from collections.abc import AsyncIterator
from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.claude import Claude, ClaudeError
from app.db import SessionFactory
from app.models import Conversation, Message
from app.models.enums import MessageRole
from app.prompts.chat import CHAT_PROMPT_VERSION, HISTORY_LIMIT, chat_history

NEW_CHAT_TITLE = 'New chat'
TITLE_LENGTH = 40
MAX_REPLY_TOKENS = 1024
REPLY_FAILED = "Claude couldn't reply. Try again."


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
    )
    session.add(partner)
    conversation = await session.get(Conversation, conversation_id)
    if conversation is not None:
        conversation.updated_at = func.clock_timestamp()
    await session.commit()
    return partner


async def reply_events(
    *,
    claude: Claude,
    session_factory: SessionFactory,
    conversation_id: UUID,
    system: str,
    history: list[Message],
    model: str,
) -> AsyncIterator[str]:
    """Streams the reply as server-sent events, then saves it whole. A failure at any point
    saves nothing, not even the pieces already sent."""
    parts: list[str] = []
    try:
        async for piece in claude.stream_text(
            model=model,
            system=system,
            messages=chat_history(history),
            max_tokens=MAX_REPLY_TOKENS,
            effort='low',
        ):
            parts.append(piece)
            yield sse('delta', piece)
    except ClaudeError:
        yield sse('error', {'detail': REPLY_FAILED})
        return

    body = unicodedata.normalize('NFC', ''.join(parts).strip())
    if not body or len(body) > 4000:
        yield sse('error', {'detail': REPLY_FAILED})
        return
    async with session_factory() as session:
        partner = await save_partner_message(session, conversation_id, body, model)
    yield sse('done', {'id': str(partner.id)})
