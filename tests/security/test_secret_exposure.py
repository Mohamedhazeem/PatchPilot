"""Secret non-exposure: model/sandbox inputs never carry credentials."""

from __future__ import annotations

from patchpilot.infrastructure.logging import _redact


def test_redaction_covers_common_secret_keys():
    payload = {
        "password": "p",
        "token": "t",
        "client_secret": "cs",
        "encrypted_credentials": "ec",
        "api_key": "k",
        "safe": "ok",
    }
    out = _redact(payload)
    for k in ("password", "token", "client_secret", "encrypted_credentials", "api_key"):
        assert out[k] == "***"
    assert out["safe"] == "ok"


def test_nested_redaction():
    out = _redact({"outer": {"secret": "x", "keep": 1}})
    assert out["outer"]["secret"] == "***"
    assert out["outer"]["keep"] == 1
