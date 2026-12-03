"use client";
import { useState } from "react";
import { FolderGit2, Plus, ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import { api, newIdempotencyKey } from "../../../lib/api/client";
import { useAsync } from "../../../lib/use-async";
import { toastError } from "../../../lib/toast";
import { PageHeader } from "../../../components/app/page-header";
import { EmptyState } from "../../../components/app/empty-state";
import { ErrorState } from "../../../components/app/error-state";
import { LoadingRows } from "../../../components/app/loading";
import { Button } from "../../../components/ui/button";
import { Badge } from "../../../components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "../../../components/ui/table";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "../../../components/ui/dialog";
import { Input } from "../../../components/ui/input";
import { Label } from "../../../components/ui/label";
import type { Repository } from "../../../lib/api/types";

export default function Repositories() {
  const { data, loading, error, requestId, reload } = useAsync<{ items: Repository[] }>(() => api.get("/v1/repositories"), []);
  const [open, setOpen] = useState(false);
  const [fullName, setFullName] = useState("");
  const [installId, setInstallId] = useState("");
  const [branch, setBranch] = useState("main");
  const [busy, setBusy] = useState(false);

  async function connect(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post("/v1/repositories", {
        provider: "github",
        external_account_id: installId,
        provider_repo_id: 0,
        full_name: fullName,
        default_branch: branch || "main",
        installation_id: installId,
      }, newIdempotencyKey());
      toast.success("Repository connected");
      setOpen(false);
      setFullName("");
      setInstallId("");
      reload();
    } catch (err) {
      toastError(err, "Could not connect repository");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Repositories"
        description="Only repositories your tenant has connected and been granted access to are indexed."
        actions={
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button><Plus /> Connect repository</Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Connect a repository</DialogTitle>
                <DialogDescription>Register an authorized GitHub installation repository.</DialogDescription>
              </DialogHeader>
              <form onSubmit={connect} className="space-y-4">
                <div className="space-y-1.5">
                  <Label htmlFor="full_name">Full name</Label>
                  <Input id="full_name" required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="acme/patchpilot" />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="install">Installation ID</Label>
                  <Input id="install" required value={installId} onChange={(e) => setInstallId(e.target.value)} placeholder="12345678" />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="branch">Default branch</Label>
                  <Input id="branch" value={branch} onChange={(e) => setBranch(e.target.value)} placeholder="main" />
                </div>
                <DialogFooter>
                  <Button type="button" variant="ghost" onClick={() => setOpen(false)}>Cancel</Button>
                  <Button type="submit" disabled={busy}>{busy ? "Connecting…" : "Connect"}</Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        }
      />

      {loading ? <LoadingRows rows={4} /> : error ? <ErrorState requestId={requestId} onRetry={reload} /> : !data?.items.length ? (
        <EmptyState icon={<FolderGit2 />} title="No repositories connected" description="Connect a repository to let PatchPilot investigate issues." action={<Button onClick={() => setOpen(true)}><Plus /> Connect repository</Button>} />
      ) : (
        <div className="rounded-[var(--radius)] border border-border bg-panel">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Repository</TableHead>
                <TableHead>Branch</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((r) => (
                <TableRow key={r.id}>
                  <TableCell className="font-medium">{r.full_name}</TableCell>
                  <TableCell className="font-mono text-xs text-muted">{r.default_branch || "—"}</TableCell>
                  <TableCell>
                    {r.status === "revoked" ? (
                      <Badge variant="danger"><ShieldAlert className="size-3" /> Revoked</Badge>
                    ) : (
                      <Badge variant="ok">Active</Badge>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}