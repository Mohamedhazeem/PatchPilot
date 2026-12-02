"""Append-only, hash-chained audit writer."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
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
            "occurred_at": datetime.now(UTC).isoformat(),
            "previous_event_hash": self._prev,
        }
        row["event_hash"] = event_hash(self._prev, row)
        self._prev = str(row["event_hash"])
        return row

    async def persist(self, row: dict) -> None:
        """Append-only INSERT. The DB trigger blocks any UPDATE/DELETE."""
        from sqlalchemy import text

        await self._session.execute(
            text(
                "INSERT INTO app.audit_events "
                "(tenant_id, actor_user_id, run_id, action, entity_type, "
                " entity_id, tool_name, tier, input_hash, output_hash, "
                " approval_status, previous_event_hash, event_hash, metadata_redacted) "
                "VALUES (:tenant_id, :actor_user_id, :run_id, :action, :entity_type, "
                " :entity_id, :tool_name, :tier, :input_hash, :output_hash, "
                " :approval_status, :previous_event_hash, :event_hash, "
                " CAST(:metadata_redacted AS jsonb))"
            ),
            {
                "tenant_id": row["tenant_id"],
                "actor_user_id": row.get("actor_user_id"),
                "run_id": row.get("run_id"),
                "action": row["action"],
                "entity_type": row["entity_type"],
                "entity_id": row.get("entity_id"),
                "tool_name": row.get("tool_name"),
                "tier": row.get("tier"),
                "input_hash": row.get("input_hash"),
                "output_hash": row.get("output_hash"),
                "approval_status": row.get("approval_status"),
                "previous_event_hash": row.get("previous_event_hash"),
                "event_hash": row["event_hash"],
                "metadata_redacted": json.dumps(row["metadata_redacted"]),
            },
        )
