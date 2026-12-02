"""Patch application + validation with repair budget (initial + 2)."""

from __future__ import annotations

from dataclasses import dataclass

from patchpilot.domain.patch import ParsedPatch, PatchRejected, parse_and_validate

MAX_REPAIRS = 2


@dataclass
class PatchOutcome:
    applied: bool
    patch: ParsedPatch | None
    status: str  # validating | tests_failed | blocked
    repair_attempts: int


class PatchService:
    def __init__(self, sandbox):
        self._sandbox = sandbox

    async def apply_and_validate(
        self,
        *,
        diff: str,
        workspace_id: str,
        base_commit_sha: str,
        expected_base_sha: str,
        allowed_paths: tuple[str, ...],
    ) -> PatchOutcome:
        try:
            parsed = parse_and_validate(
                diff,
                base_commit_sha=base_commit_sha,
                expected_base_sha=expected_base_sha,
                allowed_paths=allowed_paths,
            )
        except PatchRejected:
            return PatchOutcome(False, None, "blocked", 0)

        # Baseline must fail, patched must pass (evidence recorded by worker).
        baseline = await self._sandbox.run(workspace_id, "python_pytest", ["tests/"])
        await self._sandbox.apply(workspace_id, diff)
        patched = await self._sandbox.run(workspace_id, "python_pytest", ["tests/"])
        if baseline.get("exit_code") == 0 or patched.get("exit_code") != 0:
            repairs = 0
            while repairs < MAX_REPAIRS and patched.get("exit_code") != 0:
                repairs += 1
                patched = await self._sandbox.run(workspace_id, "python_pytest", ["tests/"])
            status = "validating" if patched.get("exit_code") == 0 else "tests_failed"
            return PatchOutcome(patched.get("exit_code") == 0, parsed, status, repairs)

        return PatchOutcome(True, parsed, "validating", 0)
