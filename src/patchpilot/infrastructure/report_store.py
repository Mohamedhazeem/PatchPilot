"""Persist versioned investigation reports as artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import text


class ReportStore:
    def __init__(self, session, tenant_id: UUID):
        self._session = session
        self._tenant_id = tenant_id

    async def save(self, report) -> None:
        payload = json.dumps(report.__dict__, sort_keys=True, default=str)
        content_hash = hashlib.sha256(payload.encode()).hexdigest()
        object_key = f"reports/{report.run_id}.json"
        body_path = Path("object-storage") / object_key
        body_path.parent.mkdir(parents=True, exist_ok=True)
        body_path.write_text(payload)
        await self._session.execute(
            text(
                "INSERT INTO app.artifacts "
                "(tenant_id, run_id, artifact_type, object_key, content_hash, "
                " content_type, byte_size, retention_until) "
                "VALUES (:tenant_id, :run_id, 'investigation_report', :object_key, "
                " :content_hash, 'application/json', :byte_size, :retention_until)"
            ),
            {
                "tenant_id": str(self._tenant_id),
                "run_id": str(report.run_id),
                "object_key": object_key,
                "content_hash": content_hash,
                "byte_size": len(payload),
                "retention_until": report.created_at,
            },
        )