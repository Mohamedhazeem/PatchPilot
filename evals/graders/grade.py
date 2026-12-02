"""Evaluation dataset loader + grading entrypoint."""

from __future__ import annotations

import json
from pathlib import Path

from evals.graders.metrics import (
    passes,
    recall_at_k,
    recovery_rate,
    task_success,
)

DATASETS = Path("evals/datasets")


def load_jsonl(name: str) -> list[dict]:
    path = DATASETS / name
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def grade_retrieval(cases: list[dict]) -> dict:
    scores = [recall_at_k(set(c["gold_evidence_ids"]), c["retrieved_ids"]) for c in cases]
    mean = sum(scores) / len(scores) if scores else 0.0
    return {"recall@5": mean, "pass": passes("recall@5", mean)}


def grade_agent(results: list[dict]) -> dict:
    done = sum(1 for r in results if r["completed"])
    recovered = sum(1 for r in results if r.get("recovered"))
    eligible = sum(1 for r in results if r.get("eligible"))
    return {
        "task_success": task_success(done, len(results)),
        "recovery_rate": recovery_rate(recovered, eligible),
    }
