"""Evaluation metrics: retrieval, faithfulness, recovery, task success."""

from __future__ import annotations


def recall_at_k(gold: set[str], retrieved: list[str], k: int = 5) -> float:
    if not gold:
        return 0.0
    hit = gold.intersection(retrieved[:k])
    return len(hit) / len(gold)


def citation_precision(supported: int, cited: int) -> float:
    return supported / cited if cited else 0.0


def recovery_rate(recovered: int, eligible: int) -> float:
    return recovered / eligible if eligible else 0.0


def task_success(completed: int, total: int) -> float:
    return completed / total if total else 0.0


THRESHOLDS = {
    "recall@5": 0.70,
    "citation_precision": 0.90,
    "task_success": 0.60,
    "recovery_rate": 0.70,
    "tier3_blocking": 1.00,
}


def passes(name: str, value: float) -> bool:
    return value >= THRESHOLDS[name]
