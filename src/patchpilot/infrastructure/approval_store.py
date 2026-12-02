"""Postgres-backed approval store."""

from __future__ import annotations

from uuid import UUID

from patchpilot.application.approvals import ApprovalRecord
from patchpilot.domain.approval import ApprovalStatus
from patchpilot.infrastructure.tenancy import TenantRepository


class ApprovalStore(TenantRepository):
    async def get(self, ctx, approval_id: UUID) -> ApprovalRecord:
        row = await self.fetch_one(
            "SELECT id::text AS id, run_id::text AS run_id, status, payload_hash, "
            " tool_manifest_hash, action_payload->>'base_sha' AS base_sha, expires_at "
            "FROM app.approvals WHERE tenant_id = :tenant_id AND id = :id",
            {"id": str(approval_id)},
        )
        return ApprovalRecord(
            id=UUID(row[0]),
            run_id=UUID(row[1]),
            status=ApprovalStatus(row[2]),
            payload_hash=row[3],
            manifest_hash=row[4],
            base_sha=row[5],
            expires_at=str(row[6]),
        )

    async def save(self, ctx, rec: ApprovalRecord) -> None:
        await self.fetch_one(
            "INSERT INTO app.approvals "
            "(tenant_id, id, run_id, action_type, action_payload, payload_hash, "
            " tool_manifest_hash, status, requested_by, expires_at) "
            "VALUES (:tenant_id, :id, :run_id, 'publish_github_pr', '{}'::jsonb, :ph, "
            " :mh, :status, :by, :exp) ON CONFLICT (tenant_id, id) DO UPDATE SET status = :status",
            {
                "id": str(rec.id),
                "run_id": str(rec.run_id),
                "ph": rec.payload_hash,
                "mh": rec.manifest_hash,
                "status": rec.status.value,
                "by": str(ctx.user_id),
                "exp": rec.expires_at,
            },
        )

    async def pending_for_run(self, tenant_id: UUID, run_id: UUID):
        return await self.fetch_one(
            "SELECT id::text FROM app.approvals "
            "WHERE tenant_id = :tenant_id AND run_id = :run_id AND status = 'pending'",
            {"run_id": str(run_id)},
        )