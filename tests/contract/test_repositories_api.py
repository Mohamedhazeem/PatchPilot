"""Contract tests for /v1/repositories (error envelope + authz)."""

from __future__ import annotations

import uuid

import pytest

from patchpilot.application.repositories import Forbidden, RepositoryNotAuthorized
from patchpilot.infrastructure.errors import REPOSITORY_NOT_AUTHORIZED, envelope


def test_repository_not_authorized_envelope():
    env = envelope(REPOSITORY_NOT_AUTHORIZED, "nope", "req-1")
    assert env["error"]["code"] == "repository_not_authorized"
    assert env["error"]["retryable"] is False


def test_forbidden_is_distinct():
    assert Forbidden().code.code == "forbidden"
    assert RepositoryNotAuthorized().code.code == "repository_not_authorized"


@pytest.mark.parametrize("role", ["viewer", "developer"])
def test_connect_requires_maintainer(role):
    from patchpilot.application import policy

    assert not policy.allowed(policy.Role(role), "repo:connect")


def test_maintainer_can_connect():
    from patchpilot.application import policy

    assert policy.allowed(policy.Role("maintainer"), "repo:connect")