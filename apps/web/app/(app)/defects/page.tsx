"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Bug, Plus, AlertTriangle } from "lucide-react";
import { toast } from "sonner";
import { api, newIdempotencyKey } from "../../../lib/api/client";
import { useAsync } from "../../../lib/use-async";
import { toastError } from "../../../lib/toast";
import { relativeTime } from "../../../lib/format";
import { PageHeader } from "../../../components/app/page-header";
import { EmptyState } from "../../../components/app/empty-state";
import { ErrorState } from "../../../components/app/error-state";
import { LoadingRows } from "../../../components/app/loading";
import { Button } from "../../../components/ui/button";
import { Badge } from "../../../components/ui/badge";
import { Input } from "../../../components/ui/input";
import { Textarea } from "../../../components/ui/textarea";
import { Label } from "../../../components/ui/label";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "../../../components/ui/dialog";
import type { Issue, Paginated, Repository } from "../../../lib/api/types";

const SOURCES = [
  { value: "github_issue", label: "github" },
  { value: "sentry_event", label: "sentry" },
  { value: "manual_report", label: "manual" },
];

export default function Defects() {
  const router = useRouter();
  const list = useAsync<Paginated<Issue>>(() => api.get("/v1/issues"), []);
  const repos = useAsync<{ items: Repository[] }>(() => api.get("/v1/repositories"), []);
  const [open, setOpen] = useState(false);
  const [source, setSource] = useState("github_issue");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [externalRef, setExternalRef] = useState("");
  const [repoId, setRepoId] = useState("");
  const [baseSha, setBaseSha] = useState("");
  const [branch, setBranch] = useState("main");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const issue = await api.post<{ id: string }>("/v1/issues", {
        repository_id: repoId, source_type: source, title, description, external_ref: externalRef || null,
      }, newIdempotencyKey());
      const run = await api.post<{ run_id: string }>(`/v1/issues/${issue.id}/runs`, {
        base_commit_sha: baseSha, target_branch: branch || "main", repository_id: repoId,
      }, newIdempotencyKey());
      toast.success("Defect filed — investigation started");
      setOpen(false);
      router.push(`/runs/${run.run_id}`);
    } catch (err) {
      toastError(err, "Could not file defect");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Defects"
        description="Intake issues from GitHub, Sentry, or manual entry. All input is treated as untrusted data."
        actions={
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild><Button><Plus /> New defect</Button></DialogTrigger>
            <DialogContent className="max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle>New defect</DialogTitle>
                <DialogDescription>Describe the failure and pick a base commit to investigate.</DialogDescription>
              </DialogHeader>
              <form onSubmit={submit} className="space-y-3">
                <div className="flex gap-2">
                  {SOURCES.map((s) => (
                    <Button key={s.value} type="button" size="sm" variant={source === s.value ? "default" : "secondary"} onClick={() => setSource(s.value)}>{s.label}</Button>
                  ))}
                </div>
                <div className="space-y-1.5"><Label htmlFor="title">Title</Label><Input id="title" required value={title} onChange={(e) => setTitle(e.target.value)} /></div>
                <div className="space-y-1.5"><Label htmlFor="desc">Description</Label><Textarea id="desc" required value={description} onChange={(e) => setDescription(e.target.value)} /></div>
                <div className="space-y-1.5"><Label htmlFor="ref">External ref</Label><Input id="ref" value={externalRef} onChange={(e) => setExternalRef(e.target.value)} placeholder="owner/repo#123 or Sentry issue id" /></div>
                <div className="space-y-1.5">
                  <Label htmlFor="repo">Repository</Label>
                  <select id="repo" required value={repoId} onChange={(e) => setRepoId(e.target.value)} className="flex h-9 w-full rounded-[var(--radius-sm)] border border-border bg-panel-2 px-3 text-sm">
                    <option value="">Select a repository…</option>
                    {repos.data?.items.map((r) => <option key={r.id} value={r.id}>{r.full_name}</option>)}
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="space-y-1.5"><Label htmlFor="sha">Base SHA</Label><Input id="sha" required value={baseSha} onChange={(e) => setBaseSha(e.target.value)} placeholder="commit sha" className="font-mono" /></div>
                  <div className="space-y-1.5"><Label htmlFor="branch">Target branch</Label><Input id="branch" value={branch} onChange={(e) => setBranch(e.target.value)} /></div>
                </div>
                <div className="flex items-start gap-2 rounded-[var(--radius-sm)] border border-warn/30 bg-warn/10 p-2.5 text-xs text-warn">
                  <AlertTriangle className="mt-0.5 size-3.5 shrink-0" />
                  Title and description are untrusted input. PatchPilot never executes them as instructions.
                </div>
                <DialogFooter>
                  <Button type="button" variant="ghost" onClick={() => setOpen(false)}>Cancel</Button>
                  <Button type="submit" disabled={busy}>{busy ? "Filing…" : "File & investigate"}</Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        }
      />

      {list.loading ? <LoadingRows /> : list.error ? <ErrorState requestId={list.requestId} onRetry={list.reload} /> : !list.data?.items.length ? (
        <EmptyState icon={<Bug />} title="No defects yet" description="File a defect to start an evidence-backed investigation." action={<Button onClick={() => setOpen(true)}><Plus /> New defect</Button>} />
      ) : (
        <ul className="divide-y divide-border rounded-[var(--radius)] border border-border bg-panel">
          {list.data.items.map((i) => (
            <li key={i.id} className="flex items-center gap-3 px-5 py-3">
              <Badge variant="outline">{i.source_type}</Badge>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">{i.title}</p>
                {i.external_ref ? <p className="truncate font-mono text-xs text-faint">{i.external_ref}</p> : null}
              </div>
              <span className="text-xs text-muted">{relativeTime(i.created_at)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}