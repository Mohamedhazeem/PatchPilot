"""Agent telemetry: Langfuse + OpenTelemetry. No secrets logged."""

from __future__ import annotations

from contextlib import contextmanager


class Telemetry:
    def __init__(self, public_key: str = "", secret_key: str = ""):
        self._pk = public_key
        self._sk = secret_key  # never logged
        self._tracer = None
        try:
            from opentelemetry import trace

            self._tracer = trace.get_tracer("patchpilot")
        except Exception:
            self._tracer = None

    @contextmanager
    def span(self, name: str, **attrs):
        if self._tracer is None:
            yield {"name": name, **attrs}
            return
        with self._tracer.start_as_current_span(name) as span:
            for k, v in attrs.items():
                span.set_attribute(k, v)
            yield span

    def record_usage(
        self, *, model: str, input_tokens: int, output_tokens: int, cost_usd: float
    ) -> None:
        if self._tracer is None:
            return
        span = self._tracer.start_span("model.usage")
        span.set_attribute("model", model)
        span.set_attribute("input_tokens", input_tokens)
        span.set_attribute("output_tokens", output_tokens)
        span.set_attribute("cost_usd", cost_usd)
        span.end()
