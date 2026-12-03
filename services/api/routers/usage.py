"""Usage route (DB-backed aggregation with safe fallback)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from services.api import reads
from services.api.deps import get_context

router = APIRouter(prefix="/v1", tags=["usage"])


@router.get("/usage")
async def usage(ctx=Depends(get_context)):
    try:
        return reads.usage(str(ctx.tenant_id))
    except Exception:
        return {"days": [], "by_model": [], "runs": [], "total_cost_usd": 0, "cap_usd": 5.0}