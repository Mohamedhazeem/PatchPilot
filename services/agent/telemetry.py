"""Agent telemetry: Langfuse + OpenTelemetry (skeleton). No secrets logged."""

from __future__ import annotations

from contextlib import contextmanager


class Telemetry:
    def __init__(self, public_key: str = "", secret_key: str = ""):
        self._pk = public_key
        self._sk = secret_key  # never logged

    @contextmanager
    def span(self, name: str, **attrs):
        # Real impl opens a Langfuse span + OTel span.
        yield {"name": name, **attrs}

    def record_usage(self, *, model: str, input_tokens: int, output_tokens: int, cost_usd: float) -> None:
        pass