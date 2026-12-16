"""The one place that talks to Claude. Everything else calls this gateway, and tests replace
it with tests.fakes.FakeClaude, so no test ever calls the real API."""

from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated, Literal, Protocol

import anthropic
from anthropic.types import MessageParam
from fastapi import Depends, HTTPException, status
from pydantic import BaseModel

from app.settings import Settings, get_settings

Effort = Literal['low', 'medium', 'high']


class ClaudeError(Exception):
    """Claude couldn't answer: an API error, a refusal, or an answer that didn't parse."""


class Claude(Protocol):
    def stream_text(
        self,
        *,
        model: str,
        system: str,
        messages: list[MessageParam],
        max_tokens: int,
        effort: Effort,
    ) -> AsyncIterator[str]:
        """Yields the reply in pieces. Raises ClaudeError, possibly after some pieces."""
        ...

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
        """A structured answer, validated against output_format. Raises ClaudeError."""
        ...


class AnthropicClaude:
    def __init__(self, client: anthropic.AsyncAnthropic) -> None:
        self._client = client

    async def stream_text(
        self,
        *,
        model: str,
        system: str,
        messages: list[MessageParam],
        max_tokens: int,
        effort: Effort,
    ) -> AsyncIterator[str]:
        try:
            async with self._client.messages.stream(
                model=model,
                max_tokens=max_tokens,
                system=system,
                messages=messages,
                output_config={'effort': effort},
                # Caches the history once a chat passes the model's minimum length
                cache_control={'type': 'ephemeral'},
            ) as stream:
                async for text in stream.text_stream:
                    yield text
                final = await stream.get_final_message()
        except anthropic.APIError as error:
            raise ClaudeError(f'Claude API error: {error}') from error
        if final.stop_reason == 'refusal':
            raise ClaudeError('Claude declined to answer')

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
        try:
            response = await self._client.messages.parse(
                model=model,
                max_tokens=max_tokens,
                system=system,
                messages=messages,
                output_format=output_format,
                output_config={'effort': effort},
            )
        except anthropic.APIError as error:
            raise ClaudeError(f'Claude API error: {error}') from error
        except ValueError as error:  # the answer didn't validate against output_format
            raise ClaudeError(f'Claude answered in the wrong shape: {error}') from error
        if response.stop_reason in ('refusal', 'max_tokens'):
            raise ClaudeError(f'Claude stopped early: {response.stop_reason}')
        if response.parsed_output is None:
            raise ClaudeError('Claude gave no parsable answer')
        return response.parsed_output


@lru_cache
def _client(api_key: str) -> anthropic.AsyncAnthropic:
    return anthropic.AsyncAnthropic(api_key=api_key)


def get_claude(settings: Annotated[Settings, Depends(get_settings)]) -> Claude:
    api_key = settings.anthropic_api_key
    if not api_key:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, 'Chat is off: ANTHROPIC_API_KEY is not set'
        )
    return AnthropicClaude(_client(api_key))


ClaudeDep = Annotated[Claude, Depends(get_claude)]
