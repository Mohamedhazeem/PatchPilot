"""Me endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from services.api.deps import get_context

router = APIRouter(prefix="/v1", tags=["me"])


@router.get("/me")
async def me(ctx=Depends(get_context)) -> dict:
    return {
        "user": {"id": str(ctx.user_id)},
        "tenant": {"id": str(ctx.tenant_id)},
        "role": ctx.role,
        "permitted_repositories": [str(r) for r in ctx.permitted_repositories],
    }
