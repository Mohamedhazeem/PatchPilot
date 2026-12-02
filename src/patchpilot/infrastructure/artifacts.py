"""Artifact access: short-lived presigned URLs bound to tenant + run."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

PRESIGN_TTL_SECONDS = 300  # <= 5 minutes


@dataclass(frozen=True)
class Presigned:
    url: str
    expires_at: datetime
    tenant_id: UUID
    run_id: UUID


class ArtifactSigner:
    def __init__(self, secret: str):
        self._secret = secret.encode()

    def presign(self, tenant_id: UUID, run_id: UUID, object_key: str) -> Presigned:
        expires = datetime.now(UTC) + timedelta(seconds=PRESIGN_TTL_SECONDS)
        msg = f"{tenant_id}:{run_id}:{object_key}:{expires.isoformat()}".encode()
        sig = hmac.new(self._secret, msg, hashlib.sha256).hexdigest()
        return Presigned(f"/artifacts/{object_key}?sig={sig}", expires, tenant_id, run_id)

    def verify(
        self, tenant_id: UUID, run_id: UUID, object_key: str, expires: str, sig: str
    ) -> bool:
        msg = f"{tenant_id}:{run_id}:{object_key}:{expires}".encode()
        expected = hmac.new(self._secret, msg, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, sig)
