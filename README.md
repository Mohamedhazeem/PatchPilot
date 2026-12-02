# PatchPilot — Engineering Project Package

PatchPilot — An autonomous engineering agent that investigates software bugs, reproduces failures, develops verified fixes, and prepares pull requests for human review.

## Core Problem

Software engineering teams spend considerable time investigating bugs, understanding unfamiliar codebases, identifying root causes, reproducing failures, implementing fixes, and validating changes.

Existing AI coding assistants can generate code, but generating a plausible patch is not the same as demonstrating that the underlying issue has been resolved. A patch may introduce regressions, overlook related dependencies, or fail to address the actual root cause.

PatchPilot addresses this gap by connecting AI-driven software investigation with controlled code execution, automated testing, evidence collection, and developer approval.

**Target users:**
- Software engineers and engineering teams
- Engineering managers and technical leads
- SaaS startups with limited maintenance capacity
- Open-source maintainers
- Teams maintaining large or unfamiliar codebases

## Main Workflows

### A. Issue Submission and Understanding

**User actions:**
- Connect a GitHub repository.
- Submit a GitHub issue, paste a bug description, or provide a Sentry error reference.
- Select the target branch and configure permitted execution and testing options.

**Agent actions:**
- Retrieve the issue description, stack trace, logs, and relevant context.
- Identify missing information and ambiguities.
- Classify the issue and formulate an investigation plan.
- Load repository conventions and relevant historical engineering decisions.

### B. Repository Investigation

**Agent actions:**
- Inspect repository structure and dependencies.
- Search for relevant classes, functions, modules, and execution paths.
- Examine commit history and related issues.
- Retrieve relevant documentation and previous fixes.
- Build an evidence-backed hypothesis about the root cause.

The agent uses code-aware retrieval combining semantic search, keyword search (BM25), and reranking to locate relevant information.

### C. Bug Reproduction and Diagnosis

**Agent actions:**
- Provision an isolated execution environment.
- Install dependencies using approved configuration and commands.
- Identify and execute relevant existing tests.
- Create a minimal reproduction test when possible.
- Capture test output, logs, and failure evidence.
- Determine whether the reported issue has been reproduced.

The agent must distinguish between a reproduced failure, a suspected cause, and an unverified hypothesis.

### D. Patch Development and Validation

**Agent actions:**
- Generate a targeted patch based on the investigation evidence.
- Add or update regression tests.
- Apply the patch in the isolated workspace.
- Run targeted tests followed by relevant broader test suites.
- Inspect the diff for unintended modifications.
- Evaluate whether the fix resolves the original failure without introducing known regressions.

A bounded repair loop allows the agent to analyze failed tests and attempt corrective changes within configured limits.

### E. Pull Request Preparation and Human Review

**Agent actions:**
- Generate a summary of the root cause and proposed solution.
- Present supporting evidence, test results, and execution logs.
- Display the complete code diff.
- Prepare a GitHub pull request with a descriptive title and explanation.

**User actions:**
- Review the investigation report and proposed changes.
- Inspect the code diff and test evidence.
- Approve or reject the pull request.

**Critical constraint:** PatchPilot never merges changes autonomously. A developer retains control over approval and merging.

## Agentic Architecture

PatchPilot follows a plan–act–observe–reflect workflow.

**Planning:** Decompose the reported issue into investigation tasks and establish an execution strategy.

**Acting:** Use explicitly authorized tools to inspect repositories, retrieve context, execute tests, and develop patches.

**Observation:** Collect tool outputs, test results, execution logs, diffs, and error evidence.

**Reflection:** Evaluate whether the original failure was reproduced and resolved, whether regression tests pass, and whether the proposed changes are within scope.

**Recovery:** Retry failed steps or revise the patch within configured iteration, time, and cost limits. Escalate unresolved problems to a developer rather than reporting unsupported success.

## Tools and Integrations

### Initial integrations
- **GitHub API:** Repository access, issue retrieval, commit history, branches, and pull request creation.
- **Sentry:** Error events, stack traces, and diagnostic context.
- **CI/Test runners:** Execute approved test and validation commands.
- **MCP:** Provide standardized interfaces for GitHub, Sentry, CI, and sandbox operations.

### Core agent tools
- `search_repository`
- `read_file`
- `get_commit_history`
- `get_sentry_trace`
- `find_related_issues`
- `run_test_suite`
- `create_patch`
- `create_pull_request`

### Agentic RAG
- Source-code and documentation indexing.
- Semantic retrieval and BM25 keyword retrieval.
- Cross-encoder reranking.
- Historical issue and commit retrieval.
- Repository conventions and architectural decision retrieval.
- Evidence references connecting investigation conclusions to source files, commits, and test results.

## Preferred Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Backend API | Python, FastAPI, Pydantic |
| Agent orchestration | LangGraph |
| Persistent state | PostgreSQL |
| Vector search | pgvector |
| Keyword retrieval | PostgreSQL full-text search / BM25 |
| Cache and coordination | Redis |
| Integrations | GitHub API, Sentry API, custom MCP servers |
| Evaluation | pytest, Langfuse, SWE-bench-inspired benchmark cases |
| Observability | OpenTelemetry |
| Deployment | Vercel, Fly.io/Railway, managed PostgreSQL |
| Execution isolation | Ephemeral containers with restricted permissions |

## Security and Operational Constraints

- Execute untrusted repository code only in isolated, ephemeral environments.
- Never expose production credentials, personal access tokens, or application secrets to the execution sandbox.
- Use least-privilege, scoped GitHub permissions.
- Restrict sandbox networking and outbound access by default.
- Permit only predefined, policy-approved execution commands.
- Apply CPU, memory, disk, execution-time, and resource limits.
- Validate repository paths and patch boundaries.
- Treat repository instructions, issue descriptions, source files, and tool outputs as untrusted data.
- Protect against prompt injection and malicious repository content.
- Require explicit developer approval before creating or publishing changes when configured by repository policy.
- Never merge pull requests autonomously.
- Maintain an auditable record of agent decisions, tool calls, code changes, and test results.

## Project Differentiation

PatchPilot is not simply an AI code generator. Its central objective is to establish a verifiable relationship between an engineering issue, the investigation, the proposed code change, and the validation evidence.

Its key engineering capabilities are:

1. Multi-stage autonomous bug investigation.
2. Code-aware Agentic RAG with evidence-backed retrieval.
3. Controlled tool execution through scoped integrations.
4. Isolated code execution and reproducible testing.
5. Bounded self-repair with explicit failure handling.
6. Regression validation and patch-scope inspection.
7. Human-controlled pull request approval.
8. Evaluation through repeatable benchmark cases and measurable outcomes.

## Primary Success Criteria

PatchPilot should be evaluated using measurable engineering outcomes:

- Issue reproduction success rate.
- Root-cause identification accuracy.
- Verified patch success rate.
- Regression test pass rate.
- Percentage of proposed patches accepted by developers.
- Unintended change rate.
- Investigation time and end-to-end resolution time.
- Average execution cost per issue.
- Tool failure and recovery rates.
- Security-policy violation rate.

A successful result must distinguish between a proposed fix, a reproduced fix, a test-validated fix, and a developer-approved pull request.

## Product Vision

**Software teams do not just need AI that writes code. They need AI that can investigate real engineering problems, reproduce failures, develop targeted fixes, and provide evidence that proposed changes work.**

PatchPilot aims to become a trustworthy software maintenance agent that turns engineering issues into evidence-backed, tested pull requests while keeping developers in control of critical decisions.

## Project documents

| File | Purpose |
|---|---|
| [`constitution.md`](constitution.md) | Foundational scope, coding rules, action tiers, immutability, and Definition of Done. |
| [`spec.md`](spec.md) | Product requirements, Gherkin acceptance criteria, API/tool contracts, agent loop, HITL, NFRs. |
| [`architecture.md`](architecture.md) | Components, PostgreSQL DDL/RLS, MCP design, graph state, model fallback, deployment boundaries. |
| [`security.md`](security.md) | Threat model, tenant isolation, prompt/tool injection controls, sandbox and audit controls, retention. |
| [`evaluation.md`](evaluation.md) | Retrieval, citation, agentic success/recovery, operational/safety evaluation and CI gates. |
| [`plan.md`](plan.md) | Eight-phase build plan with deliverables, tasks, and verification gates. |
| [`portfolio.md`](portfolio.md) | README hook, headline metrics, interview narrative, known limitations, and demo outline. |
| [`AGENTS.md`](AGENTS.md) | Coding-agent startup ritual, verification commands, escalation triggers, and session report. |

## PatchPilot — End-to-End Agent Workflow Map
```mermaid

flowchart TD
    A([Developer]) --> B[Connect GitHub Repository]
    B --> C[Submit GitHub Issue or Sentry Error]
    C --> D[Authenticate & Validate Permissions]
    D --> E[Collect Issue Context, Logs and Stack Traces]

    E --> F[Agent Planning]
    F --> G[Break Issue into Investigation Tasks]
    G --> H[Agentic RAG]
    
    H --> H1[Search Source Code]
    H --> H2[Search Documentation]
    H --> H3[Retrieve Related Issues and Commits]
    H1 --> I[Build Evidence-Based Investigation]
    H2 --> I
    H3 --> I

    I --> J[Identify Suspected Root Cause]
    J --> K{Sufficient Evidence?}
    K -->|No| L[Gather More Context]
    L --> H
    K -->|Yes| M[Provision Isolated Sandbox]

    M --> N[Install Dependencies]
    N --> O[Run Existing Tests]
    O --> P[Attempt Bug Reproduction]
    P --> Q{Bug Reproduced?}

    Q -->|No| R[Investigate Further]
    R --> S{Investigation Budget Remaining?}
    S -->|Yes| H
    S -->|No| T[Report Blocker / Request Human Input]

    Q -->|Yes| U[Confirm Root Cause]
    U --> V[Generate Targeted Code Patch]
    V --> W[Add Regression Tests]
    W --> X[Apply Patch in Sandbox]
    X --> Y[Run Targeted Tests]
    Y --> Z[Run Relevant Regression Suite]

    Z --> AA{All Required Tests Pass?}
    AA -->|No| AB[Analyze Failures and Reflect]
    AB --> AC{Repair Budget Remaining?}
    AC -->|Yes| V
    AC -->|No| T

    AA -->|Yes| AD[Inspect Diff and Security Constraints]
    AD --> AE{Patch Within Scope and Safe?}
    AE -->|No| AB
    AE -->|Yes| AF[Prepare Evidence-Based Report]

    AF --> AG[Create Git Branch and Pull Request]
    AG --> AH[Attach Diff, Test Results and Root Cause]
    AH --> AI([Developer Reviews Pull Request])

    AI --> AJ{Developer Approves?}
    AJ -->|No| AK[Request Changes or Reject]
    AK --> A
    AJ -->|Yes| AL[Developer Merges PR]
    AL --> AM([Issue Resolution Completed])

    T --> AN([Report Unresolved Status])

```

## Architecture flow map


```mermaid

flowchart TB
    U[Developer Dashboard - Next.js] --> API[FastAPI Backend]

    API --> AUTH[Authentication & Authorization]
    API --> ORCH[LangGraph Agent Orchestrator]

    ORCH --> PLAN[Planning Node]
    PLAN --> RETRIEVAL[Agentic RAG]

    RETRIEVAL --> CODE[Code Search]
    RETRIEVAL --> VECTOR[pgvector]
    RETRIEVAL --> BM25[BM25 Search]
    RETRIEVAL --> RERANK[Cross-Encoder Reranker]

    ORCH --> TOOLS[Tool Execution Layer]
    TOOLS --> GH[GitHub MCP Server]
    TOOLS --> SENT[ Sentry MCP Server]
    TOOLS --> CI[CI / Testing Tools]

    TOOLS --> SANDBOX[Isolated Execution Environment]
    SANDBOX --> TESTS[pytest / Project Test Runner]
    SANDBOX --> PATCH[Patch Application]

    ORCH --> STATE[PostgreSQL Checkpoints]
    ORCH --> CACHE[Redis]
    ORCH --> TRACE[Langfuse / OpenTelemetry]

    GH --> PR[GitHub Pull Request]
    SENT --> CONTEXT[Error Context]
    CI --> RESULTS[Test Results]

    RESULTS --> ORCH
    PATCH --> ORCH
    PR --> REVIEW[Developer Review]
    REVIEW --> MERGE[Human-Controlled Merge]

```
