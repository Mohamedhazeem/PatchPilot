"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import { Activity, Search } from "lucide-react";
import { api } from "../../../lib/api/client";
import { useAsync } from "../../../lib/use-async";
import { formatUsd, relativeTime, shortSha } from "../../../lib/format";
import { meta } from "../../../lib/run-state";
import { PageHeader } from "../../../components/app/page-header";
import { EmptyState } from "../../../components/app/empty-state";
import { ErrorState } from "../../../components/app/error-state";
import { LoadingRows } from "../../../components/app/loading";
import { StateBadge } from "../../../components/app/state-badge";
import { Button } from "../../../components/ui/button";
import { Input } from "../../../components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "../../../components/ui/table";
import { Tabs, TabsList, TabsTrigger } from "../../../components/ui/tabs";
import type { RunListPage, RunSummary } from "../../../lib/api/types";

const GROUPS = [
  { key: "all", label: "All" },
  { key: "active", label: "Active" },
  { key: "awaiting", label: "Awaiting approval" },
  { key: "terminal", label: "Terminal" },
];

export default function Runs() {
  const [group, setGroup] = useState("all");
  const [query, setQuery] = useState("");
  const [cursor, setCursor] = useState<string | null>(null);
  const [items, setItems] = useState<RunSummary[]>([]);
  const [loadingMore, setLoadingMore] = useState(false);
  const first = useAsync<RunListPage>(() => api.get("/v1/runs?limit=20"), []);

  const filtered = useMemo(() => {
    let out = first.data?.items ?? [];
    if (group !== "all") out = out.filter((r) => meta(r.status).group === group);
    if (query.trim()) {
      const q = query.toLowerCase();
      out = out.filter((r) => `${r.issue_title ?? ""} ${r.repository_full_name ?? ""} ${r.base_commit_sha ?? ""}`.toLowerCase().includes(q));
    }
    return out;
  }, [first.data, group, query]);

  async function loadMore() {
    if (!first.data?.next_cursor) return;
    setLoadingMore(true);
    try {
      const next = await api.get<RunListPage>(`/v1/runs?limit=20&cursor=${encodeURIComponent(first.data.next_cursor)}`);
      setItems((prev) => [...prev, ...next.items]);
      setCursor(next.next_cursor);
    } finally {
      setLoadingMore(false);
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader title="Runs" description="Every investigation, filterable by state group." />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <Tabs value={group} onValueChange={setGroup}>
          <TabsList>
            {GROUPS.map((g) => <TabsTrigger key={g.key} value={g.key}>{g.label}</TabsTrigger>)}
          </TabsList>
        </Tabs>
        <div className="relative sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-faint" />
          <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search repo, defect, SHA…" className="pl-9" aria-label="Search runs" />
        </div>
      </div>

      {first.loading ? <LoadingRows rows={6} /> : first.error ? <ErrorState requestId={first.requestId} onRetry={first.reload} /> : !filtered.length ? (
        <EmptyState icon={<Activity />} title="No runs match" description="Try a different filter or search term." />
      ) : (
        <div className="rounded-[var(--radius)] border border-border bg-panel">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>State</TableHead><TableHead>Repository</TableHead><TableHead>Defect</TableHead>
                <TableHead>Base SHA</TableHead><TableHead className="text-right">Cost</TableHead><TableHead>Updated</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtered.map((r) => (
                <TableRow key={r.id} className="cursor-pointer">
                  <TableCell><Link href={`/runs/${r.id}`}><StateBadge state={r.status} /></Link></TableCell>
                  <TableCell className="text-sm">{r.repository_full_name || "—"}</TableCell>
                  <TableCell className="max-w-[16rem] truncate text-sm text-muted">{r.issue_title || "—"}</TableCell>
                  <TableCell className="font-mono text-xs text-muted">{shortSha(r.base_commit_sha)}</TableCell>
                  <TableCell className="text-right tabular">{formatUsd(r.cost_usd)}</TableCell>
                  <TableCell className="text-xs text-muted">{relativeTime(r.updated_at)}</TableCell>
                </TableRow>
              ))}
              {items.map((r) => (
                <TableRow key={r.id}>
                  <TableCell><Link href={`/runs/${r.id}`}><StateBadge state={r.status} /></Link></TableCell>
                  <TableCell className="text-sm">{r.repository_full_name || "—"}</TableCell>
                  <TableCell className="max-w-[16rem] truncate text-sm text-muted">{r.issue_title || "—"}</TableCell>
                  <TableCell className="font-mono text-xs text-muted">{shortSha(r.base_commit_sha)}</TableCell>
                  <TableCell className="text-right tabular">{formatUsd(r.cost_usd)}</TableCell>
                  <TableCell className="text-xs text-muted">{relativeTime(r.updated_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          {(first.data?.next_cursor || cursor) && (
            <div className="flex justify-center border-t border-border p-3">
              <Button variant="secondary" size="sm" onClick={loadMore} disabled={loadingMore}>{loadingMore ? "Loading…" : "Load more"}</Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}