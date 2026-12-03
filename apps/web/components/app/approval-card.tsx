"use client";
import { useState } from "react";
import { Check, MessageSquare, X, ShieldCheck, Clock } from "lucide-react";
import { toast } from "sonner";
import { api } from "../../lib/api/client";
import { ApiClientError } from "../../lib/api/client";
import { toastError } from "../../lib/toast";
import { formatUsd, shortSha, countdown } from "../../lib/format";
import { Badge } from "../ui/badge";
import { Button } from "../ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "../ui/dialog";
import type { Approval } from "../../lib/api/types";

type Decision = "approve" | "request_changes" | "reject";

export function ApprovalCard({
  approval,
  onDecided,
  onInvalidated,
}: {
  approval: Approval;
  onDecided?: () => void;
  onInvalidated?: () => void;
}) {
  const [confirm, setConfirm] = useState<Decision | null>(null);
  const [busy, setBusy] = useState(false);
  const [invalidated, setInvalidated] = useState(false);

  async function decide(decision: Decision) {
    setBusy(true);
    try {
      await api.post(`/v1/approvals/${approval.id}/decision`, { decision }, crypto.randomUUID());
      toast.success(decision === "approve" ? "Approved" : decision === "reject" ? "Rejected" : "Changes requested");
      setConfirm(null);
      onDecided?.();
    } catch (e) {
      if (e instanceof ApiClientError && e.status === 409) {
        setInvalidated(true);
        setConfirm(null);
        toast.info("Approval no longer valid — refreshed");
        onInvalidated?.();
      } else {
        toastError(e, "Could not record decision");
      }
    } finally {
      setBusy(false);
    }
  }

  if (invalidated) {
    return (
      <div className="rounded-[var(--radius)] border border-warn/30 bg-warn/10 p-4 text-sm text-warn">
        This approval is no longer valid — the run changed. It has been refreshed.
      </div>
    );
  }

  const labels: Record<Decision, string> = { approve: "Approve", request_changes: "Request changes", reject: "Reject" };

  return (
    <div className="rounded-[var(--radius)] border border-accent/30 bg-accent-soft/40 p-5">
      <div className="flex items-center gap-2">
        <ShieldCheck className="size-5 text-accent" />
        <h3 className="font-display font-semibold">Tier-3 approval required</h3>
        <Badge variant="accent" className="ml-auto"><Clock className="size-3" /> {countdown(approval.expires_at)}</Badge>
      </div>
      <dl className="mt-4 grid grid-cols-2 gap-3 text-sm sm:grid-cols-3">
        <div><dt className="text-xs text-muted">Repository</dt><dd className="truncate">{approval.repository_full_name || "—"}</dd></div>
        <div><dt className="text-xs text-muted">Base SHA</dt><dd className="font-mono">{shortSha(approval.base_commit_sha)}</dd></div>
        <div><dt className="text-xs text-muted">Diff hash</dt><dd className="font-mono">{shortSha(approval.diff_hash, 12)}</dd></div>
        <div><dt className="text-xs text-muted">Files</dt><dd>{approval.files_count ?? approval.changed_paths?.length ?? "—"}</dd></div>
        <div><dt className="text-xs text-muted">Path policy</dt><dd>{approval.path_policy || "within_scope"}</dd></div>
        <div><dt className="text-xs text-muted">Est. cost</dt><dd className="tabular">{formatUsd(approval.cost_estimate_usd)} / {formatUsd(approval.cost_cap_usd ?? 5)}</dd></div>
      </dl>
      <div className="mt-5 flex flex-wrap gap-2">
        <Button size="sm" onClick={() => setConfirm("approve")}><Check /> Approve</Button>
        <Button size="sm" variant="secondary" onClick={() => setConfirm("request_changes")}><MessageSquare /> Request changes</Button>
        <Button size="sm" variant="danger" onClick={() => setConfirm("reject")}><X /> Reject</Button>
      </div>

      <Dialog open={confirm !== null} onOpenChange={(o) => !o && setConfirm(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{confirm ? labels[confirm] : ""}</DialogTitle>
            <DialogDescription>
              This records an immutable, payload-bound decision for this run. It cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="ghost" onClick={() => setConfirm(null)} disabled={busy}>Cancel</Button>
            <Button variant={confirm === "reject" ? "danger" : "default"} disabled={busy} onClick={() => confirm && decide(confirm)}>
              {busy ? "Recording…" : confirm ? labels[confirm] : ""}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}