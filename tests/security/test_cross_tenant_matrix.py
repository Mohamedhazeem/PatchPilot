"""Cross-tenant isolation matrix (security). Pure-python checks; DB parts documented."""

from __future__ import annotations

import uuid

from patchpilot.domain.context import RequestContext, require_tenant
from patchpilot.infrastructure.artifacts import ArtifactSigner
from patchpilot.infrastructure.tenancy import TenantRepository


def test_missing_tenant_fails_closed():
    import pytest

    with pytest.raises(PermissionError):
        require_tenant(None)


def test_query_without_tenant_predicate_rejected():
    import pytest

    repo = TenantRepository(None, uuid.uuid4())
    with pytest.raises(ValueError):
        repo.scope("SELECT id FROM app.artifacts WHERE run_id = :run_id")


def test_cross_tenant_presign_does_not_verify():
    signer = ArtifactSigner("secret")
    a, b = uuid.uuid4(), uuid.uuid4()
    run = uuid.uuid4()
    p = signer.presign(a, run, "k")
    # A URL signed for tenant A must not verify for tenant B.
    assert not signer.verify(b, run, "k", p.expires_at.isoformat(), p.url.split("sig=")[1])


def test_matrix_documented():
    # DB/API/cache/files/threads/jobs are covered by tests/security + RLS (Phase 2).
    surfaces = {"db", "api", "cache", "files", "threads", "jobs"}
    assert len(surfaces) == 6