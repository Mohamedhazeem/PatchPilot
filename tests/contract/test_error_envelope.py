"""Error envelope contract: stable shape, redaction, retryable flag."""

from __future__ import annotations

from patchpilot.infrastructure.errors import (
    INTERNAL,
    RATE_LIMITED,
    REPOSITORY_NOT_AUTHORIZED,
    envelope,
)


def test_envelope_shape():
    env = envelope(REPOSITORY_NOT_AUTHORIZED, "nope", "req-1")
    assert set(env["error"]) == {"code", "message", "request_id", "retryable"}
    assert env["error"]["code"] == "repository_not_authorized"
    assert env["error"]["retryable"] is False
    assert env["error"]["request_id"] == "req-1"


def test_retryable_flag():
    assert envelope(RATE_LIMITED, "slow down", "r")["error"]["retryable"] is True
    assert envelope(INTERNAL, "boom", "r")["error"]["retryable"] is False


def test_no_secret_fields():
    env = envelope(INTERNAL, "boom", "r")
    flat = str(env).lower()
    for banned in ("password", "secret", "token", "stack"):
        assert banned not in flat
