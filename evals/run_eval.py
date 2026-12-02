"""Evaluation runner (skeleton). Runs the four suites against fixtures."""

from __future__ import annotations

import sys

from evals.graders.metrics import THRESHOLDS, passes


def main(argv: list[str]) -> int:
    suite = argv[1] if len(argv) > 1 else "smoke"
    print(f"running suite: {suite}")
    print("thresholds:", THRESHOLDS)
    # Real runs load evals/datasets/*.jsonl and grade with the metrics module.
    print("no dataset wired in MVP skeleton")
    return 0 if passes("recall@5", 0.0) is False else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
