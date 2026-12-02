"""Evaluation runner. Loads datasets and grades the requested suite."""

from __future__ import annotations

import sys

from evals.graders.grade import grade_agent, grade_retrieval, load_jsonl
from evals.graders.metrics import THRESHOLDS


def main(argv: list[str]) -> int:
    suite = argv[1] if len(argv) > 1 else "smoke"
    print(f"running suite: {suite}")
    print("thresholds:", THRESHOLDS)
    if suite in ("smoke", "retrieval"):
        result = grade_retrieval(load_jsonl("retrieval_v1.jsonl"))
        print("retrieval:", result)
    if suite in ("smoke", "agent"):
        result = grade_agent(load_jsonl("agent_tasks_v1.jsonl"))
        print("agent:", result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))