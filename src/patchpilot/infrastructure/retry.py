"""Transient retry with exponential backoff + jitter. Non-retryable classes pass through."""

from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable

RETRYABLE = ("timeout", "transient", "format", "rate_limit", "503", "429")
NON_RETRYABLE = ("auth", "policy", "validation", "not_found", "forbidden", "invalid")


def is_retryable(exc: Exception) -> bool:
    name = f"{type(exc).__name__} {exc}".lower()
    if any(k in name for k in NON_RETRYABLE):
        return False
    return any(k in name for k in RETRYABLE)


async def with_retry(
    fn: Callable[[], Awaitable], *, max_retries: int = 3, base: float = 1.0
) -> object:
    last: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return await fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt >= max_retries or not is_retryable(exc):
                raise
            delay = base * (2**attempt)
            await asyncio.sleep(delay + random.uniform(0, 0.2 * delay))
    if last is not None:
        raise last
    raise RuntimeError("unreachable")  # pragma: no cover
