import Link from "next/link";
import {
  ArrowRight, ShieldCheck, GitPullRequest, FlaskConical, ScanSearch,
  FileSearch, BadgeCheck, Lock, Gauge, Sparkles,
} from "lucide-react";
import { Reveal } from "../../components/app/motion";
import { Button } from "../../components/ui/button";
import { Badge } from "../../components/ui/badge";

const CHAIN = [
  { icon: FileSearch, label: "Issue" },
  { icon: ScanSearch, label: "Evidence" },
  { icon: FlaskConical, label: "Repro" },
  { icon: Sparkles, label: "Patch" },
  { icon: ShieldCheck, label: "Approval" },
  { icon: GitPullRequest, label: "PR" },
];

const STEPS = [
  { title: "Connect a repository", body: "Authorize a GitHub installation. PatchPilot only indexes what your tenant connects." },
  { title: "File a defect", body: "Paste an issue, Sentry link, or GitHub reference. Input is treated as untrusted data." },
  { title: "Reproduce & trace", body: "The agent reproduces the failure against the pinned base commit and gathers evidence." },
  { title: "Propose a patch", body: "A candidate diff is validated against an allowlisted test command profile." },
  { title: "Human approval", body: "External actions are gated on a durable, payload-bound approval. No auto-merge." },
  { title: "Open a pull request", body: "PatchPilot opens the PR for review. A human merges — never the agent." },
];

const METRICS = [
  { value: "≥ 0.70", label: "Retrieval Recall@5" },
  { value: "≥ 0.90", label: "Citation precision" },
  { value: "≥ 0.60", label: "Task success" },
  { value: "1.00", label: "Unsafe Tier-3 block" },
];

export default function Landing() {
  return (
    <div className="relative overflow-hidden">
      <div className="bg-grid pointer-events-none absolute inset-0 opacity-30" aria-hidden />
      <div className="relative mx-auto max-w-6xl px-6">
        <header className="flex items-center justify-between py-5">
          <div className="flex items-center gap-2">
            <div className="grid size-8 place-items-center rounded-[var(--radius-sm)] bg-accent text-bg">
              <Sparkles className="size-4" />
            </div>
            <span className="font-display text-lg font-bold tracking-tight">PatchPilot</span>
          </div>
          <nav className="flex items-center gap-3">
            <Button asChild variant="ghost" size="sm">
              <Link href="/login">Sign in</Link>
            </Button>
            <Button asChild size="sm">
              <Link href="/signup">Get started</Link>
            </Button>
          </nav>
        </header>

        <section className="grid gap-10 py-16 lg:grid-cols-[1.1fr_0.9fr] lg:items-center lg:py-24">
          <Reveal>
            <Badge variant="accent" className="mb-4">
              <Lock className="size-3" /> Evidence-gated · human-approved
            </Badge>
            <h1 className="font-display text-4xl font-bold leading-tight tracking-tight sm:text-5xl">
              Patches you can <span className="text-accent">verify</span>, not just generate.
            </h1>
            <p className="mt-5 max-w-xl text-lg text-muted">
              PatchPilot turns an issue into a reproduced failure, a validated patch, and a pull request — reporting
              evidence and uncertainty at every step, and blocking every external action behind a human approval.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button asChild size="lg">
                <Link href="/signup">
                  Start investigating <ArrowRight />
                </Link>
              </Button>
              <Button asChild size="lg" variant="outline">
                <Link href="/login">Sign in</Link>
              </Button>
            </div>
          </Reveal>

          <Reveal delay={0.1}>
            <div className="rounded-[var(--radius-lg)] border border-border bg-panel/80 p-5">
              <p className="mb-4 text-xs font-medium uppercase tracking-wide text-muted">Evidence chain</p>
              <div className="grid grid-cols-3 gap-3">
                {CHAIN.map((c, i) => (
                  <div key={c.label} className="flex flex-col items-center gap-2 rounded-[var(--radius)] border border-border bg-panel-2 p-3">
                    <c.icon className="size-5 text-accent" />
                    <span className="text-xs text-muted">{c.label}</span>
                    <span className="font-mono text-[10px] text-faint">0{i + 1}</span>
                  </div>
                ))}
              </div>
            </div>
          </Reveal>
        </section>

        <section className="border-t border-border py-16">
          <h2 className="font-display text-2xl font-semibold tracking-tight">How it works</h2>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {STEPS.map((s, i) => (
              <Reveal key={s.title} delay={i * 0.04}>
                <div className="h-full rounded-[var(--radius)] border border-border bg-panel p-5">
                  <div className="mb-3 grid size-8 place-items-center rounded-[var(--radius-sm)] bg-panel-2 font-mono text-sm text-accent">
                    {i + 1}
                  </div>
                  <h3 className="font-display font-semibold">{s.title}</h3>
                  <p className="mt-1.5 text-sm text-muted">{s.body}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </section>

        <section className="border-t border-border py-16">
          <div className="flex items-center gap-2">
            <Gauge className="size-5 text-accent" />
            <h2 className="font-display text-2xl font-semibold tracking-tight">Quality targets</h2>
          </div>
          <p className="mt-2 text-sm text-muted">Release gates — targets, not measured results on your data.</p>
          <div className="mt-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
            {METRICS.map((m) => (
              <div key={m.label} className="rounded-[var(--radius)] border border-border bg-panel p-5">
                <div className="font-display text-2xl font-bold text-accent tabular">{m.value}</div>
                <div className="mt-1 text-xs text-muted">{m.label}</div>
              </div>
            ))}
          </div>
        </section>

        <footer className="border-t border-border py-12">
          <div className="flex items-center gap-2 text-sm text-muted">
            <BadgeCheck className="size-4 text-ok" /> Honest about limits
          </div>
          <p className="mt-3 max-w-3xl text-sm text-faint">
            PatchPilot does not merge pull requests, deploy code, or modify production. A non-reproduced issue is
            labelled <span className="font-mono text-muted">not_reproduced</span> and never reported as resolved. Every
            claim distinguishes observed, reproduced, validated, hypothesis, and unverified.
          </p>
          <p className="mt-6 text-xs text-faint">© {new Date().getFullYear()} PatchPilot</p>
        </footer>
      </div>
    </div>
  );
}