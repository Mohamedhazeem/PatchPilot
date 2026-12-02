"""Request dependencies. Identity is verified server-side via OIDC; never trusted from headers."""

from __future__ import annotations

import jwt
from fastapi import Header

from patchpilot.application.auth import AuthError, resolve_context, verify_oidc
from patchpilot.bootstrap.config import get_settings
from patchpilot.infrastructure.errors import TENANT_CONTEXT_REQUIRED

_jwks = None


def _jwks_client(issuer: str):
    global _jwks
    if _jwks is None:
        _jwks = jwt.PyJWKClient(f"{issuer.rstrip('/')}/.well-known/jwks.json")
    return _jwks


async def get_context(
    authorization: str = Header(default=""),
    x_trace_id: str = Header(default="unknown"),
    membership_lookup=None,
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
    if membership_lookup is None:
        raise AuthError("membership resolver not wired")
    return await resolve_context(identity, membership_lookup=membership_lookup, trace_id=x_trace_id)