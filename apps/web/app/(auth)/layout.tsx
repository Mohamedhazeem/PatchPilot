import Link from "next/link";
import { Sparkles } from "lucide-react";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="relative grid min-h-screen place-items-center overflow-hidden bg-bg px-4 py-10">
      <div className="bg-grid pointer-events-none absolute inset-0 opacity-40" aria-hidden />
      <div className="relative w-full max-w-md">
        <Link href="/" className="mb-8 flex items-center justify-center gap-2">
          <div className="grid size-9 place-items-center rounded-[var(--radius-sm)] bg-accent text-bg">
            <Sparkles className="size-5" />
          </div>
          <span className="font-display text-xl font-bold tracking-tight">PatchPilot</span>
        </Link>
        <div className="rounded-[var(--radius-lg)] border border-border bg-panel/90 p-8 shadow-2xl backdrop-blur">
          {children}
        </div>
      </div>
    </div>
  );
}