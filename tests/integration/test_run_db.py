"""DB-backed run idempotency test (T118). Skips without a migrated database."""

from __future__ import annotations

import uuid

from sqlalchemy import text

from patchpilot.application.runs import CreateRunInput, RunService
from patchpilot.infrastructure.context import set_tenant
from patchpilot.infrastructure.repositories import RunRepository


async def test_run_idempotency_db(db_session):
    tenant = uuid.uuid4()
    await set_tenant(db_session, tenant)
    await db_session.execute(text("INSERT INTO app.tenants (id, name) VALUES (:id, 't')"),
                             {"id": str(tenant)})
    user = uuid.uuid4()
    await db_session.execute(
        text("INSERT INTO app.app_users (id, oidc_issuer, oidc_subject) VALUES (:id, 'i', :s)"),
        {"id": str(user), "s": str(uuid.uuid4())},
    )
    repo_id = uuid.uuid4()
    await db_session.execute(
        text("INSERT INTO app.repositories (tenant_id, id, connection_id, provider_repo_id, "
             "owner_name, repo_name, full_name, default_branch, created_by) "
             "VALUES (:t, :id, :c, 1, 'o', 'r', 'o/r', 'main', :u)"),
        {"t": str(tenant), "id": str(repo_id), "c": str(uuid.uuid4()), "u": str(user)},
    )
    issue = uuid.uuid4()
    await db_session.execute(
        text("INSERT INTO app.issues (tenant_id, id, repository_id, source_type, title, "
             "description_redacted, created_by) "
             "VALUES (:t, :id, :r, 'manual_report', 'x', 'y', :u)"),
        {"t": str(tenant), "id": str(issue), "r": str(repo_id), "u": str(user)},
    )

    class Ctx:
        user_id = user
        tenant_id = tenant
        role = "developer"

    svc = RunService(RunRepository(db_session, tenant), None)
    data = CreateRunInput(issue, repo_id, "sha", "main", "key-1")
    run_id, created = await svc.create(Ctx(), data)
    same, created2 = await svc.create(Ctx(), data)
    assert created and not created2 and run_id == same