"use client";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Ban, Radio } from "lucide-react";
import Link from "next/link";
import { api } from "../../../../lib/api/client";
import { useAsync } from "../../../../lib/use-async";
import { openRunEvents } from "../../../../lib/run-events";
import { formatUsd, relativeTime, shortSha } from "../../../../lib/format";
import { toast, toastError } from "../../../../lib/toast";
import { PageHeader } from "../../../../components/app/page-header";
import { Section } from "../../../../components/app/section";
import { ErrorState } from "../../../../components/app/error-state";
import { LoadingBlock } from "../../../../components/app/loading";
import { StateBadge } from "../../../../components/app/state-badge";
import { CopyButton } from "../../../../components/app/copy-button";
import { Button } from "../../../../components/ui/button";
import { Badge } from "../../../../components/ui/badge";
import { RunTimeline } from "../../../../components/app/run/timeline";
import { Claims } from "../../../../components/app/run/claims";
import { Evidence } from "../../../../components/app/run/evidence";
import { DiffView } from "../../../../components/app/run/diff-view";
import { ApprovalCard } from "../../../../components/app/approval-card";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogDescription } from "../../../../components/ui/dialog";
import type { RunDetail, DiffFile, Approval, Paginated } from "../../../../lib/api/types";

export default function RunDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const run = useAsync<RunDetail>(() => api.get(`/v1/runs/${id}`), [id]);
  const diff = useAsync<{ files: DiffFile[]; patch?: string }>(() => api.get(`/v1/runs/${id}/diff`), [id]);
  const approvals = useAsync<Paginated<Approval>>(() => api.get("/v1/approvals?status=pending"), []);
  const [live, setLive] = useState(true);
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    if (run.data?.status === "awaiting_tier3_approval" || (run.data && !["merged", "pr_opened", "failed", "cancelled", "blocked", "not_reproduced", "tests_failed", "rejected"].includes(run.data.status))) {
      return openRunEvents(id, (e) => {
        if (e.event === "run_state" || e.event === "done") run.reload();
      }, setLive);
    }
  }, [id, run.data?.status]); // eslint-disable-line react-hooks/exhaustive-deps

  async function cancel() {
    setCancelling(true);
    try {
      await api.post(`/v1/runs/${id}/cancel`, undefined, crypto.randomUUID());
      toast.success("Run cancelled");
      setConfirmCancel(false);
      run.reload();
    } catch (e) {
      toastError(e, "Could not cancel run");
    } finally {
      setCancelling(false);
    }
  }

  if (run.loading) return <LoadingBlock />;
  if (run.error) return <ErrorState requestId={run.requestId} onRetry={run.reload} />;
  const r = run.data!;
  const report = r.report ?? {};
  const pending = approvals.data?.items.find((a) => a.run_id === id);
  const terminal = ["merged", "pr_opened", "failed", "cancelled", "blocked", "not_reproduced", "tests_failed", "rejected"].includes(r.status);

  return (
    <div className="space-y-5">
      <Link href="/runs" className="inline-flex items-center gap-1 text-sm text-muted hover:text-text"><ArrowLeft className="size-4" /> Runs</Link>
      <PageHeader
        title={r.issue_title || r.repository_full_name || `Run ${id.slice(0, 8)}`}
        description={r.repository_full_name}
        actions={
          <>
            {live ? <Badge variant="ok"><Radio className="size-3 animate-pulse" /> Live</Badge> : <Badge variant="muted">Live paused</Badge>}
            {!terminal ? <Button variant="danger" size="sm" onClick={() => setConfirmCancel(true)}><Ban /> Cancel</Button> : null}
          </>
        }
      />

      <div className="flex flex-wrap items-center gap-3 rounded-[var(--radius)] border border-border bg-panel p-4 text-sm">
        <StateBadge state={r.status} />
        <span className="flex items-center gap-1 text-muted">base <span className="font-mono text-text">{shortSha(r.base_commit_sha)}</span><CopyButton value={r.base_commit_sha ?? ""} label="" /></span>
        <span className="text-muted">branch <span className="font-mono text-text">{r.target_branch || "—"}</span></span>
        <span className="ml-auto tabular text-muted">cost {formatUsd(r.cost_usd)}</span>
        <span className="text-xs text-faint">{relativeTime(r.updated_at)}</span>
      </div>

      <Section title="Timeline"><RunTimeline state={r.status} /></Section>

      {pending && r.status === "awaiting_tier3_approval" ? (
        <ApprovalCard approval={pending} onDecided={run.reload} onInvalidated={() => { approvals.reload(); run.reload(); }} />
      ) : null}

      <div className="grid gap-5 lg:grid-cols-2">
        <Section title="Evidence"><Evidence evidence={report.evidence} /></Section>
        <Section title="Claims"><Claims claims={report.claims} /></Section>
      </div>

      <Section title="Diff" actions={report.patch?.diff_hash ? <CopyButton value={report.patch.diff_hash} label="diff hash" /> : undefined}>
        <DiffView files={diff.data?.files} patch={diff.data?.patch ?? report.patch?.diff} changedPaths={report.patch?.changed_paths} />
      </Section>

      <div className="grid gap-5 lg:grid-cols-2">
        <Section title="Tests">
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between"><dt className="text-muted">Baseline</dt><dd className="font-mono">{report.tests?.baseline || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-muted">Patched</dt><dd className="font-mono">{report.tests?.patched || "—"}</dd></div>
          </dl>
        </Section>
        <Section title="Report">
          <p className="whitespace-pre-wrap text-sm text-muted">{report.summary || report.root_cause || "No report yet."}</p>
          {report.pr?.url ? <a href={report.pr.url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-sm text-accent hover:underline">View pull request →</a> : null}
        </Section>
      </div>

      <Dialog open={confirmCancel} onOpenChange={setConfirmCancel}>
        <DialogContent>
          <DialogHeader><DialogTitle>Cancel this run?</DialogTitle><DialogDescription>This stops the investigation. It cannot be resumed.</DialogDescription></DialogHeader>
          <DialogFooter>
            <Button variant="ghost" onClick={() => setConfirmCancel(false)} disabled={cancelling}>Keep running</Button>
            <Button variant="danger" onClick={cancel} disabled={cancelling}>{cancelling ? "Cancelling…" : "Cancel run"}</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}