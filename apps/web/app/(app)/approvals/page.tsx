"use client";
import { ShieldCheck } from "lucide-react";
import { api } from "../../../lib/api/client";
import { useAsync } from "../../../lib/use-async";
import { PageHeader } from "../../../components/app/page-header";
import { EmptyState } from "../../../components/app/empty-state";
import { ErrorState } from "../../../components/app/error-state";
import { LoadingRows } from "../../../components/app/loading";
import { ApprovalCard } from "../../../components/app/approval-card";
import type { Approval, Paginated } from "../../../lib/api/types";

export default function Approvals() {
  const { data, loading, error, requestId, reload } = useAsync<Paginated<Approval>>(() => api.get("/v1/approvals?status=pending"), []);

  return (
    <div className="space-y-6">
      <PageHeader title="Approvals" description="External actions are gated here. No bulk approve, no auto-approve." />
      {loading ? <LoadingRows rows={3} /> : error ? <ErrorState requestId={requestId} onRetry={reload} /> : !data?.items.length ? (
        <EmptyState icon={<ShieldCheck />} title="Inbox zero" description="No pending approvals. New Tier-3 actions will appear here." />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {data.items.map((a) => (
            <ApprovalCard key={a.id} approval={a} onDecided={reload} onInvalidated={reload} />
          ))}
        </div>
      )}
    </div>
  );
}