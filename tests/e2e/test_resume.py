"""Resume tests: resumes by run id without rerunning completed steps."""

from __future__ import annotations

import uuid

from patchpilot.application.resume import ResumeService
from patchpilot.infrastructure.checkpoints import ThreadBinding


class FakeCheckpoints:
    def __init__(self, binding):
        self._b = binding

    async def get_by_run(self, tenant_id, run_id):
        return self._b


class FakeApprovals:
    async def pending_for_run(self, tenant_id, run_id):
        return uuid.uuid4()


class FakeStepLog:
    async def completed(self, tenant_id, run_id):
        return ("plan", "retrieve")


async def test_resume_returns_completed_steps():
    tenant, run = uuid.uuid4(), uuid.uuid4()
    binding = ThreadBinding(tenant, run, "thread-1", "", status="interrupted")
    svc = ResumeService(FakeCheckpoints(binding), FakeApprovals(), FakeStepLog())
    view = await svc.resume(tenant, run, now="2026-12-02T00:00:00Z")
    assert view.run_id == run
    assert view.completed_steps == ("plan", "retrieve")  # not rerun
    assert view.pending_approval_id is not None
