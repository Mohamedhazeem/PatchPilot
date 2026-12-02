"""Run creation use case. Idempotent by (tenant, user, key, request hash)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from uuid import UUID

from patchpilot.application import policy
from patchpilot.domain.context import RequestContext
from patchpilot.domain.run import RunState
from patchpilot.infrastructure.errors import FORBIDDEN, ErrorCode


@dataclass(frozen=True)
class CreateRunInput:
    issue_id: UUID
    repository_id: UUID
    base_commit_sha: str
    target_branch: str
    idempotency_key: str


def request_hash(data: CreateRunInput) -> str:
    return hashlib.sha256(
        json.dumps(data.__dict__, sort_keys=True, default=str).encode()
    ).hexdigest()


class RunService:
    def __init__(self, run_repo, audit):
        self._runs = run_repo
        self._audit = audit

    async def create(self, ctx: RequestContext, data: CreateRunInput) -> tuple[UUID, bool]:
        if not policy.allowed(policy.Role(ctx.role), "run:create"):
            raise Forbidden()
        rh = request_hash(data)
        existing = await self._runs.find_by_idempotency(ctx, data.idempotency_key)
        if existing is not None:
            return existing["id"], False  # replay: no duplicate work
        run_id = await self._runs.insert(
            ctx, data, request_hash=rh, status=RunState.QUEUED.value
        )
        self._audit.next(action="run.create", entity_type="run", entity_id=run_id)
        return run_id, True


class Forbidden(Exception):
    code: ErrorCode = FORBIDDEN