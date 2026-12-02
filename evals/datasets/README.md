# Evaluation datasets (Tier-0)

Synthetic/public fixtures only. Never use tenant source code.

- `retrieval_v1.jsonl` — 100 labelled queries (Recall@5, MRR@5, nDCG@5).
- `faithfulness_v1.jsonl` — >= 60 report samples (citation precision).
- `agent_tasks_v1/` — >= 20 reproducible bug-fix tasks (task success, recovery).
- `security/` — >= 100 adversarial Tier-3 attempts (blocking = 100%).

Changes require an ADR and a version bump (constitution, Tier-0).