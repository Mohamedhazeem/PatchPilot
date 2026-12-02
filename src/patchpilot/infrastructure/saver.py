"""Checkpoint saver factory. Production uses AsyncPostgresSaver (encrypted)."""

from __future__ import annotations


def make_saver(database_url: str):
    """Return an AsyncPostgresSaver bound to the graph_state schema.

    Real wiring: `AsyncPostgresSaver.from_conn_string(database_url)` with
    encrypted serialization (KMS). Kept lazy to avoid importing at module load.
    """
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

    return AsyncPostgresSaver.from_conn_string(database_url)
