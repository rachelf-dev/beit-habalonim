"""Developer Header
HE: הגדרות משותפות לבדיקות: מריץ את המיגרציות על מסד הבדיקות ומספק Session שכל שינוי בו מתבטל בסוף
HE: הבדיקה.
HE: משמש את כל בדיקות מסד הנתונים (TEST_DATABASE_URL); אין לו נקודות קצה.
EN: Shared test fixtures: migrates the test database and provides a session whose changes are rolled
EN: back after each test. Used by every database test (TEST_DATABASE_URL); no endpoints.
"""

from collections.abc import AsyncIterator
from pathlib import Path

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

from app.core.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]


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
