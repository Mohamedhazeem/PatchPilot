"""Installation status transitions. Revoked/expired fail closed."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


class InstallationClosed(Exception):
    pass


@dataclass
class Installation:
    installation_id: str
    status: str  # active | revoked | expired | error
    credential_expires_at: datetime | None = None


def ensure_active(inst: Installation, *, now: datetime | None = None) -> None:
    now = now or datetime.now(timezone.utc)
    if inst.status != "active":
        inst.status = "revoked" if inst.status == "revoked" else inst.status
        raise InstallationClosed(f"installation {inst.status}")
    if inst.credential_expires_at and inst.credential_expires_at <= now:
        raise InstallationClosed("credential expired")