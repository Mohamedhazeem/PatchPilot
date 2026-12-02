"""Postgres-backed tenant repositories (parameterized, tenant-scoped)."""

from __future__ import annotations

from uuid import UUID

from patchpilot.infrastructure.tenancy import TenantRepository


class RepositoryRepository(TenantRepository):
    async def find_active(self, ctx, provider: str, installation_id: str):
        return await self.fetch_one(
            "SELECT id::text AS id, status FROM app.external_connections "
            "WHERE tenant_id = :tenant_id AND provider = :provider "
            "AND external_account_id = :installation_id AND status = 'active'",
            {"provider": provider, "installation_id": installation_id},
        )

    async def insert(self, ctx, conn_id, data) -> UUID:
        row = await self.exec(
            "INSERT INTO app.repositories "
            "(tenant_id, connection_id, provider_repo_id, owner_name, repo_name, full_name, "
            " default_branch, created_by) "
            "VALUES (:tenant_id, :connection_id, :provider_repo_id, :owner_name, :repo_name, "
            " :full_name, :default_branch, :created_by) RETURNING id::text AS id",
            {
                "tenant_id": str(ctx.tenant_id),
                "connection_id": str(conn_id),
                "provider_repo_id": data.provider_repo_id,
                "owner_name": data.full_name.split("/")[0],
                "repo_name": data.full_name.split("/")[-1],
                "full_name": data.full_name,
                "default_branch": data.default_branch,
                "created_by": str(ctx.user_id),
            },
        )
        return UUID(row[0])


class RunRepository(TenantRepository):
    async def find_by_idempotency(self, ctx, key: str):
        return await self.fetch_one(
            "SELECT id::text AS id FROM app.agent_runs "
            "WHERE tenant_id = :tenant_id AND idempotency_key = :key",
            {"key": key},
        )

    async def insert(self, ctx, data, *, request_hash, status) -> UUID:
        row = await self.exec(
            "INSERT INTO app.agent_runs "
            "(tenant_id, issue_id, requested_by, base_commit_sha, target_branch, status, "
            " idempotency_key, request_hash) "
            "VALUES (:tenant_id, :issue_id, :requested_by, :base_commit_sha, :target_branch, "
            " :status, :key, :hash) RETURNING id::text AS id",
            {
                "tenant_id": str(ctx.tenant_id),
                "issue_id": str(data.issue_id),
                "requested_by": str(ctx.user_id),
                "base_commit_sha": data.base_commit_sha,
                "target_branch": data.target_branch,
                "status": status,
                "key": data.idempotency_key,
                "hash": request_hash,
            },
        )
        return UUID(row[0])