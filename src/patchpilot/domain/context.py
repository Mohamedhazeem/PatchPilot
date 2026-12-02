"""Domain request context. Pure domain, no framework/SDK imports."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class RequestContext:
    user_id: UUID
    tenant_id: UUID
    role: str
    trace_id: str
    permitted_repositories: tuple[UUID, ...] = ()

    def can_access(self, repository_id: UUID) -> bool:
        return repository_id in self.permitted_repositories


def require_tenant(ctx: RequestContext | None) -> RequestContext:
    if ctx is None or ctx.tenant_id is None:
        raise PermissionError("tenant context required")
    return ctx
