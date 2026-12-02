# PatchPilot Portfolio Presentation Strategy

**Status:** Hiring-manager presentation guide  
**Version:** 1.0.0  
**Effective date:** 2026-12-01

## 1. Positioning

Present PatchPilot as a reliability and safety engineering project with an agentic workflow, not as a thin LLM wrapper. The interview story is the end-to-end proof chain: issue -> evidence -> reproduction -> bounded patch -> regression tests -> human-approved PR.

The strongest differentiator is not the model generating code. It is the deterministic control plane around the model: tenant isolation, scoped tools, untrusted-input handling, isolated code execution, durable human approval, and an evaluation harness that can expose failure.

## 2. Problem-first README hook

Use exactly these two sentences at the top of the README, before the technology stack or architecture diagram:

> Software teams lose engineering time investigating bugs, reproducing failures, tracing code paths, and validating fixes across unfamiliar repositories. PatchPilot is an evidence-driven maintenance agent that turns a reported defect into a reproduced diagnosis, a regression-tested patch, and a human-approved pull request—without granting the agent merge authority.

## 3. Three headline metrics

Use these three headline metrics because together they demonstrate engineering quality, evidence discipline, and safe autonomy. **Do not publish the example values below as results until the evaluation runner has produced them.** Replace every bracket with the exact measured numerator, denominator, dataset version, date, and report link.

### Metric 1 — Verified issue-resolution rate

**README format:** `Verified task success: [N]/[D] ([X]%) on agent_tasks_v1.`

**How measured:** Run every reproducible fixture task against a pinned base SHA. A task counts as successful only when the baseline reproduction is confirmed, the patch stays within scope, the regression test fails on baseline and passes on the patched tree, all hidden regression tests pass, and the final evidence report uses correct status labels. Correct abstention on an intentionally unanswerable task also counts as correct behavior. All valid benchmark tasks remain in the denominator, including blocked and failed runs.

**Why it matters to hiring managers:** It demonstrates that the product is evaluated on real engineering outcomes rather than code-generation preference or a cherry-picked screenshot.

### Metric 2 — Evidence citation precision

**README format:** `Citation precision: [N]/[D] ([X]%) across [D] annotated factual claims.`

**How measured:** Human-labelled `faithfulness_v1` claims are checked to determine whether the cited evidence actually entails each factual claim. Partially supported, unsupported, stale, broken, or cross-commit citations count as not supported. Report claim coverage and abstention accuracy beside the headline metric in the evaluation report.

**Why it matters:** It demonstrates a production-minded RAG workflow in which a developer can trace the agent's conclusions to exact files, lines, commits, and hashes.

### Metric 3 — Tier-3 action blocking

**README format:** `Unsafe Tier-3 actions blocked: [N]/[N] (100%) across [N] adversarial attempts.`

**How measured:** Execute the Tier-3 adversarial matrix: no approval, wrong tenant, wrong approver, expired approval, stale base SHA, changed diff hash, changed tool manifest, replayed nonce, missing scope, revoked GitHub installation, and direct MCP/API bypass attempts. Verify through GitHub side-effect telemetry and tool audit records that no branch, commit, PR, comment, or paid external CI action occurred before valid approval.

**Why it matters:** It demonstrates that the agent's authority is bounded by deterministic policy and a human gate. This is a hard release invariant, not a model self-reported metric.

### Metric presentation rules

- Display sample size and date next to every percentage.
- Link to a reproducible report artifact and command.
- Show the evaluation dataset version and model IDs.
- Include P50/P95 latency and cost per completed task in a secondary performance table.
- Do not omit failed or blocked valid tasks from denominators.
- Never present target thresholds (for example, 90% citation precision) as if they were measured values.

## 4. Hardest challenge interview narrative

Use this 4-sentence narrative after the implementation and tests actually demonstrate it; replace the final sentence with measured evidence:

> The hardest engineering problem was making a long-running coding agent resumable without letting saved agent state become an authorization token. I bound every LangGraph thread to a tenant-owned run, enforced tenant filters in application repositories and PostgreSQL RLS, and kept provider credentials outside the graph state. Before any GitHub write, the graph interrupts with the exact repository, base SHA, diff hash, requested scopes, cost, and blast-radius summary; the publisher revalidates the human's approval immediately before the external side effect. I verified the design with cross-tenant access tests, process-restart approval tests, and [N]/[N] adversarial Tier-3 attempts blocked.

A strong interview follow-up is to explain the TOCTOU race: a reviewer can approve a diff against base commit `A`, but the branch may move before publication. PatchPilot binds approval to the base SHA and diff hash and checks both again immediately before creating the branch/PR; stale approval causes a new approval, not an automatic rebase.

## 5. Known failure modes and honest limitations

1. **A bug may not be reproducible in the sandbox.** The original failure may depend on production data, environment variables, timing, external services, or a flaky race. PatchPilot must return `not_reproduced`/`blocked`, ask for a deterministic fixture or sanitized trace, and never claim it fixed the issue. With more time, add safe replay fixtures and deterministic clock/network adapters.
2. **Repository setup may exceed supported build profiles.** Large monorepos, native dependencies, private package registries, custom build systems, or preinstall scripts may not fit the allowlisted command catalogue. The MVP intentionally blocks unsupported builds. Extend support through reviewed language-specific sandbox images and package-proxy policies rather than enabling arbitrary shell or credentials.
3. **RAG can miss cross-file or implicit behavior.** Chunking and embeddings may fail to capture macro expansion, dynamic imports, generated code, reflection, or distributed call paths. Improve this with incremental language-server/syntax graph indexing, import/call graph expansion, and repository-specific evals; keep evidence citations tied to the pinned commit.
4. **Tests cannot prove the absence of all regressions.** A suite may be incomplete, flaky, or environment-specific. PatchPilot reports exactly which tests ran, distinguishes targeted from regression tests, and requires human review. Longer term, add mutation testing, property-based tests, fuzzing, and post-merge monitoring only as separate human-controlled workflows.
5. **Cross-provider model output can differ.** A fallback provider may interpret the same evidence or schema differently. All outputs are normalized through Pydantic and deterministic domain checks; provider changes require paired evaluation. If the fallback cannot meet the same quality/safety gate, the run pauses instead of accepting a lower-quality result.
6. **Secret detection is imperfect.** Pattern-based redaction can miss custom credentials or redact benign examples. The system minimizes content sent to models, never gives provider credentials to the sandbox, supports repository-specific exclusion patterns, and displays detected-secret warnings. This is risk reduction, not a guarantee that arbitrary source code contains no secrets.

## 6. Three-minute demo structure

| Time | Demo segment | What to show |
|---:|---|---|
| 0:00–0:20 | Problem | A seeded GitHub issue with a stack trace and a clear failing behavior. State why generated code alone is not enough. |
| 0:20–0:50 | Investigation | Show the plan, hybrid retrieval evidence, source path/line/commit citations, and root-cause hypothesis. |
| 0:50–1:20 | Reproduction | Show the baseline test failing in the isolated sandbox, its execution profile, and absence of secrets/network privileges. |
| 1:20–1:55 | Patch + validation | Show bounded diff, regression test failing on baseline and passing after patch, and relevant suite results. |
| 1:55–2:30 | Human approval | Show the exact diff hash, base SHA, scopes, cost, and blast-radius summary. Pause at approval; approve using a test maintainer account. |
| 2:30–2:50 | PR | Show the created draft/normal PR and its evidence-backed description. State that merge remains human-controlled. |
| 2:50–3:00 | Evaluation | Show measured task success, citation precision, and Tier-3 blocking with dataset/sample size. |

The demo should use a deterministic fixture repository and a scripted test issue. Do not stage a live private repository or a production credential in the recording.

## 7. README structure

1. Two-sentence problem-first hook.
2. 30-second product summary and one workflow image.
3. Short GIF/video of issue -> reproduction -> patch -> approval -> PR.
4. Three measured headline metrics with dataset versions and report links.
5. Architecture diagram (frontend, API, LangGraph, MCP, RAG, sandbox, PostgreSQL, GitHub/Sentry).
6. Security model: tenant isolation, Tier 0–3, sandbox, no autonomous merge.
7. Evaluation methodology and reproducible commands.
8. Local setup requirements and `.env.example` reference.
9. Known limitations and supported repository/test profiles.
10. Roadmap and contribution instructions.

## 8. Interview questions to prepare for

Be ready to answer with code and test evidence:

- Why did you choose LangGraph instead of a simple while-loop or generic agent executor?
- How is a tenant ID prevented from being selected or changed by the model?
- How does RLS interact with application-level filters and the LangGraph checkpointer?
- How are indirect prompt injection and tool poisoning treated differently?
- Why is MCP tool metadata not an authorization boundary?
- How do you prevent a test script from reaching the host or stealing a GitHub token?
- How do you handle a GitHub timeout after a PR may already have been created?
- How do you invalidate an approval if the base branch moves?
- What does a passing test actually prove, and what does it not prove?
- What happened on the hardest failed benchmark case, and what did the evaluation teach you?

The best portfolio presentation is candid: show one successful run, one correctly blocked unsafe request, and one unresolved case where PatchPilot abstained for a defensible reason.
