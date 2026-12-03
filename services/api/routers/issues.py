"""Issue + run routes (wired to use cases)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel
from services.api.container import container
from services.api.deps import get_context

from patchpilot.application.intake import make_intake
from patchpilot.application.runs import CreateRunInput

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
    repository_id: UUID


@router.get("/issues")
async def list_issues(limit: int = 20, cursor: str | None = None, ctx=Depends(get_context)):
    from services.api import reads

    try:
        return reads.list_issues(str(ctx.tenant_id), limit=min(limit, 100), cursor=cursor)
    except Exception:
        return {"items": [], "next_cursor": None}

@router.post("/issues", status_code=201)
async def create_issue(body: IssueBody, ctx=Depends(get_context)):
    intake = make_intake(
        body.repository_id, body.source_type, body.title, body.description, body.external_ref
    )
    issue_id = await container().repo.insert_issue(ctx, intake)
    return {
        "id": str(issue_id),
        "status": "pending",
        "tenant_id": str(ctx.tenant_id),
        "untrusted": intake.untrusted,
    }


@router.post("/issues/{issue_id}/runs", status_code=202)
async def create_run(
    issue_id: UUID,
    body: RunBody,
    idempotency_key: str = Header(alias="Idempotency-Key"),
    ctx=Depends(get_context),
):
    data = CreateRunInput(
        issue_id, body.repository_id, body.base_commit_sha, body.target_branch, idempotency_key
    )
    run_id, created = await container().run_service.create(ctx, data)
    return {"run_id": str(run_id), "duplicate": not created, "idempotency_key": idempotency_key}
