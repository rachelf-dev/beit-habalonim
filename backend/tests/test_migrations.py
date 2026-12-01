"""Developer Header
HE: בדיקות למיגרציות: הן עולות על מסד נקי, יורדות עד הסוף ועולות שוב, והמודלים תואמים למיגרציות בלי
HE: פערים.
HE: בודקות את alembic/versions מול מסד הבדיקות; אין נקודות קצה.
EN: Migration tests: they apply on a clean database, roll back fully and apply again, and the models
EN: match the migrations with no drift. Run against the test database; no endpoints.
"""

import asyncio

from alembic import command
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.db.base import Base
from tests.conftest import alembic_config

EXPECTED_TABLES = {
    "users",
    "admins",
    "admin_login_attempts",
    "login_codes",
    "categories",
    "products",
    "product_images",
    "product_option_groups",
    "product_options",
    "orders",
    "order_items",
    "order_status_history",
    "order_messages",
    "notification_log",
    "notification_outbox",
    "store_settings",
}


def _table_names(url: str) -> set[str]:
    async def run() -> set[str]:
        engine = create_async_engine(url, poolclass=NullPool)
        async with engine.connect() as connection:
            names = await connection.run_sync(lambda c: set(inspect(c).get_table_names()))
        await engine.dispose()
        return names

    return asyncio.run(run())


def test_upgrade_downgrade_upgrade(migrated_db: str) -> None:
    config = alembic_config(migrated_db)

    command.downgrade(config, "base")
    assert _table_names(migrated_db) <= {"alembic_version"}

    command.upgrade(config, "head")
    assert _table_names(migrated_db) == EXPECTED_TABLES | {"alembic_version"}


def test_models_match_migrations(migrated_db: str) -> None:
    assert set(Base.metadata.tables) == EXPECTED_TABLES
    command.check(alembic_config(migrated_db))  # raises if autogenerate finds a difference
