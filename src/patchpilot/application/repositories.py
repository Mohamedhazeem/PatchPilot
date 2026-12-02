"""Repository connection use cases (tenant-scoped)."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from patchpilot.application import policy
from patchpilot.domain.context import RequestContext
from patchpilot.infrastructure.errors import FORBIDDEN, REPOSITORY_NOT_AUTHORIZED, ErrorCode


@dataclass(frozen=True)
class ConnectRepoInput:
    provider: str
    external_account_id: str
    provider_repo_id: int
    full_name: str
    default_branch: str
    installation_id: str


class RepositoryService:
    def __init__(self, repo, connection_repo, cipher, audit, github=None):
        self._repo = repo
        self._connections = connection_repo
        self._cipher = cipher
        self._audit = audit
        self._github = github

    async def connect(self, ctx: RequestContext, data: ConnectRepoInput) -> UUID:
        if not policy.allowed(policy.Role(ctx.role), "repo:connect"):
            raise Forbidden()
        # Verify the installation is authorized for this tenant (T124).
        if self._github is not None:
            inst = await self._github.get_installation(data.installation_id)
            if inst is None or inst.get("status") != "active":
                self._audit.next(action="repo.connect.denied", entity_type="repository")
                raise RepositoryNotAuthorized()
        conn = await self._connections.find_active(ctx, data.provider, data.installation_id)
        if conn is None:
            self._audit.next(action="repo.connect.denied", entity_type="repository")
            raise RepositoryNotAuthorized()
        repo_id = await self._repo.insert(ctx, conn.id, data)
        self._audit.next(action="repo.connect", entity_type="repository", entity_id=repo_id)
        return repo_id


class RepositoryNotAuthorized(Exception):
    code: ErrorCode = REPOSITORY_NOT_AUTHORIZED


class Forbidden(Exception):
    code: ErrorCode = FORBIDDEN
