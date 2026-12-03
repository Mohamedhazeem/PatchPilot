import type { RunState } from "./api/types";

export type Tone = "muted" | "info" | "ok" | "accent" | "danger";
export type StateGroup = "active" | "awaiting" | "terminal";

export interface RunStateMeta {
  label: string;
  tone: Tone;
  step: number;
  group: StateGroup;
  description: string;
}

export const RUN_STATE_META: Record<RunState, RunStateMeta> = {
  queued: { label: "Queued", tone: "muted", step: 0, group: "active", description: "Run accepted and waiting for a worker." },
  planning: { label: "Planning", tone: "info", step: 1, group: "active", description: "Building an investigation plan." },
  investigating: { label: "Investigating", tone: "info", step: 2, group: "active", description: "Tracing the failure through the codebase." },
  awaiting_tier2_approval: { label: "Awaiting Tier-2", tone: "accent", step: 3, group: "awaiting", description: "Needs approval for an isolated mutation." },
  reproducing: { label: "Reproducing", tone: "info", step: 4, group: "active", description: "Attempting to reproduce the issue." },
  reproduced: { label: "Reproduced", tone: "ok", step: 5, group: "active", description: "Failure reproduced against the base commit." },
  patching: { label: "Patching", tone: "info", step: 6, group: "active", description: "Generating a candidate patch." },
  validating: { label: "Validating", tone: "info", step: 7, group: "active", description: "Running the test command allowlist." },
  awaiting_tier3_approval: { label: "Awaiting approval", tone: "accent", step: 8, group: "awaiting", description: "External action gated on human approval." },
  publishing: { label: "Publishing", tone: "info", step: 9, group: "active", description: "Publishing the approved branch and PR." },
  pr_opened: { label: "PR opened", tone: "ok", step: 10, group: "terminal", description: "Pull request opened for human review." },
  merged: { label: "Merged", tone: "ok", step: 11, group: "terminal", description: "Merged by a human. Never asserted by PatchPilot." },
  blocked: { label: "Blocked", tone: "danger", step: 8, group: "terminal", description: "Blocked by policy or a protected path change." },
  not_reproduced: { label: "Not reproduced", tone: "muted", step: 5, group: "terminal", description: "Issue could not be reproduced; not reported as resolved." },
  tests_failed: { label: "Tests failed", tone: "danger", step: 7, group: "terminal", description: "Validation failed against the patched tree." },
  rejected: { label: "Rejected", tone: "danger", step: 8, group: "terminal", description: "Tier-3 action rejected by a human." },
  cancelled: { label: "Cancelled", tone: "muted", step: 2, group: "terminal", description: "Cancelled by a requester or maintainer." },
  failed: { label: "Failed", tone: "danger", step: 2, group: "terminal", description: "Run failed unexpectedly." },
};

export const TIMELINE_STEPS = [
  "Queued", "Investigating", "Reproduced", "Patching", "Validating", "Approval", "PR opened",
] as const;

export function meta(state: RunState | string | null | undefined): RunStateMeta {
  if (state && state in RUN_STATE_META) return RUN_STATE_META[state as RunState];
  return { label: state || "Unknown", tone: "muted", step: 0, group: "active", description: "" };
}

export function isActive(state: RunState | string | null | undefined): boolean {
  return meta(state).group === "active";
}

export const TONE_BADGE: Record<Tone, string> = {
  muted: "bg-panel-2 text-muted border-border",
  info: "bg-info-soft text-info border-info/30",
  ok: "bg-ok-soft text-ok border-ok/30",
  accent: "bg-accent-soft text-accent border-accent/30",
  danger: "bg-danger-soft text-danger border-danger/30",
};

export const TONE_DOT: Record<Tone, string> = {
  muted: "text-muted",
  info: "text-info",
  ok: "text-ok",
  accent: "text-accent",
  danger: "text-danger",
};