"""Run creation idempotency (pure, no DB)."""

from __future__ import annotations

import uuid

from patchpilot.application.runs import CreateRunInput, RunService, request_hash


class FakeRunRepo:
    def __init__(self):
        self.store = {}

    async def find_by_idempotency(self, ctx, key):
        return self.store.get(key)

    async def insert(self, ctx, data, *, request_hash, status):
        run_id = uuid.uuid4()
        self.store[data.idempotency_key] = {"id": run_id, "hash": request_hash}
        return run_id


class Audit:
    def next(self, **kw):
        pass


def _ctx(role="developer"):
    from patchpilot.domain.context import RequestContext

    return RequestContext(
        user_id=uuid.uuid4(), tenant_id=uuid.uuid4(), role=role, trace_id="t"
    )


def _input(key="k-1"):
    return CreateRunInput(
        issue_id=uuid.uuid4(),
        repository_id=uuid.uuid4(),
        base_commit_sha="abc",
        target_branch="main",
        idempotency_key=key,
    )


async def test_create_is_idempotent():
    svc = RunService(FakeRunRepo(), Audit())
    ctx = _ctx()
    run_id, created = await svc.create(ctx, _input())
    assert created is True
    same_id, created2 = await svc.create(ctx, _input())
    assert created2 is False
    assert same_id == run_id


def test_request_hash_stable():
    assert request_hash(_input()) == request_hash(_input())