"""The OpenAI gateway against a fake client: no test calls the real OpenAI API."""

from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any

import httpx
import openai
import pytest
from pydantic import BaseModel

from app.llm import LLMError
from app.llm_openai import OpenAILLM

REQUEST = httpx.Request('POST', 'https://api.openai.com/v1/chat/completions')


def chunk(content: str | None = None, refusal: str | None = None) -> Any:
    delta = SimpleNamespace(content=content, refusal=refusal)
    return SimpleNamespace(choices=[SimpleNamespace(delta=delta)])


class FakeCompletions:
    def __init__(self) -> None:
        self.chunks: list[Any] = []
        self.fail_after: int | None = None
        self.parsed: Any = None
        self.calls: list[dict[str, Any]] = []

    async def create(self, **kwargs: Any) -> AsyncIterator[Any]:
        self.calls.append(kwargs)

        async def stream() -> AsyncIterator[Any]:
            for i, c in enumerate(self.chunks):
                if i == self.fail_after:
                    raise openai.APIConnectionError(request=REQUEST)
                yield c

        return stream()

    async def parse(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        return self.parsed


def make_llm() -> tuple[OpenAILLM, FakeCompletions]:
    completions = FakeCompletions()
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    return OpenAILLM(client), completions  # type: ignore[arg-type]


async def collect(llm: OpenAILLM) -> list[str]:
    stream = llm.stream_text(
        model='gpt-test-mini',
        system='Be kind.',
        messages=[{'role': 'user', 'content': 'Hola'}],
        max_tokens=100,
        effort='low',
    )
    return [piece async for piece in stream]


class Answer(BaseModel):
    text: str


def completion(parsed: Any = None, refusal: str | None = None, finish_reason: str = 'stop') -> Any:
    message = SimpleNamespace(parsed=parsed, refusal=refusal)
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish_reason)])


async def parse(llm: OpenAILLM) -> Answer:
    return await llm.parse(
        model='gpt-test-mini',
        system='Be kind.',
        messages=[{'role': 'user', 'content': 'Hola'}],
        output_format=Answer,
        max_tokens=100,
        effort='low',
    )


async def test_stream_yields_the_pieces_in_order_with_the_system_message_first() -> None:
    llm, completions = make_llm()
    completions.chunks = [chunk('¡Ho'), SimpleNamespace(choices=[]), chunk(None), chunk('la!')]

    assert await collect(llm) == ['¡Ho', 'la!']
    call = completions.calls[0]
    assert call['messages'] == [
        {'role': 'system', 'content': 'Be kind.'},
        {'role': 'user', 'content': 'Hola'},
    ]
    assert call['model'] == 'gpt-test-mini'
    assert call['max_completion_tokens'] == 100
    assert call['stream'] is True
    assert 'reasoning_effort' not in call


async def test_an_api_error_mid_stream_raises_after_the_pieces_so_far() -> None:
    llm, completions = make_llm()
    completions.chunks = [chunk('uno'), chunk('dos'), chunk('tres')]
    completions.fail_after = 2
    pieces: list[str] = []

    with pytest.raises(LLMError, match='OpenAI API error'):
        async for piece in llm.stream_text(
            model='m', system='s', messages=[], max_tokens=10, effort='low'
        ):
            pieces.append(piece)
    assert pieces == ['uno', 'dos']


async def test_a_refusal_in_the_stream_raises() -> None:
    llm, completions = make_llm()
    completions.chunks = [chunk(refusal='No.')]

    with pytest.raises(LLMError, match='declined'):
        await collect(llm)


async def test_parse_returns_the_model() -> None:
    llm, completions = make_llm()
    completions.parsed = completion(Answer(text='hola'))

    assert await parse(llm) == Answer(text='hola')
    assert completions.calls[0]['response_format'] is Answer


@pytest.mark.parametrize(
    ('answer', 'message'),
    [
        (completion(None, refusal='No.'), 'declined'),
        (completion(Answer(text='ho'), finish_reason='length'), 'stopped early'),
        (completion(None), 'no parsable answer'),
        (SimpleNamespace(choices=[]), 'no answer'),
    ],
)
async def test_parse_raises_when_there_is_no_usable_answer(answer: Any, message: str) -> None:
    llm, completions = make_llm()
    completions.parsed = answer

    with pytest.raises(LLMError, match=message):
        await parse(llm)
