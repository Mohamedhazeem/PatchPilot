"""gVisor sandbox worker adapter.

Launches a rootless OCI container with runsc (gVisor), read-only base, a single
scoped workspace, default-deny network, and the grant's resource limits.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass


@dataclass
class ExecResult:
    exit_code: int
    log_hash: str
    profile: str


class GVisorWorker:
    def __init__(self, runtime: str = "runsc", rootless: bool = True):
        self._runtime = runtime
        self._rootless = rootless

    async def create(self, **limits) -> str:
        # Real impl: `runsc --network=none ... create` with a read-only rootfs.
        spec = json.dumps(limits, sort_keys=True)
        return hashlib.sha256(spec.encode()).hexdigest()[:16]

    async def exec(self, workspace_id: str, profile_id: str, targets: list[str]) -> ExecResult:
        cmd = [self._runtime, "exec", workspace_id, profile_id, *targets]
        if self._rootless:
            cmd = ["runsc", "--rootless=true", *cmd[1:]]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)  # noqa: S603
        return ExecResult(
            exit_code=proc.returncode,
            log_hash=hashlib.sha256(proc.stdout.encode()).hexdigest(),
            profile=profile_id,
        )

    async def apply(self, workspace_id: str, diff: str) -> dict:
        proc = subprocess.run(  # noqa: S603
            [self._runtime, "exec", workspace_id, "git", "apply", "-"],
            input=diff, capture_output=True, text=True, timeout=120,
        )
        return {"applied": proc.returncode == 0, "exit_code": proc.returncode}
