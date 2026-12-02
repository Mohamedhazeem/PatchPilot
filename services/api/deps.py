"""Request dependencies. Real deployments resolve identity via OIDC (auth.py)."""

from __future__ import annotations

from uuid import UUID

from fastapi import Header

from patchpilot.domain.context import RequestContext
from patchpilot.infrastructure.errors import TENANT_CONTEXT_REQUIRED, envelope


async def get_context(
    x_tenant_id: str = Header(default=""),
    x_user_id: str = Header(default=""),
    x_role: str = Header(default="viewer"),
    x_trace_id: str = Header(default="unknown"),
) -> RequestContext:
    if not x_tenant_id or not x_user_id:
        # In production this is replaced by verify_oidc + resolve_context.
        raise PermissionError(TENANT_CONTEXT_REQUIRED.code)
    return RequestContext(
        user_id=UUID(x_user_id),
        tenant_id=UUID(x_tenant_id),
        role=x_role,
        trace_id=x_trace_id,
    )