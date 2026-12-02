"""Path safety tests (FR-017)."""

from __future__ import annotations

import pytest

from patchpilot.infrastructure.paths import UnsafePath, safe_join


def test_valid():
    assert safe_join("/tmp/root", "src/a.py").endswith("src/a.py")


@pytest.mark.parametrize("bad", ["../x", "/etc/passwd", "a/../../b"])
def test_traversal_rejected(bad):
    with pytest.raises(UnsafePath):
        safe_join("/tmp/root", bad)
