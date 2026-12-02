"""Tenant-scoped idempotent outbox publisher."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass
class OutboxEvent:
    tenant_id: UUID
    idempotency_key: str
    event_type: str
    payload_redacted: dict


class OutboxPublisher:
    def __init__(self, store, dispatcher):
        self._store = store
        self._dispatcher = dispatcher

    async def enqueue(self, ev: OutboxEvent) -> None:
        await self._store.insert(ev)  # UNIQUE(tenant_id, idempotency_key)

    async def drain(self, limit: int = 100) -> int:
        batch = await self._store.fetch_pending(self._tenant(), limit)
        sent = 0
        for ev in batch:
            await self._dispatcher(ev)
            await self._store.mark_published(ev.tenant_id, ev.idempotency_key)
            sent += 1
        return sent

    def _tenant(self):  # tenant is bound by the store/session in real wiring
        raise NotImplementedError
