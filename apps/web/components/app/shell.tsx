"use client";
import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { Sidebar } from "./sidebar";
import { api } from "../../lib/api/client";
import type { Me, Approval } from "../../lib/api/types";

export function Shell({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [pending, setPending] = useState(0);
  const demo = process.env.NEXT_PUBLIC_DEMO_MODE === "1";

  useEffect(() => {
    let alive = true;
    api
      .get<Me>("/v1/me")
      .then((m) => alive && setMe(m))
      .catch(() => undefined);
    api
      .get<{ items: Approval[] }>("/v1/approvals?status=pending")
      .then((r) => alive && setPending(r.items?.length ?? 0))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, []);

  return (
    <div className="flex min-h-screen bg-bg text-text">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:bg-accent focus:px-4 focus:py-2 focus:text-bg"
      >
        Skip to content
      </a>
      <Sidebar me={me} pending={pending} />
      <div className="flex min-w-0 flex-1 flex-col">
        {demo ? (
          <div className="flex items-center gap-2 border-b border-accent/30 bg-accent-soft px-4 py-2 text-xs text-accent">
            <Sparkles className="size-3.5" />
            Demo mode — you’re exploring a seeded tenant with real auth and data.
          </div>
        ) : null}
        <main id="main" className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {children}
        </main>
      </div>
      <div aria-live="polite" className="sr-only" />
    </div>
  );
}