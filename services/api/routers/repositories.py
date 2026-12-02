"""/v1/repositories routes.

Persistence is wired in the composition root (Phase 2 repositories); this MVP
skeleton validates role + tenant and returns a structured envelope otherwise.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from patchpilot.application import policy
from patchpilot.infrastructure.errors import FORBIDDEN, envelope
from services.api.deps import get_context

router = APIRouter(prefix="/v1", tags=["repositories"])


class ConnectRepoBody(BaseModel):
    provider: str
    external_account_id: str
    provider_repo_id: int
    full_name: str
    default_branch: str
    installation_id: str


@router.get("/repositories")
async def list_repositories(ctx=Depends(get_context)):
    return {"items": [], "tenant_id": str(ctx.tenant_id)}


@router.post("/repositories", status_code=201)
async def connect_repository(body: ConnectRepoBody, ctx=Depends(get_context)):
    if not policy.allowed(policy.Role(ctx.role), "repo:connect"):
        return envelope(FORBIDDEN, "maintainer role required", ctx.trace_id)
    # Persistence + installation verification run in the composition root.
    return {"status": "pending", "tenant_id": str(ctx.tenant_id)}