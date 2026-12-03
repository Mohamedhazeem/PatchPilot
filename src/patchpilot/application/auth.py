"""OIDC token validation and tenant membership resolution. Fails closed."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import jwt

from patchpilot.domain.context import RequestContext


class AuthError(Exception):
    """Raised when identity or membership cannot be established."""


@dataclass(frozen=True)
class Identity:
    issuer: str
    subject: str
    email: str | None


async def verify_oidc(token: str, *, issuer: str, audience: str, jwks_client) -> Identity:
    """Verify signature/issuer/audience via JWKS. Raises AuthError on any failure."""
    if not token or not issuer or not audience:
        raise AuthError("missing token or provider config")
    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["EdDSA"],
            audience=audience,
            issuer=issuer,
            leeway=30,
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise AuthError("invalid token") from exc
    return Identity(claims["iss"], claims["sub"], claims.get("email"))


async def resolve_context(
    identity: Identity, *, membership_lookup, trace_id: str
) -> RequestContext:
    """Resolve tenant + role from tenant_memberships; never from email domain."""
    row = await membership_lookup(identity.issuer, identity.subject)
    if row is None or row.get("status") != "active":
        raise AuthError("no active tenant membership")
    return RequestContext(
        user_id=UUID(row["user_id"]),
        tenant_id=UUID(row["tenant_id"]),
        role=row["role"],
        trace_id=trace_id,
        permitted_repositories=tuple(UUID(r) for r in row.get("repositories", [])),
    )
