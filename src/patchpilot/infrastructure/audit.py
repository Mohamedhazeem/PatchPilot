"""Append-only, hash-chained audit writer."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID


def _canonical(row: dict) -> str:
    return json.dumps(row, sort_keys=True, separators=(",", ":"), default=str)


def event_hash(previous: str | None, row: dict) -> str:
    payload = (previous or "") + _canonical(row)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class AuditWriter:
    """Computes a tamper-evident chain. Persistence is append-only (no updates)."""

    def __init__(self, session, tenant_id: UUID):
        self._session = session
        self._tenant_id = tenant_id
        self._prev: str | None = None

    def next(
        self,
        *,
        action: str,
        entity_type: str,
        entity_id: UUID | None = None,
        tier: int | None = None,
        metadata_redacted: dict | None = None,
    ) -> dict:
        row = {
            "tenant_id": str(self._tenant_id),
            "action": action,
            "entity_type": entity_type,
            "entity_id": str(entity_id) if entity_id else None,
            "tier": tier,
            "metadata_redacted": metadata_redacted or {},
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "previous_event_hash": self._prev,
        }
        row["event_hash"] = event_hash(self._prev, row)
        self._prev = row["event_hash"]
        return row