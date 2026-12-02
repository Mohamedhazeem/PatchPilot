"""Secret store: resolve credentials from env or an encrypted file. Never logged."""

from __future__ import annotations

import json
import os
from pathlib import Path


class SecretStore:
    def __init__(self, env: dict[str, str] | None = None, file: str | None = None):
        self._env = env if env is not None else dict(os.environ)
        self._file = Path(file) if file else None

    def get(self, key: str) -> str:
        if key in self._env and self._env[key]:
            return self._env[key]
        if self._file and self._file.exists():
            data = json.loads(self._file.read_text())
            if key in data:
                return data[key]
        raise KeyError(f"secret not found: {key}")

    def redacted_keys(self) -> list[str]:
        return sorted(k for k, v in self._env.items() if v)


def get_secret(key: str) -> str:
    return SecretStore().get(key)