"""Structured JSON logging. Secrets are never logged."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

_SECRET_KEYS = {
    "password",
    "token",
    "secret",
    "authorization",
    "api_key",
    "credential",
    "client_secret",
    "encrypted_credentials",
    "credentials",
    "private_key",
    "access_token",
    "refresh_token",
    "sentry_auth_token",
}


def _redact(value):
    if isinstance(value, dict):
        return {
            k: ("***" if k.lower() in _SECRET_KEYS else _redact(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_redact(v) for v in value]
    return value


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "msg": record.getMessage(),
            "logger": record.name,
        }
        if hasattr(record, "context"):
            payload["context"] = _redact(record.context)
        return json.dumps(payload, default=str)


def configure(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)