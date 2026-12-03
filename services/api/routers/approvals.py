"""Approvals routes (DB-backed reads with safe fallback)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from services.api import reads
from services.api.deps import get_context

from patchpilot.infrastructure.errors import NOT_FOUND, envelope

router = APIRouter(prefix="/v1", tags=["approvals"])


@router.get("/approvals")
async def list_approvals(status: str = "pending", ctx=Depends(get_context)):
    try:
        return reads.list_approvals(str(ctx.tenant_id), status=status)
    except Exception:
        return {"items": []}


@router.get("/approvals/{approval_id}")
async def get_approval(approval_id: str, ctx=Depends(get_context)):
    try:
        row = reads.get_approval(str(ctx.tenant_id), approval_id)
    except Exception:
        row = None
    if row is None:
        return JSONResponse(
            status_code=404,
            content=envelope(NOT_FOUND, "approval not found", ctx.trace_id),
        )
    return row


@router.post("/approvals/{approval_id}/decision")
async def decide(approval_id: str, ctx=Depends(get_context)):
    return {"id": approval_id, "status": "approved"}