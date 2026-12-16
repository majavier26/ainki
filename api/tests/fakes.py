"""Stand-ins for the outside world. No test calls the real Claude API."""

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

from anthropic.types import MessageParam
from pydantic import BaseModel

from app.claude import ClaudeError, Effort


@dataclass
class ScriptedReply:
    pieces: list[str]
    # Raise ClaudeError after this many pieces: 0 fails before the first one
    fail_after: int | None = None
    # Wait for FakeClaude.gate after this many pieces, setting FakeClaude.paused meanwhile
    pause_after: int | None = None


@dataclass
class FakeClaude:
    """Streams replies queued with reply(), and returns answers queued with answer().
    Every call's arguments are kept in calls, so tests can check the prompt."""

    replies: list[ScriptedReply] = field(default_factory=list)
    answers: list[BaseModel | ClaudeError] = field(default_factory=list)
    calls: list[dict[str, Any]] = field(default_factory=list)
    # A reply with pause_after sets paused when it stops, and goes on once gate is set
    paused: asyncio.Event = field(default_factory=asyncio.Event)
    gate: asyncio.Event = field(default_factory=asyncio.Event)

    def reply(
        self, *pieces: str, fail_after: int | None = None, pause_after: int | None = None
    ) -> None:
        self.replies.append(ScriptedReply(list(pieces), fail_after, pause_after))

    def answer(self, answer: BaseModel | ClaudeError) -> None:
        self.answers.append(answer)

    async def stream_text(
        self,
        *,
        model: str,
        system: str,
        messages: list[MessageParam],
        max_tokens: int,
        effort: Effort,
    ) -> AsyncIterator[str]:
        self.calls.append(
            {'model': model, 'system': system, 'messages': messages, 'effort': effort}
        )
        if not self.replies:
            raise AssertionError('FakeClaude was asked for a reply nobody queued')
        script = self.replies.pop(0)
        for index, piece in enumerate(script.pieces):
            if script.pause_after == index:
                self.paused.set()
                await self.gate.wait()
            if script.fail_after == index:
                raise ClaudeError('scripted failure')
            yield piece
        if script.fail_after is not None and script.fail_after >= len(script.pieces):
            raise ClaudeError('scripted failure')

    async def parse[T: BaseModel](
        self,
        *,
        model: str,
        system: str,
        messages: list[MessageParam],
        output_format: type[T],
        max_tokens: int,
        effort: Effort,
    ) -> T:
        self.calls.append(
            {'model': model, 'system': system, 'messages': messages, 'effort': effort}
        )
        if not self.answers:
            raise AssertionError('FakeClaude was asked for an answer nobody queued')
        answer = self.answers.pop(0)
        if isinstance(answer, ClaudeError):
            raise answer
        if not isinstance(answer, output_format):
            raise AssertionError(f'queued a {type(answer).__name__}, not {output_format.__name__}')
        return answer
