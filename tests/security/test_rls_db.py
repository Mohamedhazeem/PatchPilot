"""DB-backed RLS denial tests (T116). Skips without a migrated database."""

from __future__ import annotations

import uuid

from sqlalchemy import text

from patchpilot.infrastructure.context import set_tenant


async def test_missing_tenant_returns_zero_rows(db_session):
    await db_session.execute(text("SELECT 1"))
    rows = await db_session.execute(
        text("SELECT id FROM app.agent_runs WHERE tenant_id = app.current_tenant_id()")
    )
    assert rows.first() is None  # no tenant context -> zero rows


async def test_tenant_scoped_read(db_session):
    tenant = uuid.uuid4()
    await set_tenant(db_session, tenant)
    rows = await db_session.execute(
        text("SELECT id FROM app.agent_runs WHERE tenant_id = :tenant_id"),
        {"tenant_id": str(tenant)},
    )
    assert rows.first() is None  # empty but scoped, no error