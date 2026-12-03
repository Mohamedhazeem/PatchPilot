"""Alembic env: applies the append-only SQL migrations in order.

Raw SQL files in infra/db/migrations are the baseline contract. Files are
applied in lexical order and recorded in `app_private.schema_migrations`
(name + sha256), so re-running `alembic upgrade head` is safe.

Baseline behaviour for databases migrated before bookkeeping existed:
if the ledger is empty but the schema is already provisioned (sentinel
table `app.tenants` exists), the migrations that predate ledger tracking
(0001-0006) are recorded as applied without re-executing them; newer files
are applied normally.
"""

from __future__ import annotations

import hashlib
import os
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

# Prefer DATABASE_URL from the environment (set by .env / compose) over the ini.
url = os.getenv("DATABASE_URL")
if url:
    config.set_main_option("sqlalchemy.url", url)
sqlalchemy_url = config.get_main_option("sqlalchemy.url")

MIGRATIONS = Path("infra/db/migrations")

_LEDGER = """
CREATE SCHEMA IF NOT EXISTS app_private;
CREATE TABLE IF NOT EXISTS app_private.schema_migrations (
    name text PRIMARY KEY,
    sha256 text NOT NULL,
    applied_at timestamptz NOT NULL DEFAULT now()
)
"""


def _sql_files() -> list[Path]:
    return sorted(MIGRATIONS.glob("*.sql"))


def _sha256(text_: str) -> str:
    return hashlib.sha256(text_.encode()).hexdigest()


def run_migrations(connection) -> None:
    files = _sql_files()
    connection.exec_driver_sql(_LEDGER)
    applied = {
        row[0]
        for row in connection.exec_driver_sql(
            "SELECT name FROM app_private.schema_migrations"
        ).all()
    }
    if not applied:
        sentinel = connection.exec_driver_sql(
            "SELECT to_regclass('app.tenants') IS NOT NULL"
        ).scalar()
        # Only the pre-ledger migrations (lexicographically <= 0006_*) are
        # known to have been applied by the legacy runner. Everything newer
        # must execute normally even on a baselined database.
        legacy = [f for f in files if f.name <= "0006_rls.sql"]
        if sentinel and legacy:
            for f in legacy:
                connection.exec_driver_sql(
                    "INSERT INTO app_private.schema_migrations (name, sha256) "
                    "VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (f.name, _sha256(f.read_text())),
                )
            applied = {f.name for f in legacy}
            print(f"Baseline: recorded {len(applied)} existing migrations as applied")
    for f in files:
        if f.name in applied:
            continue
        connection.exec_driver_sql(f.read_text().replace("%", "%%"))
        connection.exec_driver_sql(
            "INSERT INTO app_private.schema_migrations (name, sha256) VALUES (%s, %s)",
            (f.name, _sha256(f.read_text())),
        )
        print(f"applied {f.name}")


if context.is_offline_mode():
    raise SystemExit("offline mode not supported; run with a database")

engine = create_engine(sqlalchemy_url)
with engine.begin() as connection:
    run_migrations(connection)
engine.dispose()
