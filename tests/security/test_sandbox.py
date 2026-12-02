"""Sandbox security tests: profile allowlist + target validation."""

from __future__ import annotations

import uuid

import pytest

from patchpilot.application.sandbox import Grant, SandboxService
from patchpilot.domain.command_profile import validate_profiles, validate_target


class FakeWorker:
    async def create(self, **k):
        return "ws"

    async def exec(self, *a, **k):
        return {"exit_code": 0}


def test_out_of_profile_rejected():
    with pytest.raises(ValueError):
        validate_profiles(["bash"])
    with pytest.raises(ValueError):
        validate_profiles(["python_pytest", "rm -rf"])


def test_bad_target_rejected():
    for bad in ["-x", "/etc/passwd", "../x", "a/../../b"]:
        with pytest.raises(ValueError):
            validate_target(bad)


async def test_provision_requires_deny_all():
    grant = Grant(
        run_id=uuid.uuid4(),
        repository_id=uuid.uuid4(),
        base_commit_sha="sha",
        allowed_paths=("src/",),
        command_profile_ids=("python_pytest",),
        max_runtime_seconds=300,
        max_memory_mib=2048,
        max_cpu_cores=2,
        network="allow_all",
    )
    with pytest.raises(ValueError):
        await SandboxService(FakeWorker()).provision(grant)
