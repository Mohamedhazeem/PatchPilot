"""Alembic env: applies the append-only SQL migrations in order.

Raw SQL files in infra/db/migrations are the baseline contract; Alembic runs them
transactionally so `alembic upgrade head` provisions the schema + RLS.
"""

from __future__ import annotations

import asyncio
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

MIGRATIONS = Path("infra/db/migrations")


def _sql_files() -> list[Path]:
    return sorted(MIGRATIONS.glob("*.sql"))


def run_migrations(connection) -> None:
    for path in _sql_files():
        connection.exec_driver_sql(path.read_text())


async def run_async() -> None:
    engine = create_async_engine(config.get_main_option("sqlalchemy.url"))
    async with engine.connect() as conn:
        await conn.run_sync(run_migrations)
        await conn.commit()
    await engine.dispose()


if context.is_offline_mode():
    raise SystemExit("offline mode not supported; run with a database")
else:
    asyncio.run(run_async())
