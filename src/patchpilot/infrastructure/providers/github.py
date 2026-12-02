"""GitHub App client: installation + contents (tenant-scoped credentials)."""

from __future__ import annotations

import httpx
import jwt


class GitHubAppClient:
    def __init__(self, app_id: str, private_key: str):
        self._app_id = app_id
        self._private_key = private_key  # never logged

    def _jwt(self) -> str:
        return jwt.encode(
            {"iss": self._app_id, "iat": 0, "exp": 600}, self._private_key, algorithm="RS256"
        )

    async def get_installation(self, installation_id: str) -> dict | None:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(
                f"https://api.github.com/app/installations/{installation_id}",
                headers={
                    "Authorization": f"Bearer {self._jwt()}",
                    "Accept": "application/vnd.github+json",
                },
            )
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.json()
