"""Patch validation tests: scope, file-count, base SHA, diff hash."""

from __future__ import annotations

import pytest

from patchpilot.domain.patch import MAX_FILES, PatchRejected, parse_and_validate


def _diff(paths: list[str]) -> str:
    out = []
    for p in paths:
        out.append(f"diff --git a/{p} b/{p}")
        out.append("--- a/" + p)
        out.append("+++ b/" + p)
        out.append("@@ -1 +1 @@")
        out.append("-old")
        out.append("+new")
    return "\n".join(out) + "\n"


def test_valid_patch():
    parsed = parse_and_validate(
        _diff(["src/a.py"]),
        base_commit_sha="sha",
        expected_base_sha="sha",
        allowed_paths=("src/",),
    )
    assert parsed.changed_paths == ("src/a.py",)
    assert len(parsed.diff_hash) == 64


def test_out_of_scope_rejected():
    with pytest.raises(PatchRejected):
        parse_and_validate(
            _diff(["other/a.py"]),
            base_commit_sha="sha",
            expected_base_sha="sha",
            allowed_paths=("src/",),
        )


def test_base_sha_mismatch():
    with pytest.raises(PatchRejected):
        parse_and_validate(
            _diff(["src/a.py"]),
            base_commit_sha="sha1",
            expected_base_sha="sha2",
            allowed_paths=("src/",),
        )


def test_protected_path_rejected():
    with pytest.raises(PatchRejected):
        parse_and_validate(
            _diff(["AGENTS.md"]),
            base_commit_sha="sha",
            expected_base_sha="sha",
            allowed_paths=("src/", "AGENTS.md"),
        )


def test_too_many_files():
    paths = [f"src/f{i}.py" for i in range(MAX_FILES + 1)]
    with pytest.raises(PatchRejected):
        parse_and_validate(
            _diff(paths),
            base_commit_sha="sha",
            expected_base_sha="sha",
            allowed_paths=("src/",),
        )
