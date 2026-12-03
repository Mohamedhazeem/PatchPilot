"use client";
import Link from "next/link";
import { Activity, ShieldCheck, Wallet, FolderGit2, ArrowRight } from "lucide-react";
import { api } from "../../../lib/api/client";
import { useAsync } from "../../../lib/use-async";
import { formatUsd, relativeTime, shortSha } from "../../../lib/format";
import { StatCard } from "../../../components/app/stat-card";
import { PageHeader } from "../../../components/app/page-header";
import { Section } from "../../../components/app/section";
import { EmptyState } from "../../../components/app/empty-state";
import { ErrorState } from "../../../components/app/error-state";
import { LoadingRows } from "../../../components/app/loading";
import { StateBadge } from "../../../components/app/state-badge";
import { Button } from "../../../components/ui/button";
import { Progress } from "../../../components/ui/progress";
import type { RunListPage, Approval, Usage } from "../../../lib/api/types";

export default function Dashboard() {
  const runs = useAsync<RunListPage>(() => api.get("/v1/runs?limit=5"), []);
  const approvals = useAsync<{ items: Approval[] }>(() => api.get("/v1/approvals?status=pending"), []);
  const usage = useAsync<Usage>(() => api.get("/v1/usage"), []);

  const active = runs.data?.items.filter((r) => !["merged", "pr_opened", "failed", "cancelled", "blocked", "not_reproduced", "tests_failed", "rejected"].includes(r.status)).length ?? 0;
  const pending = approvals.data?.items.length ?? 0;
  const spend = usage.data?.total_cost_usd ?? 0;
  const cap = usage.data?.cap_usd ?? 5;

  return (
    <div className="space-y-6">
      <PageHeader title="Dashboard" description="Live posture across your tenant’s investigations." />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Active runs" value={active} icon={<Activity />} tone="accent" hint="in flight now" />
        <StatCard label="Pending approvals" value={pending} icon={<ShieldCheck />} tone={pending > 0 ? "accent" : "default"} hint="awaiting a human" />
        <StatCard
          label="Spend"
          value={formatUsd(spend)}
          icon={<Wallet />}
          tone={spend >= cap ? "danger" : "ok"}
          hint={<span className="block">of {formatUsd(cap)} cap <span className="text-faint">· {Math.round((spend / cap) * 100)}%</span></span>}
        />
      </div>

      <div className="rounded-[var(--radius)] border border-border bg-panel p-5">
        <div className="mb-2 flex items-center justify-between text-sm">
          <span className="text-muted">Budget</span>
          <span className="tabular text-text">{formatUsd(spend)} / {formatUsd(cap)}</span>
        </div>
        <Progress value={(spend / cap) * 100} />
      </div>

      <Section
        title="Recent runs"
        actions={
          <Button asChild variant="ghost" size="sm">
            <Link href="/runs">View all <ArrowRight /></Link>
          </Button>
        }
      >
        {runs.loading ? <LoadingRows rows={4} /> : runs.error ? <ErrorState requestId={runs.requestId} onRetry={runs.reload} /> : !runs.data?.items.length ? (
          <EmptyState
            icon={<FolderGit2 />}
            title="No runs yet"
            description="Connect a repository and file a defect to start your first investigation."
            action={<Button asChild><Link href="/repositories">Connect a repository</Link></Button>}
          />
        ) : (
          <ul className="divide-y divide-border">
            {runs.data.items.map((r) => (
              <li key={r.id}>
                <Link href={`/runs/${r.id}`} className="flex items-center gap-3 py-3 transition-colors hover:bg-panel-2/40">
                  <StateBadge state={r.status} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{r.issue_title || r.repository_full_name || r.id.slice(0, 8)}</p>
                    <p className="truncate font-mono text-xs text-faint">{r.repository_full_name} · {shortSha(r.base_commit_sha)}</p>
                  </div>
                  <span className="text-xs text-muted">{relativeTime(r.updated_at)}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Section>
    </div>
  );
}