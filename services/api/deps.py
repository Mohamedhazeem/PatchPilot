"""Request dependencies. Identity is verified server-side via OIDC; never trusted from headers."""

from __future__ import annotations

from typing import Any

import jwt
from fastapi import Header
from sqlalchemy import create_engine, text

from patchpilot.application.auth import AuthError, resolve_context, verify_oidc
from patchpilot.bootstrap.config import get_settings
from patchpilot.infrastructure.errors import TENANT_CONTEXT_REQUIRED

_engine = None


def _engine():
    global _engine
    if _engine is None:
        url = get_settings().database_url
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine


def _jwks_client(issuer: str):
    return jwt.PyJWKClient(f"{issuer.rstrip('/')}/api/auth/jwks")


async def _membership_lookup(issuer: str, subject: str) -> dict[str, Any] | None:
    try:
        with _engine().connect() as conn:
            row = conn.execute(
                text("SELECT tenant_id, user_id, role, email, display_name "
                     "FROM app_private.resolve_membership(:i, :s)"),
                {"i": issuer, "s": subject},
            ).first()
    except Exception:
        return None
    if row is None:
        return None
    return {
        "tenant_id": str(row[0]),
        "user_id": str(row[1]),
        "role": row[2],
        "email": row[3],
        "display_name": row[4],
        "repositories": [],
        "status": "active",
    }


async def get_context(
    authorization: str = Header(default=""),
    x_trace_id: str = Header(default="unknown"),
):
    settings = get_settings()
    if not authorization.lower().startswith("bearer "):
        raise AuthError(TENANT_CONTEXT_REQUIRED.code)
    token = authorization.split(" ", 1)[1]
    identity = await verify_oidc(
        token,
        issuer=settings.oidc_issuer,
        audience=settings.oidc_audience,
        jwks_client=_jwks_client(settings.oidc_issuer),
    )
    ctx = await resolve_context(
        identity,
        membership_lookup=_membership_lookup,
        trace_id=x_trace_id,
    )
    return ctx
