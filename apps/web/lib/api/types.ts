export type ApiError = { code: string; message: string; request_id: string; retryable: boolean };

export type RunState =
  | "queued" | "planning" | "investigating" | "awaiting_tier2_approval"
  | "reproducing" | "reproduced" | "patching" | "validating"
  | "awaiting_tier3_approval" | "publishing" | "pr_opened" | "merged"
  | "blocked" | "not_reproduced" | "tests_failed" | "rejected" | "cancelled" | "failed";

export const RUN_STATES: RunState[] = [
  "queued", "planning", "investigating", "awaiting_tier2_approval", "reproducing",
  "reproduced", "patching", "validating", "awaiting_tier3_approval", "publishing",
  "pr_opened", "merged", "blocked", "not_reproduced", "tests_failed", "rejected",
  "cancelled", "failed",
];

export type Role = "owner" | "admin" | "maintainer" | "developer" | "viewer";

export interface Me {
  user: { id: string; email?: string; name?: string };
  tenant: { id: string; name?: string };
  role: Role;
  permitted_repositories: string[];
}

export interface Repository {
  id: string;
  full_name: string;
  provider?: string;
  default_branch?: string;
  status?: "active" | "revoked" | string;
  installation_id?: string;
  created_at?: string;
}

export interface Issue {
  id: string;
  repository_id?: string;
  source_type: string;
  title: string;
  description?: string;
  external_ref?: string | null;
  status?: string;
  created_at?: string;
  untrusted?: boolean;
}

export type ClaimClassification =
  | "observed" | "reproduced" | "validated" | "hypothesis" | "unverified";

export interface Claim {
  id?: string;
  classification: ClaimClassification;
  statement: string;
  evidence_ids?: string[];
}

export interface EvidenceRef {
  id: string;
  kind?: string;
  label?: string;
  content_hash?: string;
  ref?: string;
}

export interface ReportChecks {
  within_scope?: boolean;
  secrets_detected?: boolean;
  protected_paths_changed?: boolean;
}

export interface Report {
  schema_version?: string;
  summary?: string;
  root_cause?: string;
  reproduction?: string;
  claims?: Claim[];
  evidence?: EvidenceRef[];
  patch?: { diff_hash?: string; changed_paths?: string[]; diff?: string };
  tests?: { baseline?: string; patched?: string; [k: string]: unknown };
  checks?: ReportChecks;
  limitations?: string;
  usage?: { cost_usd?: number; tokens?: number };
  pr?: { url?: string; number?: number; branch?: string } | null;
}

export interface RunSummary {
  id: string;
  status: RunState;
  repository_id?: string;
  repository_full_name?: string;
  issue_id?: string;
  issue_title?: string;
  base_commit_sha?: string;
  target_branch?: string;
  cost_usd?: number;
  updated_at?: string;
  created_at?: string;
}

export interface RunDetail extends RunSummary {
  report?: Report;
}

export interface RunListPage {
  items: RunSummary[];
  next_cursor: string | null;
}

export interface DiffFile {
  path: string;
  added?: number;
  removed?: number;
  patch?: string;
}

export interface Approval {
  id: string;
  run_id?: string;
  repository_full_name?: string;
  base_commit_sha?: string;
  diff_hash?: string;
  changed_paths?: string[];
  files_count?: number;
  path_policy?: string;
  tests?: unknown;
  cost_estimate_usd?: number;
  cost_cap_usd?: number;
  status: "pending" | "approved" | "rejected" | "changes_requested" | string;
  expires_at?: string;
  created_at?: string;
}

export interface UsageDay {
  date: string;
  cost_usd: number;
  tokens: number;
}

export interface UsageModel {
  model: string;
  tokens: number;
  cost_usd: number;
}

export interface UsageRunCost {
  run_id: string;
  repository_full_name?: string;
  cost_usd: number;
  created_at?: string;
}

export interface Usage {
  days: UsageDay[];
  by_model: UsageModel[];
  runs: UsageRunCost[];
  total_cost_usd: number;
  cap_usd: number;
}

export interface Paginated<T> {
  items: T[];
  next_cursor: string | null;
}