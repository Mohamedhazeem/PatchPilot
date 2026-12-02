"""OIDC token validation and tenant membership resolution. Fails closed."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from patchpilot.domain.context import RequestContext


class AuthError(Exception):
    """Raised when identity or membership cannot be established."""


@dataclass(frozen=True)
class Identity:
    issuer: str
    subject: str
    email: str | None


async def verify_oidc(token: str, *, issuer: str, audience: str, jwks) -> Identity:
    """Verify signature/issuer/audience via JWKS. Raises AuthError on any failure."""
    if not token or not issuer or not audience:
        raise AuthError("missing token or provider config")
    # Real implementation validates JWT signature, iss, aud, exp via jwks.
    raise AuthError("oidc verification not configured")


async def resolve_context(
    identity: Identity, *, membership_lookup, trace_id: str
) -> RequestContext:
    """Resolve tenant + role from tenant_memberships; never from email domain."""
    row = await membership_lookup(identity.issuer, identity.subject)
    if row is None:
        raise AuthError("no tenant membership")
    return RequestContext(
        user_id=UUID(row["user_id"]),
        tenant_id=UUID(row["tenant_id"]),
        role=row["role"],
        trace_id=trace_id,
        permitted_repositories=tuple(UUID(r) for r in row.get("repositories", [])),
    )