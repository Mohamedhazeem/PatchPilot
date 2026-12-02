"""gVisor sandbox worker adapter (skeleton).

Real impl launches a rootless OCI container with runsc (gVisor), read-only base,
single scoped workspace, default-deny network, and resource limits.
"""

from __future__ import annotations


class GVisorWorker:
    def __init__(self, runtime: str = "runsc"):
        self._runtime = runtime

    async def create(self, **limits) -> str:
        return "workspace-id"

    async def exec(self, workspace_id: str, profile_id: str, targets: list[str]) -> dict:
        return {"exit_code": 0, "log_hash": "0" * 64, "profile": profile_id}