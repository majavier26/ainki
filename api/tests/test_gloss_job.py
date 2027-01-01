"""LOCAL-0705: the gloss job end to end, with recorded answers and the real Spanish tagger."""

import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionFactory
from app.gloss import job
from app.gloss.job import gloss_message
from app.llm import LLMError
from app.models import Lexeme, Message, Sentence
from app.models.enums import GlossStatus, MessageRole
from app.prompts.gloss import GlossAnswer
from app.settings import Settings
from tests.factories import make_conversation, make_message, make_user, make_user_language
from tests.fakes import FakeLLM

FIXTURES = Path(__file__).parent / 'fixtures/llm/gloss'
REPLY = 'Eso es muy serio. Por favor ve a urgencias ahora mismo.'


def recorded(name: str) -> GlossAnswer:
    return GlossAnswer.model_validate_json((FIXTURES / f'{name}.json').read_text(encoding='utf-8'))


@pytest.fixture
def session_factory(session: AsyncSession) -> SessionFactory:
    @asynccontextmanager
    async def factory() -> AsyncIterator[AsyncSession]:
        yield session

    return factory


async def partner_message(
    session: AsyncSession, body: str = REPLY, language: str = 'es'
) -> uuid.UUID:
    """The message's id: the job's rollback expires the objects in the session."""
    user = await make_user(session)
    user_language = await make_user_language(session, user, language_code=language)
    conversation = await make_conversation(session, user_language)
    await make_message(session, conversation, body='Me duele mucho la pierna.')
    message = await make_message(session, conversation, role=MessageRole.partner, body=body)
    # Committed (a savepoint in tests), so the job's rollback of a failed attempt keeps it
    await session.commit()
    return message.id


async def run(
    message: uuid.UUID, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    await gloss_message(message, llm=llm, settings=settings, session_factory=session_factory)


async def sentences_of(session: AsyncSession, message: uuid.UUID) -> list[Sentence]:
    return list(
        await session.scalars(
            select(Sentence).where(Sentence.message_id == message).order_by(Sentence.position)
        )
    )


async def status_of(session: AsyncSession, message: uuid.UUID) -> GlossStatus | None:
    return await session.scalar(select(Message.gloss_status).where(Message.id == message))


async def lexeme_count(session: AsyncSession) -> int:
    return await session.scalar(select(func.count()).select_from(Lexeme)) or 0


async def test_the_recorded_happy_path_saves_the_groups(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await partner_message(session)
    llm.answer(recorded('happy_path'))

    await run(message, llm, settings, session_factory)

    first, second = await sentences_of(session, message)
    assert await status_of(session, message) == GlossStatus.done
    assert [s['gloss'] for s in first.segments] == ['that', 'is; be', 'very', 'serious']
    assert [s['gloss'] for s in second.segments] == [
        'please', 'go; go', 'to', 'the emergency room', 'right now',
    ]  # fmt: skip
    assert [len(s['words']) for s in second.segments] == [2, 1, 1, 1, 2]
    assert (first.model, first.prompt_version) == ('claude-haiku-5-5', 'gloss-v1')
    call = llm.calls[0]
    assert call['model'] == 'claude-haiku-5-5'
    assert 'Me duele mucho la pierna.' in call['messages'][0]['content']  # the context
    # The base-form fix: ve is ir, not ver
    ir = await session.scalar(select(Lexeme).where(Lexeme.lemma == 'ir'))
    assert ir is not None and ir.found_by == 'tagger'


async def test_an_answer_without_joins_is_saved_too(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await partner_message(session)
    llm.answer(recorded('no_joins'))

    await run(message, llm, settings, session_factory)

    _, second = await sentences_of(session, message)
    assert len(second.segments) == 7


async def test_a_rejected_answer_is_retried_once_with_the_error(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await partner_message(session)
    llm.answer(recorded('invented_sense'))
    llm.answer(recorded('happy_path'))

    await run(message, llm, settings, session_factory)

    assert len(await sentences_of(session, message)) == 2
    assert len(llm.calls) == 2
    retry = llm.calls[1]['messages'][0]['content']
    assert (
        'Your last answer was rejected: GlossRuleError: Word 4: sense 999 was not offered' in retry
    )
    assert retry.endswith('Answer again, following every rule.')


async def test_two_bad_answers_save_nothing(
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    message = await partner_message(session)
    before = await lexeme_count(session)
    llm.answer(recorded('invented_sense'))
    llm.answer(recorded('invented_sense'))

    with caplog.at_level(logging.WARNING, logger='app.gloss.job'):
        await run(message, llm, settings, session_factory)

    assert await sentences_of(session, message) == []
    assert await lexeme_count(session) == before
    assert await status_of(session, message) == GlossStatus.failed
    (record,) = [r for r in caplog.records if getattr(r, 'event', None) == 'gloss_failed']
    assert len(record.errors) == 2  # type: ignore[attr-defined]
    assert str(message) in record.getMessage()


async def test_two_model_errors_save_nothing(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await partner_message(session)
    llm.answer(LLMError('overloaded'))
    llm.answer(LLMError('overloaded'))

    await run(message, llm, settings, session_factory)

    assert await sentences_of(session, message) == []
    assert len(llm.calls) == 2


async def test_a_failure_after_new_words_were_created_leaves_no_lexemes(
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    message = await partner_message(session)
    before = await lexeme_count(session)
    llm.answer(recorded('happy_path'))
    llm.answer(recorded('happy_path'))
    real = job.save_gloss

    async def save_then_break(*args: object, **kwargs: object) -> bool:
        await real(*args, **kwargs)  # type: ignore[arg-type]
        raise LLMError('broken after saving')

    monkeypatch.setattr(job, 'save_gloss', save_then_break)

    await run(message, llm, settings, session_factory)

    assert await sentences_of(session, message) == []
    assert await lexeme_count(session) == before


async def test_an_unexpected_error_is_logged_and_never_escapes(
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    message = await partner_message(session)

    def explode(*args: object, **kwargs: object) -> None:
        raise RuntimeError('boom')

    monkeypatch.setattr(job, 'tagger_for', explode)

    with caplog.at_level(logging.ERROR, logger='app.gloss.job'):
        await run(message, llm, settings, session_factory)

    (record,) = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert await status_of(session, message) == GlossStatus.failed
    assert record.exc_info is not None
    assert 'failed unexpectedly' in record.getMessage()


async def test_a_reply_without_words_asks_nothing(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await partner_message(session, body='!!!')

    await run(message, llm, settings, session_factory)

    assert llm.calls == []
    assert await sentences_of(session, message) == []
    assert await status_of(session, message) == GlossStatus.done


async def test_running_twice_marks_done_and_adds_nothing(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await partner_message(session)
    llm.answer(recorded('happy_path'))
    llm.answer(recorded('happy_path'))
    await run(message, llm, settings, session_factory)
    before = await lexeme_count(session)

    await run(message, llm, settings, session_factory)

    assert len(await sentences_of(session, message)) == 2
    assert await lexeme_count(session) == before
    assert await status_of(session, message) == GlossStatus.done
