"""GitHub App connection adapter (skeleton). Verifies installation authorization."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Installation:
    installation_id: str
    account_id: str
    status: str  # active | revoked | expired | error


class GitHubAppClient:
    def __init__(self, app_id: str, private_key: str):
        self._app_id = app_id
        self._private_key = private_key  # never logged

    async def get_installation(self, installation_id: str) -> Installation | None:
        # Real impl calls GitHub App API with a signed JWT.
        return None
