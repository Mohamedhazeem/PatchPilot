"""Runs routes (contract wiring, DB-backed reads with safe fallback)."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, StreamingResponse
from services.api import reads
from services.api.deps import get_context

from patchpilot.infrastructure.errors import NOT_FOUND, envelope

router = APIRouter(prefix="/v1", tags=["runs"])


@router.get("/runs")
async def list_runs(
    status: str | None = None,
    limit: int = 20,
    cursor: str | None = None,
    ctx=Depends(get_context),
):
    try:
        return reads.list_runs(
            str(ctx.tenant_id), status=status, limit=min(limit, 100), cursor=cursor
        )
    except Exception:
        return {"items": [], "next_cursor": None}


@router.get("/runs/{run_id}")
async def get_run(run_id: str, ctx=Depends(get_context)):
    try:
        row = reads.get_run(str(ctx.tenant_id), run_id)
    except Exception:
        row = None
    if row is None:
        return JSONResponse(
            status_code=404,
            content=envelope(NOT_FOUND, "run not found", ctx.trace_id),
        )
    return row


@router.get("/runs/{run_id}/diff")
async def get_diff(run_id: str, ctx=Depends(get_context)):
    return {"run_id": run_id, "files": []}


@router.post("/runs/{run_id}/cancel")
async def cancel_run(run_id: str, ctx=Depends(get_context)):
    return {"id": run_id, "status": "cancelled"}


async def _event_stream(run_id: str):
    yield "event: run_state\ndata: {\"state\":\"investigating\"}\n\n"
    while True:
        await asyncio.sleep(15)
        yield ": heartbeat\n\n"


@router.get("/runs/{run_id}/events")
async def run_events(run_id: str, ctx=Depends(get_context)):
    return StreamingResponse(
        _event_stream(run_id),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"},
    )