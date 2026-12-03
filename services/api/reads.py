"""Tenant-scoped read queries (parameterized, RLS-aware). Read-only.

Falls back to empty results by the caller when the database is unavailable so
the contract shape is always honored. Every query filters by tenant_id and sets
the `app.tenant_id` GUC inside the transaction for RLS.
"""

from __future__ import annotations

from typing import Any

from services.api.deps import _engine
from sqlalchemy import text


def _rows(tenant_id: str, sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    with _engine().begin() as conn:
        conn.execute(
            text("SELECT set_config('app.tenant_id', :tenant, true)"),
            {"tenant": tenant_id},
        )
        result = conn.execute(text(sql), params)
        return [dict(r) for r in result.mappings()]


def _one(tenant_id: str, sql: str, params: dict[str, Any]) -> dict[str, Any] | None:
    rows = _rows(tenant_id, sql, params)
    return rows[0] if rows else None


_RUN_COLS = (
    "r.id::text AS id, r.status, r.issue_id::text AS issue_id, r.base_commit_sha, "
    "r.target_branch, r.actual_cost_usd AS cost_usd, r.updated_at, r.created_at, "
    "i.title AS issue_title, rep.full_name AS repository_full_name, "
    "r.issue_id::text AS repository_id"
)


def list_runs(
    tenant_id: str, *, status: str | None, limit: int, cursor: str | None
) -> dict[str, Any]:
    where = ["r.tenant_id = :tenant"]
    params: dict[str, Any] = {"tenant": tenant_id, "limit": limit + 1}
    if status and status != "all":
        where.append("r.status = :status")
        params["status"] = status
    if cursor:
        where.append("(r.created_at, r.id) < (:cur_at, :cur_id)")
        cur_at, _, cur_id = cursor.partition("|")
        params["cur_at"] = cur_at
        params["cur_id"] = cur_id
    sql = (
        f"SELECT {_RUN_COLS} FROM app.agent_runs r "
        "JOIN app.issues i ON i.tenant_id = r.tenant_id AND i.id = r.issue_id "
        "JOIN app.repositories rep ON rep.tenant_id = r.tenant_id AND rep.id = i.repository_id "
        f"WHERE {' AND '.join(where)} ORDER BY r.created_at DESC, r.id DESC LIMIT :limit"
    )
    rows = _rows(tenant_id, sql, params)
    next_cursor = None
    if len(rows) > limit:
        rows = rows[:limit]
        last = rows[-1]
        next_cursor = f"{last['created_at']}|{last['id']}"
    return {"items": [_run(r) for r in rows], "next_cursor": next_cursor}


def _run(r: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": r["id"],
        "status": r["status"],
        "issue_id": r.get("issue_id"),
        "issue_title": r.get("issue_title"),
        "repository_id": r.get("repository_id"),
        "repository_full_name": r.get("repository_full_name"),
        "base_commit_sha": r.get("base_commit_sha"),
        "target_branch": r.get("target_branch"),
        "cost_usd": float(r.get("cost_usd") or 0),
        "updated_at": r.get("updated_at"),
        "created_at": r.get("created_at"),
    }


def get_run(tenant_id: str, run_id: str) -> dict[str, Any] | None:
    row = _one(
        tenant_id,
        f"SELECT {_RUN_COLS} FROM app.agent_runs r "
        "JOIN app.issues i ON i.tenant_id = r.tenant_id AND i.id = r.issue_id "
        "JOIN app.repositories rep ON rep.tenant_id = r.tenant_id AND rep.id = i.repository_id "
        "WHERE r.tenant_id = :tenant AND r.id = :id",
        {"tenant": tenant_id, "id": run_id},
    )
    return _run(row) if row else None


def list_issues(tenant_id: str, *, limit: int, cursor: str | None) -> dict[str, Any]:
    where = ["tenant_id = :tenant"]
    params: dict[str, Any] = {"tenant": tenant_id, "limit": limit + 1}
    if cursor:
        where.append("(created_at, id) < (:cur_at, :cur_id)")
        cur_at, _, cur_id = cursor.partition("|")
        params.update(cur_at=cur_at, cur_id=cur_id)
    rows = _rows(
        tenant_id,
        f"SELECT id::text AS id, repository_id::text AS repository_id, source_type, title, "
        f"external_ref, status, created_at FROM app.issues WHERE {' AND '.join(where)} "
        "ORDER BY created_at DESC, id DESC LIMIT :limit",
        params,
    )
    next_cursor = None
    if len(rows) > limit:
        rows = rows[:limit]
        next_cursor = f"{rows[-1]['created_at']}|{rows[-1]['id']}"
    return {"items": rows, "next_cursor": next_cursor}


def _approval(a: dict[str, Any]) -> dict[str, Any]:
    payload = a.get("action_payload") or {}
    return {
        "id": a["id"],
        "run_id": a.get("run_id"),
        "status": a["status"],
        "action_type": a.get("action_type"),
        "diff_hash": a.get("payload_hash"),
        "base_commit_sha": payload.get("base_commit_sha"),
        "repository_full_name": payload.get("repository_full_name"),
        "changed_paths": payload.get("changed_paths") or [],
        "files_count": payload.get("files_count"),
        "path_policy": payload.get("path_policy"),
        "cost_estimate_usd": payload.get("cost_estimate_usd"),
        "cost_cap_usd": payload.get("cost_cap_usd"),
        "expires_at": a.get("expires_at"),
        "created_at": a.get("created_at"),
    }


def list_approvals(tenant_id: str, *, status: str) -> dict[str, Any]:
    rows = _rows(
        tenant_id,
        "SELECT id::text AS id, run_id::text AS run_id, status, action_type, action_payload, "
        "payload_hash, expires_at, created_at FROM app.approvals "
        "WHERE tenant_id = :tenant AND status = :status ORDER BY created_at DESC LIMIT 100",
        {"tenant": tenant_id, "status": status},
    )
    return {"items": [_approval(a) for a in rows]}


def get_approval(tenant_id: str, approval_id: str) -> dict[str, Any] | None:
    row = _one(
        tenant_id,
        "SELECT id::text AS id, run_id::text AS run_id, status, action_type, action_payload, "
        "payload_hash, expires_at, created_at FROM app.approvals "
        "WHERE tenant_id = :tenant AND id = :id",
        {"tenant": tenant_id, "id": approval_id},
    )
    return _approval(row) if row else None


def usage(tenant_id: str) -> dict[str, Any]:
    days = _rows(
        tenant_id,
        "SELECT to_char(date_trunc('day', occurred_at), 'YYYY-MM-DD') AS date, "
        "SUM(amount_usd) AS cost_usd, SUM(input_tokens + output_tokens) AS tokens "
        "FROM app.usage_events WHERE tenant_id = :tenant "
        "GROUP BY 1 ORDER BY 1",
        {"tenant": tenant_id},
    )
    by_model = _rows(
        tenant_id,
        "SELECT model_id AS model, SUM(input_tokens + output_tokens) AS tokens, "
        "SUM(amount_usd) AS cost_usd FROM app.usage_events WHERE tenant_id = :tenant "
        "GROUP BY model_id ORDER BY tokens DESC",
        {"tenant": tenant_id},
    )
    runs = _rows(
        tenant_id,
        "SELECT u.run_id::text AS run_id, rep.full_name AS repository_full_name, "
        "SUM(u.amount_usd) AS cost_usd, MIN(u.occurred_at) AS created_at "
        "FROM app.usage_events u "
        "JOIN app.agent_runs r ON r.tenant_id = u.tenant_id AND r.id = u.run_id "
        "JOIN app.issues i ON i.tenant_id = r.tenant_id AND i.id = r.issue_id "
        "JOIN app.repositories rep ON rep.tenant_id = r.tenant_id AND rep.id = i.repository_id "
        "WHERE u.tenant_id = :tenant "
        "GROUP BY u.run_id, rep.full_name ORDER BY cost_usd DESC LIMIT 100",
        {"tenant": tenant_id},
    )
    total = sum(float(d["cost_usd"] or 0) for d in days)
    cap = 5.0
    row = _one(
        tenant_id,
        "SELECT max(max_cost_usd) AS cap FROM app.agent_runs WHERE tenant_id = :tenant",
        {"tenant": tenant_id},
    )
    if row and row.get("cap"):
        cap = float(row["cap"])

    def norm(rs: list[dict[str, Any]], keys: list[str]) -> list[dict[str, Any]]:
        out = []
        for r in rs:
            out.append(
                {
                    k: (float(r[k]) if k.endswith("_usd") or k == "tokens" else r[k])
                    for k in keys
                }
            )
        return out

    return {
        "days": norm(days, ["date", "cost_usd", "tokens"]),
        "by_model": norm(by_model, ["model", "tokens", "cost_usd"]),
        "runs": norm(runs, ["run_id", "repository_full_name", "cost_usd", "created_at"]),
        "total_cost_usd": total,
        "cap_usd": cap,
    }