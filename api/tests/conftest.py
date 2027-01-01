import os
from collections.abc import AsyncIterator, Coroutine, Iterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

# Tests always run as the anthropic provider, whatever AI_PROVIDER api/.env picks. This runs
# before app.main is imported, because importing it builds the app from the settings.
os.environ['AI_PROVIDER'] = 'anthropic'

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import Connection, text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app import corrections  # noqa: E402
from app.clock import get_now  # noqa: E402
from app.db import SessionFactory, get_session, get_session_factory  # noqa: E402
from app.gloss import job as gloss_job  # noqa: E402
from app.llm import get_llm, get_optional_llm  # noqa: E402
from app.main import create_app  # noqa: E402
from app.seed import seed  # noqa: E402
from app.settings import Settings, get_settings  # noqa: E402
from tests.fakes import FakeLLM  # noqa: E402

API_DIR = Path(__file__).resolve().parent.parent

ALLOWED_EMAIL = 'ian@example.com'
OTHER_ALLOWED_EMAIL = 'friend@example.com'


def _upgrade(connection: Connection) -> None:
    cfg = Config(API_DIR / 'alembic.ini')
    cfg.set_main_option('script_location', str(API_DIR / 'alembic'))
    cfg.attributes['connection'] = connection
    command.upgrade(cfg, 'head')


@pytest.fixture(scope='session')
async def engine() -> AsyncIterator[AsyncEngine]:
    url = get_settings().test_database_url
    if not url:
        raise RuntimeError('TEST_DATABASE_URL is not set: copy api/.env.example to api/.env')
    engine = create_async_engine(url, poolclass=NullPool)

    # A throwaway database: start from an empty schema, migrate once, seed the reference data
    async with engine.begin() as conn:
        await conn.execute(text('drop schema public cascade'))
        await conn.execute(text('create schema public'))
        await conn.run_sync(_upgrade)
    async with AsyncSession(engine) as session, session.begin():
        await seed(session)

    yield engine
    await engine.dispose()


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    # One outer transaction per test, rolled back at the end. Commits inside the test become
    # savepoints, so nothing a test writes outlives it.
    async with engine.connect() as conn:
        trans = await conn.begin()
        session = AsyncSession(
            bind=conn, join_transaction_mode='create_savepoint', expire_on_commit=False
        )
        try:
            yield session
        finally:
            await session.close()
            await trans.rollback()


@pytest.fixture
def settings() -> Settings:
    return get_settings().model_copy(
        update={
            'session_secret': 'test-secret-that-is-at-least-32-characters',
            'allowed_emails': f'{ALLOWED_EMAIL}, {OTHER_ALLOWED_EMAIL.upper()}',
            'cookie_secure': False,
            # Pinned, so a CHAT_MODEL in api/.env can't change what tests expect
            'chat_model': 'claude-haiku-5-5',
            'gloss_model': 'claude-haiku-5-5',
            'correction_model': 'claude-haiku-5-5',
            # No real key in tests, even if api/.env has one
            'anthropic_api_key': None,
            'openai_api_key': None,
        }
    )


@pytest.fixture
def llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def session_factory(session: AsyncSession) -> SessionFactory:
    """For a job run straight from a test: it saves through the test's session."""

    @asynccontextmanager
    async def factory() -> AsyncIterator[AsyncSession]:
        yield session

    return factory


class Clock:
    """What the API takes as now (S2-01). Tests move it; by default it's the real time."""

    def __init__(self) -> None:
        self.now: datetime | None = None

    def __call__(self) -> datetime:
        return self.now or datetime.now(UTC)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
async def client(
    session: AsyncSession, settings: Settings, llm: FakeLLM, clock: Clock
) -> AsyncIterator[AsyncClient]:
    app = create_app(settings)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        yield session

    # Work that outlives the request saves through the test's session too, so the rollback
    # at the end of the test undoes it
    @asynccontextmanager
    async def test_session() -> AsyncIterator[AsyncSession]:
        yield session

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_session_factory] = lambda: test_session
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[get_optional_llm] = lambda: llm
    app.dependency_overrides[get_now] = clock
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        yield client


@pytest.fixture(autouse=True)
def gloss_jobs(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[Coroutine[Any, Any, None]]]:
    """Gloss jobs a test starts are collected here instead of running, so none runs against
    the test's session by surprise. A test that wants one awaits it."""
    started: list[Coroutine[Any, Any, None]] = []
    monkeypatch.setattr(gloss_job, 'spawn', started.append)
    yield started
    for job in started:
        job.close()
    gloss_job._glossing.clear()


@pytest.fixture(autouse=True)
def correction_jobs(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[list[Coroutine[Any, Any, None]]]:
    """Correction jobs a send starts are collected here instead of running, like gloss jobs.
    A test that wants one awaits it."""
    started: list[Coroutine[Any, Any, None]] = []
    monkeypatch.setattr(corrections, 'spawn', started.append)
    yield started
    for job in started:
        job.close()
