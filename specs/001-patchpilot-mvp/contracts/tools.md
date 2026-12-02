# Contract: MCP Tools (PatchPilot MVP)

From `docs/spec.md` §7. All inputs/outputs are Pydantic v2 (`extra="forbid"`, frozen). Server injects `tenant_id`, `user_id`, installation tokens, scopes, active task-grant ID, and approval ID — never accepted from the model. Every output extends `ToolOutput` (`tool_call_id`, `status`, `duration_ms`, `input_hash`, `output_hash`). Reads are tenant/repo-scoped even with a valid UUID. Tier is assigned in the server registry.

| Tool | Purpose | Min role / scope | Tier |
|---|---|---|---|
| `search_repository` | Hybrid code/docs search on pinned commit | developer+, `repo:contents:read` | 1 |
| `read_file` | Bounded line range at pinned commit (≤ 100 KB) | developer+, `repo:contents:read` | 1 |
| `get_commit_history` | Commit metadata + changed paths | developer+, `repo:contents:read` | 1 |
| `get_sentry_trace` | Redacted Sentry event (PII off) | developer+, `sentry:events:read` | 1 |
| `find_related_issues` | Related issues in same repo | developer+, `repo:issues:read` | 1 |
| `provision_sandbox` | Create scoped ephemeral workspace | maintainer/grant, `sandbox:create` | 2 |
| `create_patch` | Apply validated diff in workspace | active grant, `sandbox:patch` | 2 |
| `run_test_suite` | Run allowlisted test profile | active grant, `sandbox:test:{profile}` | 2 |
| `inspect_diff` | Final diff + scope/security checks | developer+, `sandbox:diff:read` | 1 |
| `create_pull_request` | Publish branch/commit + open PR | owner/admin/maintainer, `github:contents:write` + `github:pull_requests:write` | 3 |

## Key I/O contracts (abridged)
- **SearchRepositoryInput**: `repository_id`, `query(3..4000)`, `commit_sha`, optional `language`, `path_prefix`, `top_k(1..20)` → **Output**: `hits[≤20]` of `EvidenceRef`, `retrieval_version`, `candidate_count`.
- **EvidenceRef**: `evidence_id`, `repository_id`, `commit_sha`, `path`, `line_start/end`, `content_hash`, `source_type(code|documentation|issue|commit|sentry)`.
- **ProvisionSandboxInput**: `repository_id`, `base_commit_sha`, `requested_command_profile_ids ⊆ {python_pytest,node_vitest,node_jest,node_lint,python_lint}` (paths/CPU/mem/disk/network come from the approved grant, not the model).
- **CreatePatchInput**: `workspace_id`, `base_commit_sha`, `unified_diff(≤500k)`, `rationale` → **Output**: `patch_id`, `diff_hash`, `changed_paths`, additions/deletions, `applied`.
- **RunTestSuiteInput**: `workspace_id`, `command_profile_id`, `test_targets[≤30]` (server rejects leading-dash/absolute/traversal/NUL/symlink-escape), `stage(baseline|patched)`, `timeout_seconds(10..600)`.
- **InspectDiffOutput**: `diff_hash`, `changed_paths`, `policy_violations[]`, `secrets_detected`, `protected_paths_changed`, `within_scope`.
- **CreatePullRequestInput**: `repository_id`, `workspace_id`, `base_branch`, `expected_base_sha`, `branch_name(^patchpilot/...)`, `title`, `body`, `diff_hash` — **no approval_id** (server `ToolExecutionContext` carries the one-use approval ID + payload hash after `interrupt()`).

## Rules
- The registry MUST NOT expose `shell`, `exec`, `write_file`, `merge_pull_request`, `approve_pull_request`, `deploy`, or production DB tools.
- Tier-3 `create_pull_request` requires a durable approval bound to the canonical payload hash, base-SHA recheck, and single-use scope; a diff/base/manifest change invalidates it.
- Tool manifest is signed/pinned; a changed manifest hash is rejected at the MCP layer.