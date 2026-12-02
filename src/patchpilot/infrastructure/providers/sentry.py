"""Sentry client: read a redacted event (PII off)."""

from __future__ import annotations

import httpx


class SentryClient:
    def __init__(self, auth_token: str):
        self._token = auth_token  # never logged

    async def get_event(self, org: str, project: str, event_id: str) -> dict:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(
                f"https://sentry.io/api/0/projects/{org}/{project}/events/{event_id}/",
                headers={"Authorization": f"Bearer {self._token}"},
                params={"include_pii": "false"},
            )
            r.raise_for_status()
            return r.json()
