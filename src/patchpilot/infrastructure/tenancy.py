"""Tenant-aware repository base (infrastructure adapter).

Every query MUST go through `scope()` which requires a `tenant_id = :tenant_id`
predicate and binds it. RLS is defense in depth, not the only filter.
"""

from __future__ import annotations

import re
from uuid import UUID

from sqlalchemy import text

_TENANT_PREDICATE = re.compile(r"tenant_id\s*=\s*:tenant_id")


class TenantRepository:
    def __init__(self, session, tenant_id: UUID):
        self._session = session
        self._tenant_id = tenant_id

    def scope(self, sql: str) -> tuple[str, dict]:
        if not _TENANT_PREDICATE.search(sql):
            raise ValueError("query must contain a 'tenant_id = :tenant_id' predicate")
        return sql, {"tenant_id": str(self._tenant_id)}

    async def fetch_one(self, sql: str, params: dict | None = None):
        scoped_sql, scoped_params = self.scope(sql)
        merged = {**(params or {}), **scoped_params}
        return (await self._session.execute(text(scoped_sql), merged)).first()

    async def fetch_all(self, sql: str, params: dict | None = None):
        scoped_sql, scoped_params = self.scope(sql)
        merged = {**(params or {}), **scoped_params}
        return (await self._session.execute(text(scoped_sql), merged)).all()

    async def exec(self, sql: str, params: dict | None = None):
        """Execute a statement that sets tenant_id as a column (INSERT), no predicate."""
        return (await self._session.execute(text(sql), params or {})).first()
