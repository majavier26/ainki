"""The one place that talks to an AI provider: Claude by default, OpenAI when AI_PROVIDER=openai
(S1-06). Everything else calls this gateway, and tests replace it with tests.fakes.FakeLLM, so
no test ever calls a real API. Nothing outside app/llm.py and app/llm_openai.py imports a
provider's SDK."""

from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated, Literal, Protocol, TypedDict, cast

import anthropic
from anthropic.types import MessageParam
from fastapi import Depends, HTTPException, status
from pydantic import BaseModel

from app.settings import Settings, get_settings

Effort = Literal['low', 'medium', 'high']


class ChatTurn(TypedDict):
    """One turn of a conversation, in the app's own shape. Each gateway converts it."""

    role: Literal['user', 'assistant']
    content: str


class LLMError(Exception):
    """The model couldn't answer: an API error, a refusal, or an answer that didn't parse."""


class LLM(Protocol):
    # How the app names the model to the learner: "Claude couldn't reply. Try again."
    name: str

    def stream_text(
        self,
        *,
        model: str,
        system: str,
        messages: list[ChatTurn],
        max_tokens: int,
        effort: Effort,
    ) -> AsyncIterator[str]:
        """Yields the reply in pieces. Raises LLMError, possibly after some pieces."""
        ...

    async def parse[T: BaseModel](
        self,
        *,
        model: str,
        system: str,
        messages: list[ChatTurn],
        output_format: type[T],
        max_tokens: int,
        effort: Effort,
    ) -> T:
        """A structured answer, validated against output_format. Raises LLMError."""
        ...


class AnthropicLLM:
    name = 'Claude'

    def __init__(self, client: anthropic.AsyncAnthropic) -> None:
        self._client = client

    async def stream_text(
        self,
        *,
        model: str,
        system: str,
        messages: list[ChatTurn],
        max_tokens: int,
        effort: Effort,
    ) -> AsyncIterator[str]:
        try:
            async with self._client.messages.stream(
                model=model,
                max_tokens=max_tokens,
                system=system,
                # A ChatTurn is already a valid MessageParam
                messages=cast(list[MessageParam], messages),
                output_config={'effort': effort},
                # Caches the history once a chat passes the model's minimum length
                cache_control={'type': 'ephemeral'},
            ) as stream:
                async for text in stream.text_stream:
                    yield text
                final = await stream.get_final_message()
        except anthropic.APIError as error:
            raise LLMError(f'Claude API error: {error}') from error
        if final.stop_reason == 'refusal':
            raise LLMError('Claude declined to answer')

    async def parse[T: BaseModel](
        self,
        *,
        model: str,
        system: str,
        messages: list[ChatTurn],
        output_format: type[T],
        max_tokens: int,
        effort: Effort,
    ) -> T:
        try:
            response = await self._client.messages.parse(
                model=model,
                max_tokens=max_tokens,
                system=system,
                messages=cast(list[MessageParam], messages),
                output_format=output_format,
                output_config={'effort': effort},
            )
        except anthropic.APIError as error:
            raise LLMError(f'Claude API error: {error}') from error
        except ValueError as error:  # the answer didn't validate against output_format
            raise LLMError(f'Claude answered in the wrong shape: {error}') from error
        if response.stop_reason in ('refusal', 'max_tokens'):
            raise LLMError(f'Claude stopped early: {response.stop_reason}')
        if response.parsed_output is None:
            raise LLMError('Claude gave no parsable answer')
        return response.parsed_output


@lru_cache
def _anthropic_client(api_key: str) -> anthropic.AsyncAnthropic:
    return anthropic.AsyncAnthropic(api_key=api_key)


def _chat_is_off(setting: str) -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, f'Chat is off: {setting} is not set')


def get_llm(settings: Annotated[Settings, Depends(get_settings)]) -> LLM:
    """The gateway for AI_PROVIDER. Answers 503, naming the setting, when its key is empty."""
    if settings.ai_provider == 'openai':
        # Imported here, so the Anthropic path never loads the OpenAI SDK
        from app.llm_openai import OpenAILLM, openai_client

        if not settings.openai_api_key:
            raise _chat_is_off('OPENAI_API_KEY')
        return OpenAILLM(openai_client(settings.openai_api_key))
    if not settings.anthropic_api_key:
        raise _chat_is_off('ANTHROPIC_API_KEY')
    return AnthropicLLM(_anthropic_client(settings.anthropic_api_key))


LLMDep = Annotated[LLM, Depends(get_llm)]


def get_optional_llm(settings: Annotated[Settings, Depends(get_settings)]) -> LLM | None:
    """The gateway, or None when its key is empty: for work a route does only if it can, such
    as re-running a stuck gloss job when a thread is read."""
    try:
        return get_llm(settings)
    except HTTPException:
        return None


OptionalLLMDep = Annotated[LLM | None, Depends(get_optional_llm)]
