from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import Connection, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.claude import get_claude
from app.db import get_session, get_session_factory
from app.main import create_app
from app.seed import seed
from app.settings import Settings, get_settings
from tests.fakes import FakeClaude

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
            # No real key in tests, even if api/.env has one
            'anthropic_api_key': None,
        }
    )


@pytest.fixture
def claude() -> FakeClaude:
    return FakeClaude()


@pytest.fixture
async def client(
    session: AsyncSession, settings: Settings, claude: FakeClaude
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
    app.dependency_overrides[get_claude] = lambda: claude
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        yield client
