"""Email + signed webhook notification adapters with a replay window."""

from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass

import httpx

REPLAY_WINDOW_SECONDS = 300


@dataclass
class Notice:
    approval_id: str
    run_id: str
    summary: str


class Emailer:
    def __init__(self, transport):
        self._transport = transport

    async def send(self, notice: Notice, key: str) -> str:
        await self._transport(notice, key)
        return "sent"


class SignedWebhook:
    def __init__(self, url: str, secret: str):
        self._url = url
        self._secret = secret.encode()

    async def post(self, notice: Notice, key: str) -> str:
        body = f"{notice.approval_id}:{notice.run_id}:{key}".encode()
        ts = str(int(time.time()))
        sig = hmac.new(self._secret, body, hashlib.sha256).hexdigest()
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(
                self._url,
                content=body,
                headers={
                    "X-Timestamp": ts,
                    "X-Idempotency-Key": key,
                    "X-Signature": f"sha256={sig}",
                },
            )
        return "posted"

    def within_replay_window(self, ts: str) -> bool:
        return abs(time.time() - int(ts)) <= REPLAY_WINDOW_SECONDS
