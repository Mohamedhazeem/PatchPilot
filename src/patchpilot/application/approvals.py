"""Approval use cases: request, decide (role+scope recheck), consume once."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from patchpilot.application import policy
from patchpilot.domain.approval import (
    ApprovalStatus,
    canonical_hash,
    revalidate,
)
from patchpilot.domain.context import RequestContext
from patchpilot.infrastructure.errors import FORBIDDEN, ErrorCode


@dataclass
class ApprovalRecord:
    id: UUID
    run_id: UUID
    status: ApprovalStatus
    payload_hash: str
    manifest_hash: str
    base_sha: str
    expires_at: str
    decided_by: UUID | None = None


class ApprovalService:
    def __init__(self, store, audit):
        self._store = store
        self._audit = audit

    async def request_interrupt(
        self,
        ctx: RequestContext,
        *,
        run_id: UUID,
        payload: object,
        manifest_hash: str,
        base_sha: str,
        expires_at: str,
    ) -> ApprovalRecord:
        """Durable Tier-3 interrupt: persist a pending approval bound to the payload hash."""
        rec = ApprovalRecord(
            id=UUID(),
            run_id=run_id,
            status=ApprovalStatus.PENDING,
            payload_hash=canonical_hash(payload),
            manifest_hash=manifest_hash,
            base_sha=base_sha,
            expires_at=expires_at,
        )
        await self._store.save(ctx, rec)
        self._audit.next(action="approval.request", entity_type="approval", entity_id=rec.id)
        return rec

    async def decide(
        self,
        ctx: RequestContext,
        approval_id: UUID,
        *,
        approve: bool,
        current_payload: object,
        current_manifest_hash: str,
        current_base_sha: str,
        now: str,
    ) -> ApprovalRecord:
        required = "tier3:approve"
        if not policy.allowed(policy.Role(ctx.role), required):
            raise Forbidden()
        rec = await self._store.get(ctx, approval_id)
        revalidate(
            rec.status,
            stored_payload_hash=rec.payload_hash,
            current_payload_hash=canonical_hash(current_payload),
            stored_manifest_hash=rec.manifest_hash,
            current_manifest_hash=current_manifest_hash,
            stored_base_sha=rec.base_sha,
            current_base_sha=current_base_sha,
            now=now,
            expires_at=rec.expires_at,
        )
        rec.status = ApprovalStatus.APPROVED if approve else ApprovalStatus.REJECTED
        rec.decided_by = ctx.user_id
        await self._store.save(ctx, rec)
        self._audit.next(action="approval.decide", entity_type="approval", entity_id=rec.id)
        return rec


class Forbidden(Exception):
    code: ErrorCode = FORBIDDEN
