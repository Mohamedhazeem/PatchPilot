"""/v1/repositories routes (wired to use case)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from services.api.container import container
from services.api.deps import get_context

from patchpilot.application.repositories import ConnectRepoInput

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
    items = await container().repo.list(ctx)
    return {"items": items, "tenant_id": str(ctx.tenant_id)}


@router.post("/repositories", status_code=201)
async def connect_repository(body: ConnectRepoBody, ctx=Depends(get_context)):
    data = ConnectRepoInput(
        body.provider,
        body.external_account_id,
        body.provider_repo_id,
        body.full_name,
        body.default_branch,
        body.installation_id,
    )
    repo_id = await container().repository_service.connect(ctx, data)
    return {"id": str(repo_id), "tenant_id": str(ctx.tenant_id)}
