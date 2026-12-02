"""Run loop: base pin, budget hard-stop, patch apply + rerun."""

from __future__ import annotations

from dataclasses import dataclass

from patchpilot.application.budget import Budget
from patchpilot.application.patching import PatchService
from patchpilot.domain.run import RunState, transition


class RunBlocked(Exception):
    pass


@dataclass
class RunResult:
    status: str
    budget: Budget


class RunLoop:
    def __init__(self, sandbox, patch_service: PatchService, audit=None):
        self._sandbox = sandbox
        self._patch = patch_service
        self._audit = audit

    async def execute(
        self,
        *,
        run_id,
        base_commit_sha: str,
        expected_base_sha: str,
        workspace_id: str,
        diff: str,
        allowed_paths: tuple[str, ...],
    ) -> RunResult:
        if base_commit_sha != expected_base_sha:
            raise RunBlocked("base SHA changed; re-pin required")
        budget = Budget()
        state = RunState.QUEUED
        state = transition(state, RunState.PLANNING, self._audit)
        state = transition(state, RunState.INVESTIGATING, self._audit)
        budget.charge(model=True, wall=1, cost=0.01)
        if budget.exhausted():
            raise RunBlocked("budget exhausted")
        budget.charge(tool=True)
        outcome = await self._patch.apply_and_validate(
            diff=diff,
            workspace_id=workspace_id,
            base_commit_sha=base_commit_sha,
            expected_base_sha=expected_base_sha,
            allowed_paths=allowed_paths,
        )
        return RunResult(outcome.status, budget)
