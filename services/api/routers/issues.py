"""Issue + run routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

from services.api.deps import get_context

router = APIRouter(prefix="/v1", tags=["issues"])


class IssueBody(BaseModel):
    repository_id: UUID
    source_type: str
    title: str
    description: str
    external_ref: str | None = None


class RunBody(BaseModel):
    base_commit_sha: str
    target_branch: str


@router.post("/issues", status_code=201)
async def create_issue(body: IssueBody, ctx=Depends(get_context)):
    return {"status": "pending", "tenant_id": str(ctx.tenant_id)}


@router.post("/issues/{issue_id}/runs", status_code=202)
async def create_run(
    issue_id: UUID,
    body: RunBody,
    idempotency_key: str = Header(alias="Idempotency-Key"),
    ctx=Depends(get_context),
):
    # Idempotency + persistence run in the composition root (RunService).
    return {"run_id": None, "duplicate": False, "idempotency_key": idempotency_key}