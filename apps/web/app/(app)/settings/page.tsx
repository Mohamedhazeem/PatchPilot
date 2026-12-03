"use client";
import { Bell, BookOpen, Building2, Plug, Sparkles } from "lucide-react";
import { api } from "../../../lib/api/client";
import { useAsync } from "../../../lib/use-async";
import { PageHeader } from "../../../components/app/page-header";
import { Section } from "../../../components/app/section";
import { ErrorState } from "../../../components/app/error-state";
import { LoadingBlock } from "../../../components/app/loading";
import { Badge } from "../../../components/ui/badge";
import { Button } from "../../../components/ui/button";
import { Label } from "../../../components/ui/label";
import type { Me } from "../../../lib/api/types";

const DOCS = [
  { href: "https://github.com", label: "Architecture" },
  { href: "https://github.com", label: "Security & tenancy" },
  { href: "https://github.com", label: "Runbook" },
];

export default function Settings() {
  const { data, loading, error, requestId, reload } = useAsync<Me>(() => api.get("/v1/me"), []);
  if (loading) return <LoadingBlock />;
  if (error) return <ErrorState requestId={requestId} onRetry={reload} />;
  const me = data!;
  const demo = process.env.NEXT_PUBLIC_DEMO_MODE === "1";

  return (
    <div className="space-y-6">
      <PageHeader title="Settings" description="Tenant, connection status, and preferences." />

      {demo ? (
        <div className="flex items-center gap-2 rounded-[var(--radius)] border border-accent/30 bg-accent-soft px-4 py-3 text-sm text-accent">
          <Sparkles className="size-4" /> Demo mode is on — seeded data, real auth.
        </div>
      ) : null}

      <div className="grid gap-5 lg:grid-cols-2">
        <Section title="Tenant">
          <dl className="space-y-3 text-sm">
            <div className="flex items-center justify-between"><dt className="flex items-center gap-2 text-muted"><Building2 className="size-4" /> Name</dt><dd>{me.tenant?.name || me.tenant?.id?.slice(0, 8) || "—"}</dd></div>
            <div className="flex items-center justify-between"><dt className="text-muted">Role</dt><dd><Badge variant="accent">{me.role}</Badge></dd></div>
            <div className="flex items-center justify-between"><dt className="text-muted">Repositories</dt><dd className="tabular">{me.permitted_repositories?.length ?? 0}</dd></div>
          </dl>
        </Section>

        <Section title="Connection">
          <div className="flex items-center justify-between text-sm">
            <span className="flex items-center gap-2 text-muted"><Plug className="size-4" /> API</span>
            <Badge variant="ok">Connected</Badge>
          </div>
          <p className="mt-3 text-xs text-faint">Requests are proxied to the FastAPI backend over the internal network. No CORS, no tokens in the browser beyond the session cookie.</p>
        </Section>

        <Section title="Notifications" description="Email delivery is not enabled in this environment.">
          <div className="space-y-3">
            {["Pending approvals", "Run completed", "Weekly digest"].map((n) => (
              <div key={n} className="flex items-center justify-between">
                <Label className="flex items-center gap-2 font-normal text-muted"><Bell className="size-4" /> {n}</Label>
                <Button size="sm" variant="secondary" disabled>Soon</Button>
              </div>
            ))}
          </div>
        </Section>

        <Section title="Documentation">
          <ul className="space-y-2 text-sm">
            {DOCS.map((d) => (
              <li key={d.label}><a href={d.href} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 text-accent hover:underline"><BookOpen className="size-4" /> {d.label}</a></li>
            ))}
          </ul>
        </Section>
      </div>
    </div>
  );
}