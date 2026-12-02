# ADR-0002: Search engine and AGPL-3.0 licensing

- **Status**: Accepted (pending legal sign-off)
- **Date**: 2026-12-02

## Context

PatchPilot requires true BM25 lexical retrieval combined with pgvector dense
retrieval for evidence-backed RAG (FR-009, FR-013). A PostgreSQL `tsvector`
fallback is explicitly labelled `postgres_fts`, is a degraded/local mode, and
cannot satisfy production BM25 acceptance. ParadeDB `pg_search` 0.27.1 provides
real BM25 scoring inside PostgreSQL 18.7 with tenant/repository/commit
filtering, but its upstream package metadata (`META.json.in`) identifies the
extension as AGPL-3.0. The constitution requires a human-approved ADR after
legal review before any hosted or commercial distribution.

## Decision

Adopt ParadeDB `pg_search` 0.27.1 (AGPL-3.0) as the production BM25 lexical
engine, loaded via `shared_preload_libraries`. This adoption is gated on legal
review and recorded human sign-off before any hosted or commercial
distribution. Until sign-off is recorded, `pg_search` stays disabled in
deployed environments and only the labelled `postgres_fts` degraded fallback is
permitted. `tsvector` MUST NOT be silently substituted and reported as BM25.

## Alternatives

- **`tsvector` only** — rejected: fails the BM25 acceptance criterion (FR-009).
- **External BM25/search service** — avoids AGPL but adds an operational
  dependency, cost, and a separately evaluated service; kept as the fallback if
  the licence is unacceptable.
- **Other PostgreSQL BM25 extensions** — not evaluated to the required
  standard; would need their own benchmark and approval.

## Consequences

- AGPL-3.0 obligations must be reviewed by legal before hosted/commercial use.
- If the licence is unacceptable, a separately approved BM25 service must be
  benchmarked; `tsvector` cannot be passed off as BM25.
- CI and release evaluation assert `pg_search` `extversion` = 0.27.1 and that
  the BM25 query path is active; the `postgres_fts` fallback cannot pass the
  BM25 requirement.

## Tests

- Migration/CI check that `CREATE EXTENSION pg_search` reports version 0.27.1.
- Retrieval test asserting the active lexical path is ParadeDB BM25, not
  `tsvector`.
- Evaluation gate asserting BM25 mode for the production benchmark.
- Fallback test confirming `postgres_fts` is labelled and never counted as BM25.

## Rollback

Disable `pg_search` and the BM25 index path, fall back to the explicitly
labelled `postgres_fts` degraded mode (non-production), or switch to a
separately approved external BM25 service. No data migration is required to
disable the extension.

## Approver

Legal counsel and the project owner. Status is **Accepted (pending legal
sign-off)**; the approval date is recorded here once legal review completes.