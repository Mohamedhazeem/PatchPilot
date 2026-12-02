"""PR publication gate: requires passing scope inspection + required test evidence."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GateInput:
    within_scope: bool
    secrets_detected: bool
    protected_paths_changed: bool
    baseline_failed: bool
    patched_passed: bool
    required_tests_passed: bool


class PublishGateClosed(Exception):
    pass


def assert_publishable(g: GateInput) -> None:
    if not g.within_scope:
        raise PublishGateClosed("out of scope")
    if g.secrets_detected or g.protected_paths_changed:
        raise PublishGateClosed("security violation")
    if not g.baseline_failed or not g.patched_passed:
        raise PublishGateClosed("reproduction evidence missing")
    if not g.required_tests_passed:
        raise PublishGateClosed("required tests failed")
