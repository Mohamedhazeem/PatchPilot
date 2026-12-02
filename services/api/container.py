"""Composition root. `build(session)` wires Postgres-backed repos; default is dev memory."""

from __future__ import annotations

from uuid import UUID

from patchpilot.application.repositories import RepositoryService
from patchpilot.application.runs import RunService
from patchpilot.infrastructure.approval_store import ApprovalStore
from patchpilot.infrastructure.audit import AuditWriter
from patchpilot.infrastructure.encryption import CredentialCipher
from patchpilot.infrastructure.providers.github import GitHubAppClient
from patchpilot.infrastructure.repositories import RepositoryRepository
from patchpilot.infrastructure.secrets import SecretStore


class _MemoryRepo:
    def __init__(self):
        self.rows: dict[str, dict] = {}
        self.repositories: list[dict] = []

    async def find_active(self, ctx, provider, installation_id):
        return self.rows.get(installation_id)

    async def insert(self, ctx, conn_id, data):
        rid = UUID()
        self.repositories.append({"id": str(rid), "full_name": data.full_name})
        return rid

    async def list(self, ctx):
        return list(self.repositories)

    async def find_by_idempotency(self, ctx, key):
        return self.rows.get(key)

    async def insert_run(self, ctx, data, *, request_hash, status):
        rid = UUID()
        self.rows[data.idempotency_key] = {"id": rid}
        return rid

    async def insert_issue(self, ctx, intake):
        return UUID()


class _Audit:
    def next(self, **kw):
        return kw


class Container:
    def __init__(self, repo, github, audit=None):
        self.repo = repo
        self.github = github
        self.audit = audit or AuditWriter(None, UUID())
        self.cipher = CredentialCipher("kms://key")
        self.repository_service = RepositoryService(repo, repo, self.cipher, self.audit, github)
        self.run_service = RunService(repo, self.audit)
        self.approval_store = None

    @classmethod
    def build(cls, session, tenant_id: UUID) -> Container:
        """Postgres-backed wiring (T109)."""
        secrets = SecretStore()
        github = GitHubAppClient(
            secrets.get("GITHUB_APP_ID"), secrets.get("GITHUB_APP_PRIVATE_KEY")
        )
        audit = AuditWriter(session, tenant_id)
        c = cls(RepositoryRepository(session, tenant_id), github, audit)
        c.approval_store = ApprovalStore(session, tenant_id)
        return c


_container: Container | None = None


def container() -> Container:
    global _container
    if _container is None:
        _container = Container(_MemoryRepo(), GitHubAppClient("", ""))
    return _container