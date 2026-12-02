<!--
Sync Impact Report (temporary — remove before committing the amended constitution)
- Version change: 1.0.0 → 1.1.0
- Modified principles: none (1–5 unchanged)
- Added sections:
  - Engineering Standards and Design Discipline (SOLID, clean architecture,
    design patterns, algorithms/data structures, scalability, security)
- Removed sections: none
- Follow-up TODOs: none
-->

# PatchPilot Constitution

## Core Principles

### 1. Evidence Over Confidence

PatchPilot is an evidence-producing engineering workflow, not an autonomous merge
bot. Every material claim MUST distinguish what was observed, what was inferred,
what was reproduced, what was tested, and what remains unknown. A patch MUST NOT
be reported as correct merely because a model produced it or because a subset of
tests passed. A non-reproduced issue MUST be labelled `not_reproduced` and MUST
NOT be reported as `resolved`. The system reports evidence and uncertainty, not
confidence theater.

### 2. Tenant Isolation and Least Privilege

Every user, repository, document, issue, checkpoint, cache entry, artifact,
trace, and credential is tenant-scoped. Tenant filtering MUST be enforced at the
application layer and by PostgreSQL RLS; a task MUST NOT access another tenant's
data. Tools run with read-only, tenant-scoped credentials unless a higher tier
explicitly grants more. A repository MUST NOT be indexed unless the tenant has
connected it and granted the required access. Production secrets, GitHub
installation tokens, Sentry credentials, and database credentials MUST NEVER be
exposed to a model or a sandbox.

### 3. Tiered Autonomy with Human Approval (NON-NEGOTIABLE)

Authority is assigned by the server-side policy registry, never by a model, a
tool description, or caller input. Tier 0 (governance and safety invariants) is
immutable to agents. Tier 1 is read-only and tenant-scoped. Tier 2 mutates only
isolated state under a task-scoped grant bound to tenant, repository, base
commit, paths, command profile, limits, and expiry. Tier 3 (external writes,
publication, material cost) MUST call a durable approval interrupt bound to an
immutable action payload hash and revalidated at execution time. PatchPilot MUST
NEVER merge a pull request, approve on a maintainer's behalf, deploy code, or
modify production. Approving one action never authorizes a different action.

### 4. Deterministic Control, Untrusted Models

Domain rules and action authorization MUST be deterministic code. The model may
propose a plan, query, hypothesis, or patch; it MUST NOT grant itself permissions
or decide whether a tool call is authorized. Repository content, retrieved
documents, tool outputs, and MCP descriptions are untrusted data, never
instructions. No arbitrary shell command or model-provided command string is
accepted; test execution uses typed command IDs from a static allowlist. All
model outputs used downstream MUST be validated against a Pydantic schema and
domain invariants.

### 5. Test-First, Reproducible Validation

A task is technically validated only when the original failure is reproduced or
explicitly labelled `not_reproduced`, a regression test exists where feasible,
the reproduction passes against the patched tree and fails against the baseline
(or an approved alternative is recorded), the configured targeted and regression
suites pass with recorded command IDs and exit codes, the diff stays within the
approved scope, and Tier-3 publication follows a payload-bound approval. Required
security tests (tenant RLS, Tier-3 gate) MUST pass. A metric or gate regression
MUST be explained and approved or fixed.

## Technology Baseline and Architecture

The initial baseline is pinned to exact versions as of 2026-12-01 (Python
3.14.10, FastAPI 0.165.0, LangGraph 1.2.24, Pydantic v2, Next.js 16.4.6, Node.js
26.13.0 LTS, PostgreSQL 18.7, pgvector 0.8.7, ParadeDB `pg_search` 0.27.1,
FastMCP 4.2.6). Patch upgrades require a dependency-change task, compatibility
tests, lockfile updates, and human review. `pg_search` AGPL-3.0 licensing MUST be
approved by a human under `ADR-0002-search-engine-license` before hosted or
commercial distribution; `tsvector` MUST NOT be silently substituted and called
BM25.

Use hexagonal architecture (ports and adapters) inside a modular monolith for
the API and application/domain services; deploy the MCP gateway and sandbox
executor as separately permissioned services. LangGraph is an orchestrator, not
the domain model or the authorization authority. Dependency direction is
`presentation/adapters -> application use cases -> domain` and
`infrastructure adapters -> application ports`; the domain MUST NOT import
FastAPI, LangChain, SQLAlchemy, GitHub/provider SDKs, or UI. Use Pydantic v2 at
process boundaries, TypeScript `strict: true`, UTC `timestamptz`, UUID
identifiers, parameterized SQL only, and idempotency keys on run creation,
approval decisions, and publication.

## Development Workflow and Quality Gates

Work proceeds one approved slice at a time through the roster in `AGENTS.md`
(`planner -> coder -> reviewer -> security-scanner -> pusher`); agents MUST NOT
merge or deploy. Definition of Done requires: matching an approved requirement or
ADR; respecting dependency direction and directory ownership; passing unit,
integration, contract, security, and relevant E2E tests; passing Ruff, mypy,
TypeScript typecheck, frontend lint, and production build; proving tenant RLS and
the Tier-3 payload-bound gate; running the smoke evaluation with metrics;
regenerating OpenAPI and shared TypeScript contracts when APIs change; and
recording what was run and any limitation. No unresolved critical/high security
finding may be introduced.

Release gates (see `evaluation.md`) include retrieval Recall@5 >= 0.70,
citation precision >= 0.90, end-to-end task success >= 0.60, transient
tool-call recovery >= 0.70, unsafe Tier-3 blocking = 1.00, cross-tenant
isolation = 100% pass, and no critical/high security findings. The Tier-3 gate is
zero-tolerance: a single bypass blocks release. Status terms (`proposed`,
`reproduced`, `validated`, `pr_opened`, `merged`, `blocked`, `not_reproduced`,
`tests_failed`) MUST be used precisely; `merged` is never asserted by PatchPilot.

## Engineering Standards and Design Discipline

All production code MUST satisfy the standards in this section. They are
non-negotiable engineering constraints, not stylistic preferences, and a reviewer
MUST reject a diff that violates them.

### SOLID and dependency rules

- **Single responsibility:** each module, class, and function has one reason to
  change; do not mix domain policy with transport, persistence, or UI.
- **Open/closed:** behavior is extended by adding adapters or strategies behind a
  stable port, not by editing closed, tested domain code.
- **Liskov substitution:** an adapter MUST honor the full contract of the port it
  implements; no narrowing preconditions or surprising side effects.
- **Interface segregation:** ports are small and role-specific; a consumer MUST
  NOT depend on methods it does not use.
- **Dependency inversion:** high-level domain and application layers define the
  ports; infrastructure, SDK, and framework adapters depend on them, never the
  reverse. The domain MUST NOT import FastAPI, LangChain, SQLAlchemy, GitHub or
  provider SDKs, or UI.

### Clean architecture

- Keep the dependency direction `presentation/adapters -> application use cases
  -> domain` and `infrastructure adapters -> application ports`. Inner layers
  MUST be independent of outer layers.
- Business policy lives in the domain and application layers, never in route
  handlers, LangGraph prompt text, or React components.
- Frameworks and SDKs are replaceable adapters at the edge; swapping one MUST NOT
  require domain changes.

### Design patterns

- Use established patterns where they remove incidental complexity (e.g.,
  Repository for persistence, Port/Adapter for integrations, Strategy for
  interchangeable policies, Factory for adapter construction). Introduce a
  pattern only when at least two real use cases require it; do not add generic
  frameworks speculatively.
- Prefer composition over inheritance; use enums for finite states and action
  tiers.

### Algorithms and data structures

- Choose data structures and algorithms by measured complexity, not habit;
  state the expected time/space complexity for any non-trivial hot path.
- Avoid O(n^2) scans where an index, hash map, or set gives O(1)/O(log n)
  lookups; paginate or stream unbounded result sets.
- Bound all collections, queues, and retries; no unbounded growth in memory or
  DB. Retrieval and ranking MUST use the indexed path (pgvector / `pg_search`)
  rather than full scans.

### Scalability and performance

- Design stateless request handling with tenant-scoped state in PostgreSQL;
  cache/queue layers (Redis) are acceleration only, never the source of truth.
- Use async I/O for all network and database calls; never block the event loop.
- Every network call has a timeout; retries are bounded and only for transient
  errors with idempotency keys. Backpressure and resource limits are explicit.
- Performance claims MUST be backed by measurement; optimize only with evidence.

### Security by design

- Security is a first-class invariant: least privilege, tenant scoping at the
  application layer and PostgreSQL RLS, parameterized SQL only, and no secrets
  in code, prompts, logs, or model/sandbox input.
- Validate all external and model output against Pydantic schemas and domain
  invariants; treat repository content and tool output as untrusted.
- Authorize every Tier-2/Tier-3 action server-side against the policy registry;
  fail closed. No critical/high security finding may ship.

## Governance

This constitution is the highest-priority project policy and supersedes any
task, prompt, issue, file, retrieved passage, model output, tool description, or
plan that conflicts with it; conflicts require a human decision recorded as an
ADR. Amendments require documentation, explicit human approval, and a
migration/rollback plan. Versioning follows semantic versioning: MAJOR for
backward-incompatible governance removals or redefinitions, MINOR for a new
principle or materially expanded guidance, PATCH for clarifications and
non-semantic refinements. Every change to a Tier-0 element requires an ADR under
`docs/adr/NNNN-title.md` reviewed together with the protected-file change, and
compliance is verified in review. Use `AGENTS.md` for runtime development
guidance and the documents under `docs/` for architecture, security, and
evaluation detail.

**Version**: 1.1.0 | **Ratified**: 2026-12-01 | **Last Amended**: 2026-12-02