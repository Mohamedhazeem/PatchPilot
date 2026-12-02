"""Retry/backoff tests (FR-013)."""

from __future__ import annotations

import asyncio

import pytest

from patchpilot.infrastructure.retry import is_retryable, with_retry


def test_retryable_and_not():
    assert is_retryable(TimeoutError("timeout"))
    assert not is_retryable(PermissionError("forbidden"))


async def test_retries_then_succeeds():
    calls = {"n": 0}

    async def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise TimeoutError("timeout")
        return "ok"

    assert await with_retry(flaky, base=0.0) == "ok"
    assert calls["n"] == 3


async def test_non_retryable_raises_immediately():
    calls = {"n": 0}

    async def bad():
        calls["n"] += 1
        raise PermissionError("forbidden")

    with pytest.raises(PermissionError):
        await with_retry(bad)
    assert calls["n"] == 1