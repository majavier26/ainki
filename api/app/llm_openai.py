"""The OpenAI gateway, used when AI_PROVIDER=openai (S1-06). Same two methods as AnthropicLLM,
through the Chat Completions API: streamed text, and native structured output for parse.

`effort` isn't sent: OpenAI takes a reasoning effort only on reasoning models, and refuses it
on the others, so it's left to the model's default."""

from collections.abc import AsyncIterator
from functools import lru_cache
from typing import cast

import openai
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel

from app.llm import ChatTurn, Effort, LLMError


def _messages(system: str, messages: list[ChatTurn]) -> list[ChatCompletionMessageParam]:
    """The system prompt first, then the turns in order."""
    turns = [{'role': turn['role'], 'content': turn['content']} for turn in messages]
    return cast(list[ChatCompletionMessageParam], [{'role': 'system', 'content': system}, *turns])


class OpenAILLM:
    name = 'The AI'

    def __init__(self, client: openai.AsyncOpenAI) -> None:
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
            stream = await self._client.chat.completions.create(
                model=model,
                messages=_messages(system, messages),
                max_completion_tokens=max_tokens,
                stream=True,
            )
            async for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                if delta.refusal:
                    raise LLMError('The model declined to answer')
                if delta.content:
                    yield delta.content
        except openai.OpenAIError as error:
            raise LLMError(f'OpenAI API error: {error}') from error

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
            completion = await self._client.chat.completions.parse(
                model=model,
                messages=_messages(system, messages),
                response_format=output_format,
                max_completion_tokens=max_tokens,
            )
        except openai.LengthFinishReasonError as error:
            raise LLMError('The model stopped early: length') from error
        except openai.OpenAIError as error:
            raise LLMError(f'OpenAI API error: {error}') from error
        except ValueError as error:  # the answer didn't validate against output_format
            raise LLMError(f'The model answered in the wrong shape: {error}') from error
        if not completion.choices:
            raise LLMError('The model gave no answer')
        choice = completion.choices[0]
        if choice.message.refusal:
            raise LLMError('The model declined to answer')
        if choice.finish_reason == 'length':
            raise LLMError('The model stopped early: length')
        if choice.message.parsed is None:
            raise LLMError('The model gave no parsable answer')
        return choice.message.parsed


@lru_cache
def openai_client(api_key: str) -> openai.AsyncOpenAI:
    return openai.AsyncOpenAI(api_key=api_key)
