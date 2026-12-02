"""DB-backed append-only audit test (T117). Skips without a migrated database."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from patchpilot.infrastructure.audit import AuditWriter
from patchpilot.infrastructure.context import set_tenant


async def test_audit_insert_then_update_blocked(db_session):
    tenant = uuid.uuid4()
    await set_tenant(db_session, tenant)
    # Seed a tenant + user so FKs hold.
    await db_session.execute(text("INSERT INTO app.tenants (id, name) VALUES (:id, 't')"),
                             {"id": str(tenant)})
    writer = AuditWriter(db_session, tenant)
    row = writer.next(action="test", entity_type="run")
    row["actor_user_id"] = None
    row["run_id"] = None
    await writer.persist(row)
    with pytest.raises(DBAPIError):
        await db_session.execute(
            text("UPDATE app.audit_events SET action = 'x' WHERE tenant_id = :t"),
            {"t": str(tenant)},
        )