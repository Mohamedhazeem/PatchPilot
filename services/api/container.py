"""Composition root (dev). Real deployments swap in Postgres-backed repos."""

from __future__ import annotations

from uuid import UUID

from patchpilot.application.repositories import RepositoryService
from patchpilot.application.runs import RunService
from patchpilot.infrastructure.audit import AuditWriter
from patchpilot.infrastructure.encryption import CredentialCipher


class _MemoryRepo:
    def __init__(self):
        self.rows: dict[str, dict] = {}

    async def find_active(self, ctx, provider, installation_id):
        return self.rows.get(installation_id)

    async def insert(self, ctx, conn_id, data):
        rid = UUID()
        self.rows[data.installation_id] = {"id": rid}
        return rid

    async def find_by_idempotency(self, ctx, key):
        return self.rows.get(key)

    async def insert_run(self, ctx, data, *, request_hash, status):
        rid = UUID()
        self.rows[data.idempotency_key] = {"id": rid}
        return rid


class _Audit:
    def next(self, **kw):
        return kw


class Container:
    def __init__(self):
        self.repo = _MemoryRepo()
        self.cipher = CredentialCipher("kms://key")
        self.audit = AuditWriter(None, UUID())
        self.repository_service = RepositoryService(self.repo, self.repo, self.cipher, self.audit)
        self.run_service = RunService(self.repo, self.audit)


_container: Container | None = None


def container() -> Container:
    global _container
    if _container is None:
        _container = Container()
    return _container
