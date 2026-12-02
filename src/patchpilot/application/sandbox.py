"""Sandbox control plane: provision + run with grant-scoped limits."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from patchpilot.domain.command_profile import validate_profiles, validate_target


@dataclass(frozen=True)
class Grant:
    run_id: UUID
    repository_id: UUID
    base_commit_sha: str
    allowed_paths: tuple[str, ...]
    command_profile_ids: tuple[str, ...]
    max_runtime_seconds: int
    max_memory_mib: int
    max_cpu_cores: float
    network: str = "deny_all"


class SandboxService:
    def __init__(self, worker):
        self._worker = worker

    async def provision(self, grant: Grant) -> str:
        if grant.network != "deny_all":
            raise ValueError("network must be deny_all")
        validate_profiles(list(grant.command_profile_ids))
        return await self._worker.create(
            base_commit_sha=grant.base_commit_sha,
            allowed_paths=grant.allowed_paths,
            max_runtime_seconds=grant.max_runtime_seconds,
            max_memory_mib=grant.max_memory_mib,
            max_cpu_cores=grant.max_cpu_cores,
        )

    async def run(self, workspace_id: str, profile_id: str, targets: list[str]) -> dict:
        validate_profiles([profile_id])
        for t in targets:
            validate_target(t)
        return await self._worker.exec(workspace_id, profile_id, targets)

    async def apply(self, workspace_id: str, diff: str) -> dict:
        return await self._worker.apply(workspace_id, diff)
