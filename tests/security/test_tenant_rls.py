"""Tenant isolation: missing tenant context must fail closed.

These tests document the RLS contract. The DB-backed variants require Postgres
with migrations applied; the pure-Python variants run without a database.
"""

from __future__ import annotations

import uuid

import pytest

from patchpilot.domain.context import RequestContext, require_tenant
from patchpilot.infrastructure.tenancy import TenantRepository


def test_missing_tenant_context_fails_closed():
    with pytest.raises(PermissionError):
        require_tenant(None)


def test_tenant_repository_requires_tenant_predicate():
    repo = TenantRepository(session=None, tenant_id=uuid.uuid4())
    with pytest.raises(ValueError):
        repo.scope("SELECT * FROM app.agent_runs")  # no tenant predicate -> rejected
    with pytest.raises(ValueError):
        repo.scope("SELECT tenant_id FROM app.agent_runs")  # select only -> rejected


def test_tenant_repository_scopes_query():
    repo = TenantRepository(session=None, tenant_id=uuid.uuid4())
    sql, params = repo.scope("SELECT * FROM app.agent_runs WHERE tenant_id = :tenant_id")
    assert "tenant_id" in sql
    assert "tenant_id" in params


def test_request_context_access_control():
    repo_id = uuid.uuid4()
    ctx = RequestContext(
        user_id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        role="developer",
        trace_id="t-1",
        permitted_repositories=(repo_id,),
    )
    assert ctx.can_access(repo_id)
    assert not ctx.can_access(uuid.uuid4())
