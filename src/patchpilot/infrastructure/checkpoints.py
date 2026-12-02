"""Durable checkpoints + thread binding. Public clients use run IDs only."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class ThreadBinding:
    tenant_id: UUID
    run_id: UUID
    graph_thread_id: str
    checkpoint_namespace: str
    status: str = "active"


class CheckpointStore:
    """Wraps AsyncPostgresSaver; checkpoints are encrypted at rest (KMS)."""

    def __init__(self, saver):
        self._saver = saver

    async def bind(self, binding: ThreadBinding) -> None:
        await self._saver.bind(binding)

    async def get_by_run(self, tenant_id: UUID, run_id: UUID) -> ThreadBinding | None:
        return await self._saver.get_by_run(tenant_id, run_id)
