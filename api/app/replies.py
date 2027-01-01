"""Writing the partner's reply in a task of its own.

When the browser disconnects, Starlette stops the response's generator, so code after its
last yield never runs. The reply therefore doesn't live in the generator: a task streams from
the model, puts each piece on a queue and saves the reply itself. The response only reads the
queue, and if the browser leaves, the task carries on and saves the reply anyway."""

import asyncio
import logging
import unicodedata
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from app.chat import save_partner_message, sse
from app.db import SessionFactory
from app.jobs import spawn
from app.llm import LLM, LLMError
from app.models import Message
from app.prompts.chat import chat_history

logger = logging.getLogger(__name__)

MAX_REPLY_TOKENS = 1024
MAX_BODY_LENGTH = 4000


def reply_failed(llm: LLM) -> str:
    """What the learner reads when a reply fails: "Claude couldn't reply. Try again."."""
    return f"{llm.name} couldn't reply. Try again."


@dataclass(frozen=True)
class ReplyEvent:
    name: Literal['delta', 'done', 'error']
    data: object


# The reply being written for each conversation right now, cleared when its task ends
_replying: dict[UUID, asyncio.Task[None]] = {}


def is_replying(conversation_id: UUID) -> bool:
    return conversation_id in _replying


def start_reply(
    *,
    llm: LLM,
    session_factory: SessionFactory,
    conversation_id: UUID,
    system: str,
    history: list[Message],
    model: str,
    on_saved: Callable[[UUID], object] | None = None,
) -> tuple[asyncio.Queue[ReplyEvent], asyncio.Task[None]]:
    """Starts writing the reply. Call it with no await between it and an is_replying check,
    so two sends can't both start one."""
    queue: asyncio.Queue[ReplyEvent] = asyncio.Queue()
    task = spawn(
        write_reply(
            queue,
            llm=llm,
            session_factory=session_factory,
            conversation_id=conversation_id,
            system=system,
            history=history,
            model=model,
            on_saved=on_saved,
        )
    )
    _replying[conversation_id] = task

    def forget(done: asyncio.Task[None]) -> None:
        if _replying.get(conversation_id) is done:
            del _replying[conversation_id]

    task.add_done_callback(forget)
    return queue, task


async def write_reply(
    queue: asyncio.Queue[ReplyEvent],
    *,
    llm: LLM,
    session_factory: SessionFactory,
    conversation_id: UUID,
    system: str,
    history: list[Message],
    model: str,
    on_saved: Callable[[UUID], object] | None = None,
) -> None:
    """Streams the reply onto queue, then saves it whole and puts done. A failure at any point
    saves nothing, not even the pieces already sent, and puts error. Never raises. on_saved
    gets the saved reply's id, once it's committed: it starts the gloss job (S1-02)."""
    parts: list[str] = []
    try:
        async for piece in llm.stream_text(
            model=model,
            system=system,
            messages=chat_history(history),
            max_tokens=MAX_REPLY_TOKENS,
            effort='low',
        ):
            parts.append(piece)
            queue.put_nowait(ReplyEvent('delta', piece))

        body = unicodedata.normalize('NFC', ''.join(parts).strip())
        if not body or len(body) > MAX_BODY_LENGTH:
            raise LLMError(f'unusable reply of {len(body)} characters')
        async with session_factory() as session:
            partner = await save_partner_message(session, conversation_id, body, model)
    except LLMError as error:
        logger.warning('Reply to conversation %s failed: %s', conversation_id, error)
        queue.put_nowait(ReplyEvent('error', {'detail': reply_failed(llm)}))
    except Exception:
        logger.exception('Reply to conversation %s failed unexpectedly', conversation_id)
        queue.put_nowait(ReplyEvent('error', {'detail': reply_failed(llm)}))
    else:
        queue.put_nowait(ReplyEvent('done', {'id': str(partner.id)}))
        if on_saved is not None:
            try:
                on_saved(partner.id)
            except Exception:
                logger.exception('Starting the gloss job for message %s failed', partner.id)


async def read_events(queue: asyncio.Queue[ReplyEvent]) -> AsyncIterator[str]:
    """The response body: formats what the task puts on the queue, until done or error."""
    while True:
        event = await queue.get()
        yield sse(event.name, event.data)
        if event.name != 'delta':
            return
