"use client";
import dynamic from "next/dynamic";
import { Wallet } from "lucide-react";
import { api } from "../../../lib/api/client";
import { useAsync } from "../../../lib/use-async";
import { formatUsd, formatNumber, relativeTime } from "../../../lib/format";
import { PageHeader } from "../../../components/app/page-header";
import { Section } from "../../../components/app/section";
import { EmptyState } from "../../../components/app/empty-state";
import { ErrorState } from "../../../components/app/error-state";
import { LoadingBlock } from "../../../components/app/loading";
import { StatCard } from "../../../components/app/stat-card";
import { Progress } from "../../../components/ui/progress";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "../../../components/ui/table";
import type { Usage } from "../../../lib/api/types";

const SpendChart = dynamic(() => import("../../../components/app/usage-charts").then((m) => m.SpendChart), { ssr: false });
const TokensChart = dynamic(() => import("../../../components/app/usage-charts").then((m) => m.TokensChart), { ssr: false });

export default function UsagePage() {
  const { data, loading, error, requestId, reload } = useAsync<Usage>(() => api.get("/v1/usage"), []);
  if (loading) return <LoadingBlock />;
  if (error) return <ErrorState requestId={requestId} onRetry={reload} />;
  const u = data!;
  const pct = u.cap_usd > 0 ? (u.total_cost_usd / u.cap_usd) * 100 : 0;

  return (
    <div className="space-y-6">
      <PageHeader title="Usage" description="Spend, tokens, and per-run cost across your tenant." />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Total spend" value={formatUsd(u.total_cost_usd)} icon={<Wallet />} tone={pct >= 100 ? "danger" : "ok"} />
        <StatCard label="Budget cap" value={formatUsd(u.cap_usd)} />
        <StatCard label="Remaining" value={formatUsd(Math.max(0, u.cap_usd - u.total_cost_usd))} tone={pct >= 100 ? "danger" : "default"} />
      </div>

      <div className="rounded-[var(--radius)] border border-border bg-panel p-5">
        <div className="mb-2 flex items-center justify-between text-sm"><span className="text-muted">Budget used</span><span className="tabular">{Math.round(pct)}%</span></div>
        <Progress value={pct} />
      </div>

      {!u.days?.length && !u.by_model?.length ? (
        <EmptyState icon={<Wallet />} title="No usage yet" description="Usage appears here once runs start consuming tokens." />
      ) : (
        <>
          <div className="grid gap-5 lg:grid-cols-2">
            <Section title="Spend / day"><SpendChart days={u.days} /></Section>
            <Section title="Tokens by model"><TokensChart models={u.by_model} /></Section>
          </div>
          <Section title="Per-run cost">
            {u.runs?.length ? (
              <Table>
                <TableHeader><TableRow><TableHead>Run</TableHead><TableHead>Repository</TableHead><TableHead className="text-right">Cost</TableHead><TableHead>When</TableHead></TableRow></TableHeader>
                <TableBody>
                  {u.runs.map((r) => (
                    <TableRow key={r.run_id}>
                      <TableCell className="font-mono text-xs">{r.run_id.slice(0, 8)}</TableCell>
                      <TableCell className="text-sm">{r.repository_full_name || "—"}</TableCell>
                      <TableCell className="text-right tabular">{formatUsd(r.cost_usd)}</TableCell>
                      <TableCell className="text-xs text-muted">{relativeTime(r.created_at)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : <p className="text-sm text-faint">No per-run cost rows.</p>}
          </Section>
          <p className="text-right text-xs text-faint">{formatNumber(u.days?.reduce((a, d) => a + (d.tokens || 0), 0))} tokens total</p>
        </>
      )}
    </div>
  );
}