"""Developer Header
HE: הגדרות משותפות לבדיקות: מריץ את המיגרציות על מסד הבדיקות, מספק Session שכל שינוי בו מתבטל בסוף
HE: הבדיקה, ולקוח HTTP לבדיקות ה-API עם הגדרות בדיקה.
HE: משמש את כל בדיקות מסד הנתונים (TEST_DATABASE_URL) ואת בדיקות /api/auth/* ו-/api/admin/*.
EN: Shared test fixtures: migrates the test database, provides a session whose changes are rolled
EN: back after each test, and an HTTP client with test settings for the API tests. Used by every
EN: database test (TEST_DATABASE_URL) and the /api/auth/* and /api/admin/* tests.
"""

from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.core.config import Settings, get_settings
from app.db.session import get_session
from app.main import create_app

BACKEND_DIR = Path(__file__).resolve().parents[1]
ORIGIN = "http://localhost:5173"

ClientFactory = Callable[..., Any]


def make_settings(**overrides: Any) -> Settings:
    """Settings for the API tests; each test overrides only what it checks."""
    values: dict[str, Any] = {
        "secret_key": "test-secret-key-that-is-long-enough-1234567890",
        "session_cookie_secure": True,
        "cors_origins": ORIGIN,
        "login_code_ttl_minutes": 10,
        "login_code_max_attempts": 3,
        "login_code_resend_cooldown_seconds": 0,
        "login_code_max_per_identifier_per_hour": 5,
        "login_code_max_per_ip_per_hour": 20,
        "admin_email": "",
        "admin_whatsapp_phone": "",
        "admin_password_min_length": 16,
        "admin_login_max_attempts": 5,
        "admin_lockout_minutes": 15,
        "admin_login_max_failures_per_ip_per_hour": 20,
        "admin_session_lifetime_hours": 24,
    }
    values.update(overrides)
    return Settings(**values)


def alembic_config(database_url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.attributes["database_url"] = database_url
    config.attributes["configure_logger"] = False
    return config


@pytest.fixture(scope="session")
def test_database_url() -> str:
    return get_settings().test_database_url


@pytest.fixture(scope="session")
def migrated_db(test_database_url: str) -> str:
    """Rebuild the test database schema from the migrations once per test run."""
    config = alembic_config(test_database_url)
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    return test_database_url


@pytest.fixture
async def connection(migrated_db: str) -> AsyncIterator[AsyncConnection]:
    """One connection inside an outer transaction that is always rolled back."""
    engine = create_async_engine(migrated_db, poolclass=NullPool)
    async with engine.connect() as conn:
        transaction = await conn.begin()
        try:
            yield conn
        finally:
            await transaction.rollback()
    await engine.dispose()


@pytest.fixture
def sessionmaker(connection: AsyncConnection) -> async_sessionmaker[AsyncSession]:
    """Sessions bound to the test connection; their commits become savepoints."""
    return async_sessionmaker(
        bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
    )


@pytest.fixture
async def session(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """A session inside an outer transaction that is always rolled back."""
    db_session = sessionmaker()
    try:
        yield db_session
    finally:
        await db_session.close()


@pytest.fixture
def client_factory(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> Iterator[ClientFactory]:
    """Builds an HTTPS test client whose requests use the test transaction and given settings."""

    @asynccontextmanager
    async def factory(
        ip: str = "203.0.113.10", **overrides: Any
    ) -> AsyncIterator[httpx.AsyncClient]:
        app = create_app()
        settings = make_settings(**overrides)

        async def session_override() -> AsyncIterator[AsyncSession]:
            async with sessionmaker() as db_session:
                yield db_session

        app.dependency_overrides[get_session] = session_override
        app.dependency_overrides[get_settings] = lambda: settings
        transport = httpx.ASGITransport(app=app, client=(ip, 50000))
        async with httpx.AsyncClient(
            transport=transport, base_url="https://testserver", headers={"Origin": ORIGIN}
        ) as client:
            yield client

    yield factory


@pytest.fixture
async def client(client_factory: ClientFactory) -> AsyncIterator[httpx.AsyncClient]:
    async with client_factory() as test_client:
        yield test_client
