"""PR gate tests (FR-019)."""

from __future__ import annotations

import pytest

from patchpilot.application.pr_gate import GateInput, PublishGateClosed, assert_publishable


def _ok():
    return GateInput(True, False, False, True, True, True)


def test_publishable():
    assert_publishable(_ok())


@pytest.mark.parametrize(
    "field",
    [
        "within_scope",
        "secrets_detected",
        "protected_paths_changed",
        "baseline_failed",
        "patched_passed",
        "required_tests_passed",
    ],
)
def test_each_gate_blocks(field):
    g = _ok()
    kwargs = {**g.__dict__}
    if field in ("secrets_detected", "protected_paths_changed"):
        kwargs[field] = True
    elif field == "baseline_failed":
        kwargs[field] = False
    else:
        kwargs[field] = False
    with pytest.raises(PublishGateClosed):
        assert_publishable(GateInput(**kwargs))
