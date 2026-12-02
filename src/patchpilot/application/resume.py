"""Resume an interrupted run by run ID. Never accepts thread/checkpoint IDs."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from patchpilot.domain.approval import ApprovalStatus


@dataclass(frozen=True)
class ResumeView:
    run_id: UUID
    status: str
    pending_approval_id: UUID | None
    completed_steps: tuple[str, ...]  # idempotent step keys, not rerun


class ResumeService:
    def __init__(self, checkpoints, approvals, step_log):
        self._checkpoints = checkpoints
        self._approvals = approvals
        self._step_log = step_log

    async def resume(self, tenant_id: UUID, run_id: UUID, *, now: str) -> ResumeView:
        binding = await self._checkpoints.get_by_run(tenant_id, run_id)
        if binding is None or binding.status == "expired":
            raise ValueError("run not resumable")
        approval_id = None
        if binding.status == "interrupted":
            approval_id = await self._approvals.pending_for_run(tenant_id, run_id)
        completed = await self._step_log.completed(tenant_id, run_id)
        return ResumeView(run_id, binding.status, approval_id, completed)