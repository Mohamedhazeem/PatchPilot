# PatchPilot — Web Redesign, API Completion & End-to-End Wiring

**Goal**: Turn the bare `apps/web` scaffold into a production-ready, dark "mission-control" web app for the whole product (marketing landing + authenticated console), with **real authentication end-to-end** (better-auth, email/password), and complete/harden the FastAPI backend so every screen is wired to real, contract-conforming endpoints — verifiably secure, stable, accessible, and covered end-to-end.

## Verified current state (do not re-derive)

- `apps/web/`: Next.js 16 scaffold only. `app/layout.tsx` + `app/page.tsx` (one `<h1>`). No `globals.css`, Tailwind v4 deps installed but unwired and **no `postcss.config.mjs`** (required by `@tailwindcss/postcss`). No components, no API client, no auth. `packages/contracts/src/index.ts` is a stub.
- `services/api/`: only 4 of ~14 contract routes exist — `GET/POST /v1/repositories`, `POST /v1/issues`, `POST /v1/issues/{id}/runs`. Missing: `/health/ready`, `/v1/me`, `GET /v1/runs` + `GET /v1/runs/{id}`, `GET .../events` (SSE), `GET .../diff`, `GET/POST /v1/approvals[...]`, `POST /v1/runs/{id}/cancel`, `GET /v1/usage`, `GET /v1/issues`.
- **Auth is broken as wired**: `deps.get_context` requires `membership_lookup`, which nothing supplies → every protected route 500s. `container.py` defaults to `_MemoryRepo`/`GitHubAppClient("","")`; `Container.build()` never called per-request; `GitHubAppClient.get_installation` returns `None` (installs always rejected). No dev-auth path either.
- **Migrations are raw SQL** replayed wholesale by `infra/alembic/env.py` on every `alembic upgrade head` (no alembic version table). New migration = new `.sql` file, and **every statement must be re-runnable** (`IF NOT EXISTS` / guarded blocks — see `0001`, `0006`).
- **RLS covers `tenant_memberships`** (0006), so a pre-tenant membership lookup cannot run as a plain runtime query — needs a bootstrap path (see Auth architecture). `app_users` is global by design. `app_private` schema exists since `0001` and is otherwise unused — reserved for this.
- **uvicorn 0.55.0 is already in `uv.lock`** (via fastmcp) → `uv run uvicorn services.api.main:app --port 8000` from repo root works (namespace package). No new Python deps.
- No security headers anywhere; `next.config.mjs` is empty; Next is not configured `output: 'standalone'`; no Dockerfile for web.
- Playwright is **not** a dependency anywhere (`@playwright/test` appears in lockfile only as an optional peer of Next).
- `.env` ships with blank secrets (correct). `.env.example` lacks `BETTER_AUTH_*`, `NEXT_PUBLIC_*`, `AUTH_ALLOW_SIGNUP`. README says DB port `55432` but compose maps `5432` — fix docs.
- CI runs `make verify` + pnpm lint/typecheck/test/build; no e2e job, no Docker build check, no `pnpm audit`, no `concurrency` cancel-in-progress. GitHub Actions **services cannot override the container command**, so the e2e job must start ParadeDB via a `docker run` step to pass `shared_preload_libraries=pg_search,pg_cron,pg_stat_statements` (as `infra/docker-compose.yml` does).
- Spec: `specs/001-patchpilot-mvp/`; API contract: `specs/001-patchpilot-mvp/contracts/api.md`; data model: `data-model.md`; states: `domain/run.py`; security baseline: `docs/security.md` (§1 trust boundaries, §3 tenant isolation, §7 audit, §8 data handling, §9 mandatory security suite — all apply to this work).

## User decisions (locked)

1. **Scope**: full app shell — landing page + authenticated console (dashboard, repositories, issues/defects intake, runs list, run detail with timeline/evidence/diff/approval, approvals inbox, usage, settings).
2. **Backend**: implement missing read/decision endpoints **and** full hardening (auth wiring, Postgres path, GitHub verification).
3. **Auth = better-auth, real everywhere, no bypass.** Email + password with a symbol-required password policy; self-hosted inside the Next app; Postgres-backed; designed so **social/OIDC providers can be added later via better-auth config only**. Dev/CI auth uses the same code path as prod — no static-token escape hatch.
4. **Visual direction**: dark "mission control / ops console" — dense, evidence-first, amber/green status signals, mono type for SHAs/IDs, subtle glow/grid, framer-motion animation.
5. **Dependencies approved**: shadcn/ui (Radix), lucide-react, framer-motion, recharts. Playwright (`@playwright/test`, dev-only) approved for E2E. **Newly approved by user**: `better-auth`, `pg`, `@types/pg` (dev). No other new deps without asking. No new Python deps (serve SSE via plain `StreamingResponse`).
6. **Production-ready =** app quality + CI green + deploy artifacts (web Dockerfile, `.dockerignore`, env docs) + `docs/` updates.
7. **Demo**: seeded demo tenant/user/runs in Postgres behind `NEXT_PUBLIC_DEMO_MODE=1` (banner only — same real auth, real DB, real RLS). Seed creates the demo user through the real better-auth sign-up path. Never seeded in prod-configured deployments.
8. **E2E**: Playwright, **full demo journey**, Chromium in CI, against real ParadeDB Postgres (no mocks, no in-memory shortcuts, no auth bypass).

## Converge-check findings (verified in repo, folded into this plan)

- Migrations replay whole directory each run → `0007` must be idempotent; assume no alembic version table semantics.
- RLS on `tenant_memberships` blocks pre-tenant lookup → resolve via a `SECURITY DEFINER` function in `app_private` (below). Without this, `membership_lookup` cannot work — the plan's linchpin.
- `app_private` schema is unused today → reuse it for the resolver; keeps tenant data RLS-clean.
- `app_users` columns confirmed: `oidc_issuer`, `oidc_subject` (UNIQUE pair), `email citext`, `display_name`. Memberships: `(tenant_id, user_id)` PK, `role ∈ {owner,admin,maintainer,developer,viewer}`, `status ∈ {invited,active,suspended,removed}`.
- better-auth (verified against current docs): `jwt()` plugin issues session-JWTs and exposes **`/api/auth/jwks`** (default `jwksPath`); default algorithm **EdDSA/Ed25519**; `authClient.token()` fetches a JWT; `/api/auth/token` endpoint exists; default JWT TTL 15 min; issuer/audience default to baseURL unless set via `jwt({ jwt: { issuer, audience, expirationTime } })`; keys stored in a `jwks` table; schema tables are `user`, `session`, `account`, `verification` (+ `jwks`).
- Web route handlers must use the **Node.js runtime** (`export const runtime = 'nodejs'`, `dynamic = 'force-dynamic'`) — pg driver, not edge.
- GHA services can't override image CMD → CI runs ParadeDB via `docker run`.
- `apps/web` needs `postcss.config.mjs` (`@tailwindcss/postcss` is already in devDeps) for Tailwind v4.
- Google Fonts need network at build time → prefer `next/font/google`; if build host lacks net access, fall back to `next/font/local` with vendored woff2 (note in task 6).
- README DB port mismatch (55432 vs 5432) → fix in docs task.
- Seed must `SET LOCAL app.tenant_id` so RLS-scoped inserts pass; sign-up happens over HTTP before any SQL seeding.

## Auth architecture (better-auth, concrete & verified)

- **Placement**: `apps/web/lib/auth.ts` (server) + `auth-client.ts` (browser). Route handler at `app/api/auth/[...all]/route.ts` (`runtime='nodejs'`, `dynamic='force-dynamic'`) → `auth.handler`. DB: `new Pool({ connectionString: process.env.DATABASE_URL })` — same Postgres the API uses.
- **Config**: `secret: process.env.BETTER_AUTH_SECRET` (≥32 random bytes), `baseURL: BETTER_AUTH_URL` (e.g. `http://localhost:3000`), `emailAndPassword: { enabled: true, minPasswordLength: 12, disableSignUp: AUTH_ALLOW_SIGNUP !== 'true' }`, plugins `[jwt({ jwt: { issuer: BETTER_AUTH_URL, audience: 'patchpilot-api', expirationTime: '15m' } })]`, session: httpOnly, `SameSite=Lax`, `Secure` in prod, 7-day sliding expiry. Telemetry disabled. Rate limiting enabled for auth endpoints (~10/5min/IP; single-process; document that multi-instance needs edge limiting).
- **Password policy**: ≥12 chars, ≥1 upper/lower/digit/**symbol**. Enforced in **two** places we control: (a) client inline validation (UX); (b) server-side guard via `hooks: { before: createAuthMiddleware(...) }` matching `/sign-up/email` and `/reset-password` to reject non-conforming passwords with a stable error code (verify exact hook signature against installed version; fallback: `emailAndPassword.minPasswordLength` covers length, complexity via the same hook). Client and server messages identical. Hashing stays better-auth default (scrypt) — no custom crypto.
- **Schema** (`infra/db/migrations/0007_better_auth.sql`, raw SQL, idempotent, replayed every migrate): schema `auth`; tables `user`, `session`, `account`, `verification`, `jwks` (names/columns from `npx auth generate` output for the installed version — paste exact DDL into the migration; do not hand-write columns); plus `app_private.resolve_membership(text, text)` (below). Grants: `web` role DML on `auth.*` (dev: same superuser URL as API; prod: dedicated role — documented in `docs/web.md`).
- **Membership resolution (the missing link)**:
  ```sql
  CREATE OR REPLACE FUNCTION app_private.resolve_membership(p_issuer text, p_subject text)
  RETURNS TABLE(tenant_id uuid, user_id uuid, role text, email text, display_name text)
  LANGUAGE sql STABLE SECURITY DEFINER SET search_path = app_private, app, pg_temp
  AS $$
    SELECT m.tenant_id, u.id, m.role, u.email::text, u.display_name
    FROM app.app_users u
    JOIN app.tenant_memberships m ON m.user_id = u.id
    WHERE u.oidc_issuer = p_issuer AND u.oidc_subject = p_subject AND m.status = 'active'
  $$;
  REVOKE ALL ON FUNCTION app_private.resolve_membership(text,text) FROM PUBLIC;
  GRANT EXECUTE ON FUNCTION app_private.resolve_membership(text,text) TO <runtime role>;
  ```
  Owned by migrator; only this function crosses the RLS boundary (read-only, parameterized). `/v1/me` + every protected route call it with `(issuer, sub)` from the verified JWT.
- **Issuers must match**: the API treats `BETTER_AUTH_URL` as the OIDC issuer. `get_context` passes `issuer=settings.oidc_issuer` (set `OIDC_ISSUER=$BETTER_AUTH_URL`, `OIDC_AUDIENCE=patchpilot-api`).
- **JWT verification (FastAPI)**: `PyJWKClient(f"{OIDC_ISSUER}/api/auth/jwks")`, `jwt.decode(..., algorithms=["EdDSA"])` (pin to what JWKS advertises — verify at implementation; matrix test covers mismatch → 401). PyJWT ≥ 2.8 supports EdDSA; `pyjwt[crypto]` present. `leeway=30s`.
- **Browser → API**: `authClient.token()` (from `jwtClient()`) fetched on demand, held in memory only; `fetch` attaches `Authorization: Bearer`; **memory only, never localStorage/cookies readable by JS**.
- **App-shell guard**: `(app)/layout.tsx` does `auth.api.getSession({ headers: await headers() })`; no session → `redirect('/login')`. Defense in depth on top of API 401s; not a substitute for API authz.
- **Session cookie** is the only credential in the browser; rotating it is better-auth's job. Logout = `signOut()` + router refresh.
- **Forgot password**: implemented behind `AUTH_EMAIL_ENABLED=true` + SMTP env; when off, the UI shows no reset link (honest, not a dead button). Demo: disabled.
- **Future providers**: adding Google/GitHub/Okta = config-only (`socialProviders: {...}` or any better-auth plugin) + env vars; zero FastAPI changes (issuer-agnostic is NOT assumed — issuer is pinned to the web app, which may itself broker social logins via better-auth; the API contract stays stable).

## Design system (dark mission control)

- **Tokens (Tailwind v4 `@theme`, CSS-first in `globals.css`)**: bg `#0B0E14`, panel `#11161F`, panel-2 `#161D29`, border `#1F2937`, text `#E6EAF2`, muted `#8B94A7`, accent amber `#F5B04C`, ok `#34D399`, danger `#F87171`, info `#60A5FA`; status colors mapped 1:1 to the 15 `RunState` values. Radius ~10px, 1px hairline borders, soft glow only on accents.
- **Type**: `next/font` — display (e.g. `Space Grotesk`), Inter for UI, `JetBrains Mono` for SHAs/hashes/IDs; tabular-nums for metrics.
- **Motion**: framer-motion page-enter (fade+y≤8px), run-timeline pulse, approval-card entrance; `useReducedMotion()` respected; CSS `prefers-reduced-motion` fallback.
- **Charts**: recharts, themed, only on `/usage` + dashboard sparkline (dynamic-imported).
- **Components**: shadcn/ui primitives, vendored, ≤200 lines each (AGENTS.md §3.2).

## Frontend architecture (`apps/web`)

Route groups: `app/(marketing)/` public landing; `app/(auth)/login|signup`; `app/(app)/` authed shell (server-side session check in layout); `app/api/auth/[...all]/route.ts`; `not-found.tsx`, `global-error.tsx`, per-segment `error.tsx`/`loading.tsx`.

- `lib/api/client.ts` — typed fetch: base `/backend/*` rewritten by `next.config.mjs` → FastAPI (no CORS); attaches in-memory JWT from `authClient.token()` (fetched once per session-ish, cached in memory with expiry); parses `{error:{code,message,request_id,retryable}}` → typed `ApiError`; 15s `AbortSignal.timeout`; bounded retry (2x, exp backoff+jitter) for idempotent GETs only; POST helpers auto-attach `Idempotency-Key: crypto.randomUUID()` (stable per logical action); surfaces `request_id` in thrown errors.
- `lib/api/types.ts` — hand-maintained mirrors; `packages/contracts` expanded identically (additive, no runtime).
- `lib/auth-client.ts` — `createAuthClient({ plugins: [jwtClient()] })`; exports `signIn`, `signUp`, `signOut`, `useSession`, `getToken`.
- `lib/run-events.ts` — SSE via `fetch` + `ReadableStream`; `Last-Event-ID` resume; backoff; after 3 failures → 5s polling + "live paused" chip.
- `lib/run-state.ts` — single map `RunState → {label, tone, step, description}` used everywhere.
- Untrusted content (issue text, evidence, diffs): **plain text only**; diff via tiny local tokenizer; **no `dangerouslySetInnerHTML`**.
- Server components fetch initial data; client revalidates interactive screens; mutations via route handlers/server actions holding the JWT server-side where practical.

## Screens (all with loading / empty / error / stale states)

1. **Landing** (`/`): hero + animated evidence-chain diagram (issue → evidence → repro → patch → approval → PR), 6-step how-it-works, tiered-autonomy strip, metrics band labeled **targets, not measured results**, honest-limitations footer, full SEO metadata.
2. **Login / signup**: better-auth forms; 12-char + symbol guidance; server+client validation, generic "invalid credentials" errors; signup gated by `AUTH_ALLOW_SIGNUP` (else "invitation only"); forgot-password link only when `AUTH_EMAIL_ENABLED`.
3. **App shell**: collapsible sidebar (Dashboard, Repositories, Defects, Runs, Approvals w/ pending badge, Usage, Settings), tenant chip, demo banner when `NEXT_PUBLIC_DEMO_MODE=1`, user menu (name/email, sign out), skip-to-content, `aria-live="polite"` status region.
4. **Dashboard**: stat cards (active runs, pending approvals, spend vs $5 cap), recent runs, pending-approval callouts; empty → CTA "Connect a repository".
5. **Repositories**: table + connect dialog (installation id + full name), inline validation, revoked shown as such.
6. **Defects**: list + "New defect" form (source_type, title, description, external_ref) with prominent "untrusted input" notice; idempotent submit → run detail.
7. **Runs list**: filter by state group (All / Active / Awaiting approval / Terminal), search, cursor pagination; columns: state, repo, defect, base SHA (mono), cost, updated.
8. **Run detail** (`/runs/[id]`): header (repo, defect, SHA copy, branch, cost, status, cancel w/ confirm when non-terminal); **timeline** of 15-state machine; sections: **Evidence** (refs + short `content_hash`, copy), **Claims** (observed/reproduced/validated/hypothesis/unverified + evidence links), **Diff** (approved scope, ± colored), **Tests** (baseline vs patched), **Report**, **Approval** card when `awaiting_tier3_approval`.
9. **Approvals** (inbox + inline): repo, base SHA, diff-hash prefix, file count, path-policy result, tests, cost est./cap, expiry countdown; Approve / Request changes / Reject behind confirm dialogs; disabled while submitting; on `409 approval_invalidated` → banner "approval no longer valid — refreshed" + refetch. No bulk approve, no auto-approve.
10. **Usage** (`/usage`): recharts spend/day + tokens by model + per-run cost table; budget progress vs $5 cap; `Intl.NumberFormat`.
11. **Settings**: tenant + connection status, demo banner if on, notification prefs (honest placeholder), doc links.
12. **No-membership screen**: authenticated but no tenant → "ask your tenant admin" explainer (not a broken dashboard).

## Backend work (`services/api`, `src/patchpilot`)

1. **DI fixes**: per-request container via `Depends(get_container)`; Postgres path requires `DATABASE_URL` (fail closed at boot when `APP_ENV=production` and missing); in-memory fallback kept **only** for unit tests, selected explicitly, never implicit — and never used by e2e/demo. `membership_lookup` → `app_private.resolve_membership`.
2. **JWKS verification**: issuer/audience from settings; `PyJWKClient(f"{OIDC_ISSUER}/api/auth/jwks")`; algorithms pinned (`["EdDSA"]` default, tolerate advertised set); `leeway=30`; `GET /v1/me` → `{user, tenant, role, permitted_repositories}`.
3. **New routes** (tenant-scoped, envelope errors, `Cache-Control: no-store`): `GET /health/ready` (DB ping + version), `GET /v1/me`, `GET /v1/issues` (paginated), `GET /v1/runs?status&limit&cursor`, `GET /v1/runs/{id}` (run + report), `GET /v1/runs/{id}/diff`, `GET /v1/runs/{id}/events` (SSE: named events `run_state|evidence|approval_required|done`, 15s heartbeat, `Last-Event-ID` resume; broker = PG poll 2s behind a `RunEventBroker` port), `POST /v1/runs/{id}/cancel` (state-machine-guarded), `GET /v1/approvals?status=pending`, `GET /v1/approvals/{id}`, `POST /v1/approvals/{id}/decision` (role `tier3:approve` + `ApprovalService.decide` re-check → 200 updated record or **409 `approval_invalidated`**; idempotent replay), `GET /v1/usage`. Contract doc `specs/001-patchpilot-mvp/contracts/api.md` gains these (additive only).
4. **GitHub adapter**: real installation lookup (JWT → `/app/installations/{id}`, 5-min cache); `dev-*` installation ids accepted **only** when `APP_ENV != 'production'` → synthetic active installation; no new deps.
5. **Rate limiting**: stdlib token bucket on mutating routes (~30/min/tenant+IP); single-process; documented; edge/LB is the multi-instance answer.
6. **Error mapping**: domain errors → stable codes; never leak internals; `request_id` always set.

## Migration & seed

- `infra/db/migrations/0007_better_auth.sql`: raw SQL, **idempotent**, creates schema `auth` + tables `user|session|account|verification|jwks` (DDL from `npx auth generate` for the pinned version — paste, don't hand-write), plus `app_private.resolve_membership(...)` from above, plus `GRANT USAGE ON SCHEMA auth` + DML grants for the web DB role (document `web_runtime` role creation for prod in `docs/web.md`; in dev/CI the same `DATABASE_URL` owner is used). Verified by running `alembic upgrade head` **twice** on a scratch DB.
- `scripts/seed_demo.py` (idempotent; refuses unless `PATCHPILOT_DEMO=1` or `--force-dev-only`): `alembic upgrade head` (via existing `make db.migrate`) → wait for `NEXT_PUBLIC` web up → `POST {WEB_ORIGIN}/api/auth/sign-up/email` for `demo@patchpilot.local` (if `user exists`, sign in instead) → insert tenant/`app_users` (`oidc_issuer=BETTER_AUTH_URL`, `oidc_subject=auth.user.id`)/membership (owner)/repo/issue/3 runs (`awaiting_tier3_approval` w/ report+diff+pending approval / `investigating` / `pr_opened`)/usage rows — all with `SET LOCAL app.tenant_id` so RLS passes; prefer existing repositories/use-cases over hand-written SQL where practical. `--reset` deletes only rows tagged with fixed demo UUIDs.

## Cross-axis hardening

**Security** — CSP (`default-src 'self'`; `script-src 'self'` + per-request nonce via middleware; `connect-src 'self'`; `img-src 'self' data:`; `style-src 'self' 'unsafe-inline'`; `frame-ancestors 'none'`; `base-uri 'none'`; `object-src 'none'`; `form-action 'self'`), `X-Content-Type-Options`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `X-Frame-Options: DENY`, HSTS (prod), `Cross-Origin-Opener-Policy: same-origin`; no tokens in storage/logs/URLs; `no-store` on authed responses; plain-text rendering of untrusted content; idempotency keys on mutations; demo/seed inert unless flagged (tested under `APP_ENV=production`); better-auth rate limits; generic credential errors; signup off in prod; parameterized SQL only; approval revalidation server-side (TOCTOU, security.md §6.2); `gitleaks` unchanged; `pnpm audit --prod` advisory in CI.

**Stability** — `AbortSignal.timeout`; bounded GETs; SSE→poll fallback + "live paused"; per-segment error boundaries + `global-error.tsx`; no optimistic approval UI; ISO-8601 UTC + `Intl` rendering; display-only cost math; `pool_pre_ping` + statement timeout + bounded pool; `X-Accel-Buffering: no` + 15s heartbeat; graceful 503 envelope when DB down; append-only, **idempotent** migrations.

**Accessibility (WCAG 2.1 AA)** — keyboard-complete (Radix + roving tabindex, focus-trapped dialogs), visible `:focus-visible`, contrast-verified palette, `aria-label` on icon buttons, `aria-describedby` on errors, `aria-live` status, skip link, landmarks, table captions, `prefers-reduced-motion`. Verified in E2E (keyboard-only walkthrough).

**Performance** — ≤200 kB First Load JS/route (`next/dynamic` for recharts/framer-motion); RSC shell; font subsetting + `display: swap` (use `next/font/google`; if the build host has no network route to fonts, vendor woff2 via `next/font/local`); no client waterfalls; pagination on growing lists; SSE over polling; `output:'standalone'`, `poweredByHeader: false`.

**Observability** — `X-Request-ID` propagated web→API and surfaced in error toasts; JSON logs without payloads; OTel/Langfuse untouched; web vitals dev-only; CI uploads Playwright report + traces on failure.

**Testing matrix**
- Web (vitest + RTL): api-client envelope/retry/idempotency; auth-client session handling; run-state map; approval-card invalidation; list empty/error states; SSE parser.
- `tests/contract`: every new endpoint — 401/403, cross-tenant 404, 422, idempotent replay, decision 200 + stale 409, cancel 409, SSE auth + first bytes, `/health/ready` 200/503; **JWT matrix**: wrong issuer/audience/expired/no-membership/wrong-tenant → 401/403; tampered token rejected.
- `tests/security`: prod-flag inertness (`APP_ENV=production` → demo seed refuses, dev flags ignored); security headers on web responses; tampered-hash approval rejected; signup disabled in prod config; `app_private.resolve_membership` returns zero rows for bogus subject.
- **E2E (`apps/web/e2e/`, Playwright, Chromium)** — real stack. CI `e2e` job: `ubuntu-latest`, `docker run -d --name pg -e POSTGRES_PASSWORD=patchpilot -p 5432:5432 paradedb/paradedb:0.27.1 postgres -c shared_preload_libraries=pg_search,pg_cron,pg_stat_statements` (+ wait loop with `pg_isready`), `uv sync --extra dev`, `make db.migrate` (with retries until DB ready), `pnpm install --frozen-lockfile`, `pnpm build`, `uv run playwright install --with-deps chromium`, `pnpm e2e:ci`. Playwright config: `webServer:` array — `uvicorn services.api.main:app --port 8000` and `pnpm start --port 3000` (env: `BETTER_AUTH_*`, `DATABASE_URL`, `NEXT_PUBLIC_DEMO_MODE=1`, `PATCHPILOT_DEMO=1`), readiness on `/health/ready` + `/`; `globalSetup` runs `uv run python scripts/seed_demo.py` after servers are up (idempotent). Specs:
  1. `landing.spec.ts` — hero, CTA → `/login`.
  2. `auth.spec.ts` — seeded login OK; bad credentials rejected; sign-out; unauth deep-link redirect.
  3. `journey.spec.ts` — connect repo (dev id) → submit defect → run appears → `awaiting_tier3_approval` → approval card shows hashes/payload → approve → `pr_opened` → usage shows spend.
  4. `stale-approval.spec.ts` — double-approve → 409 path → invalidated UI state; no duplicate PR effect.
  5. `a11y.spec.ts` — keyboard-only: login → dashboard → run → approval dialog (focus trap, Esc, confirm).
  - `workers: 1` CI, `retries: 2`, `trace: 'on-first-retry'`, `screenshot: 'only-on-failure'`; `baseURL=http://localhost:3000`. Scripts: `pnpm e2e` / `pnpm e2e:ci`.
  - `scripts/smoke.sh` (curl): headers, `/health/live`, sign-in → `/v1/me` — pre-merge gate.
- All existing suites stay green: `make verify` + `pnpm lint/typecheck/test/build` + **`pnpm e2e:ci`**.

**Supply chain / CI / deploy**
- `apps/web/Dockerfile` (multi-stage `node:26-alpine`, non-root, standalone, HEALTHCHECK); `.dockerignore`; optional `web` compose profile.
- CI: new `e2e` job as above; web Docker build (build-only); `pnpm audit --prod` advisory; `concurrency: { group: ${{ github.workflow }}-${{ github.ref }}, cancel-in-progress: true }`; pnpm + uv caches.
- `docs/web.md`: modes (local/demo/prod), env matrix (`DATABASE_URL`, `BETTER_AUTH_SECRET`, `BETTER_AUTH_URL`, `BETTER_AUTH_AUDIENCE`/`OIDC_AUDIENCE`, `NEXT_PUBLIC_DEMO_MODE`, `NEXT_PUBLIC_API_BASE`, `AUTH_ALLOW_SIGNUP`, `DEMO_PASSWORD`), auth flow diagram, runbook (reset demo: recreate DB → `make db.migrate` → seed), prod cutover checklist (generate secret, `AUTH_ALLOW_SIGNUP=false`, SMTP or email disabled, HSTS on, `BETTER_AUTH_URL=https://...`, dedicated `web_runtime` DB role).
- README: quickstart (`make db.up && make db.migrate && pnpm dev` → localhost:3000, demo login) + fix the 55432→5432 port drift; note auth requirement on all `/v1` routes.
- `.env.example` gains all new keys (values blank); `.env` stays uncommitted — add `BETTER_AUTH_SECRET=` etc. locally, never commit.

## Edge cases
SSE buffering → `X-Accel-Buffering: no` + heartbeat; token expiry mid-session → re-fetch via `authClient.token()` (silent); approval decided elsewhere → SSE/poll surfaces invalidation; base-SHA moved → 409 → forced refresh (never auto-retry); concurrent decisions → disabled buttons + idempotent replay; empty tenant → guided empty + no-membership screen; API down → offline banner + client-side draft preserved; huge diff → server-capped render + download; reduced motion; long names/SHAs (truncate + tooltip); demo flag mis-set → hard fail with clear message; signup spam → rate limit + prod disable; wrong-issuer/wrong-kid JWT → 401; migration double-run → 0007 idempotent; seed re-run → sign-in fallback; `pg_search` missing → migrator error message documented (needs `shared_preload_libraries`); JWKS kid rotation → PyJWKClient refetches on unknown kid.

## Ordered task list

1. **Auth foundation**: `0007_better_auth.sql` (idempotent; schema `auth` + `app_private.resolve_membership`) + grants; `apps/web` better-auth server/client (`auth.ts`, `auth-client.ts`, `app/api/auth/[...all]/route.ts`), config (EdDSA JWT, issuer/audience, 15-min TTL, session cookie, rate limit, telemetry off), `AUTH_ALLOW_SIGNUP` gate + hook-based symbol enforcement + client mirror, login/signup pages, session-guarded `(app)` layout, sign-out. Verify: signup → signin → `GET /api/auth/token` → JWKS fetch roundtrip against local Postgres.
2. **API auth wiring**: FastAPI validates better-auth JWT (pinned EdDSA, `PyJWKClient("{OIDC_ISSUER}/api/auth/jwks")`, leeway 30s), `membership_lookup` → `resolve_membership`, per-request container (Postgres; refuses implicit memory path in prod), `/v1/me`, `/health/ready`; contract tests incl. full rejection matrix + double-migrate check.
3. **Read endpoints**: runs list/detail, issues list, diff, approvals get/list, usage; pagination + envelope; contract tests.
4. **Decision + lifecycle + SSE**: cancel (state machine), SSE broker + endpoint, approval decision revalidation + idempotency → 409 path; security tests (409, prod-flag inertness, `resolve_membership` zero-rows).
5. **Demo seed**: `scripts/seed_demo.py` (idempotent; `PATCHPILOT_DEMO=1` guard; sign-up→sign-in fallback; `SET LOCAL app.tenant_id` inserts).
6. **Web foundation**: `postcss.config.mjs`, `globals.css` with `@import "tailwindcss"` + `@theme` tokens, `next.config.mjs` (rewrite `/backend/*`, standalone, `poweredByHeader:false`, headers), CSP middleware + nonce, shadcn primitives, `lib/` (api client, types, auth-client, run-events, run-state), landing page, app shell + sidebar.
7. **Screens**: repositories → issue intake → runs list (loading/empty/error each); run detail (timeline/evidence/claims/diff/approval) with live SSE; approvals inbox + decision dialog; usage; settings; no-membership screen.
8. **E2E harness**: `playwright.config.ts` + `e2e/{landing,auth,journey,stale-approval,a11y}.spec.ts`; `pnpm e2e(:ci)`; CI `e2e` job (docker ParadeDB step + uv + pnpm + Playwright chromium + artifacts); `scripts/smoke.sh`.
9. **Hardening**: a11y audit (keyboard, contrast, aria-live, reduced-motion), copy/honesty pass (metrics as targets), CSP/headers verified (`scripts/smoke.sh`), perf budget check (≤200 kB First Load JS), remove dev-only code paths from prod builds.
10. **Ship**: all gates green; CI updated (e2e + Docker build + concurrency); Dockerfile + compose `web` profile; `docs/web.md`; README fix (quickstart, port, auth note); `.env.example`; final seeded walkthrough with screenshots. Logical commits per AGENTS.md §3.1 only if user asks.

## Validation gates (all must pass)

`make verify` · `pnpm lint && pnpm typecheck && pnpm test && pnpm build` · **`pnpm e2e:ci` green** · web Docker build · `scripts/smoke.sh` PASS · `alembic upgrade head` twice on scratch DB (0007 idempotent) · manual walkthrough (login → connect repo → defect → live run → approve → `pr_opened` → usage) · prod-flag inertness tests green · security headers verified · JWT rejection matrix green.

## Risks

- better-auth API surface drift vs docs → pin exact version; schema from its own `generate` output; roundtrip test in task 1 fails loudly on mismatch (JWKS alg, table names) — this is the earliest possible signal.
- `app_private.resolve_membership` becomes a security boundary → owned by migrator, `SECURITY DEFINER`, pinned `search_path`, `STABLE`, explicit `GRANT EXECUTE` only to runtime role; covered by a test asserting direct `tenant_memberships` SELECT fails for runtime role.
- E2E flake → readiness gates (`/health/ready`, `/`), seeded IDs fixed, retries + trace artifacts; never `test.fixme` without an issue link.
- CI ParadeDB boot flake → `pg_isready` retry loop (30×2s) before migrate; same image as local compose.
- CSP nonce + Next inline bootstrap scripts → nonce plumbed via middleware into `script-src`; verified by header test in `smoke.sh`.
- Seed coupling to HTTP sign-up → seed fails fast with clear error if web isn't up; CI orders steps deterministically.
- Approval UX fatigue → no bulk approve; explicit dialogs; visible expiry; no pre-checked consent.
- Scope creep into agent/sandbox internals → web consumes the HTTP contract only; sandbox/graph untouched.

## Out of scope

Real social/OIDC provider configuration (documented how-to only), SMTP delivery (reset flow gated off by default), multi-browser E2E, visual-regression service, merging PRs, new Python deps, i18n, mobile-native, schema changes beyond additive `0007`, tenant-model/RLS policy changes, Tier-0 files, edge/runtime swap for API routes (Node runtime pinned), rate-limit infra beyond better-auth + stdlib.

## Resolved during planning (was open)

- Usage aggregation: query `usage_events` directly with `GROUP BY date_trunc('day', ...)` for the MVP page; revisit only if slow.
- Fonts: `next/font/google`; fallback to vendored `next/font/local` if the build network blocks Google Fonts.
- `AUTH_ALLOW_SIGNUP` default: `false`; demo seed/dev sets `true` explicitly; prod stays `false` until invites exist.

## Open questions (non-blocking, pin at implementation)

- Exact disable-signup flag name in the installed better-auth version (`emailAndPassword.disableSignUp` vs a `hooks.before` 403) — resolve in task 1 via the installed package's types/docs.
- `jwks` rotation period — default (no rotation) for MVP; enabling `rotationInterval` later only needs `PyJWKClient` (already refetches on unknown `kid`).
- Whether `docker compose` gains the `web` service in this change or a follow-up — default: include it (cheap).
