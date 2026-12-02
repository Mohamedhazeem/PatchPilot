"""Tenant-scoped session helper (infrastructure adapter).

Binds the current transaction to a tenant via parameterized set_config.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import text


async def set_tenant(session, tenant_id: UUID) -> None:
    """Bind the current transaction to a tenant. Parameterized, never interpolated."""
    await session.execute(
        text("SELECT set_config('app.tenant_id', :tid, true)"),
        {"tid": str(tenant_id)},
    )
