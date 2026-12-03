"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import {
  LayoutDashboard, FolderGit2, Bug, Activity, ShieldCheck, BarChart3, Settings as SettingsIcon,
  LogOut, ChevronsUpDown, Menu, X, Sparkles,
} from "lucide-react";
import { cn } from "../../lib/utils";
import { signOut } from "../../lib/auth-client";
import { Button } from "../ui/button";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from "../ui/dropdown-menu";
import type { Me } from "../../lib/api/types";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/repositories", label: "Repositories", icon: FolderGit2 },
  { href: "/defects", label: "Defects", icon: Bug },
  { href: "/runs", label: "Runs", icon: Activity },
  { href: "/approvals", label: "Approvals", icon: ShieldCheck, badge: true },
  { href: "/usage", label: "Usage", icon: BarChart3 },
  { href: "/settings", label: "Settings", icon: SettingsIcon },
];

export function Sidebar({ me, pending }: { me: Me | null; pending: number }) {
  const path = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  async function logout() {
    await signOut();
    router.push("/login");
    router.refresh();
  }

  return (
    <>
      {/* Mobile top bar */}
      <div className="flex items-center justify-between border-b border-border bg-panel px-4 py-3 lg:hidden">
        <span className="font-display font-bold">PatchPilot</span>
        <Button variant="ghost" size="icon" aria-label="Toggle navigation" onClick={() => setOpen((v) => !v)}>
          {open ? <X /> : <Menu />}
        </Button>
      </div>

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-border bg-panel transition-transform lg:static lg:translate-x-0",
          open ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <div className="flex h-16 items-center gap-2 px-5">
          <div className="grid size-8 place-items-center rounded-[var(--radius-sm)] bg-accent text-bg">
            <Sparkles className="size-4" />
          </div>
          <span className="font-display text-lg font-bold tracking-tight">PatchPilot</span>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-2" aria-label="Primary">
          {NAV.map((n) => {
            const active = path?.startsWith(n.href);
            const Icon = n.icon;
            return (
              <Link
                key={n.href}
                href={n.href}
                onClick={() => setOpen(false)}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "group flex items-center gap-3 rounded-[var(--radius-sm)] px-3 py-2 text-sm transition-colors",
                  active ? "bg-panel-2 text-text" : "text-muted hover:bg-panel-2 hover:text-text",
                )}
              >
                <Icon className={cn("size-4", active ? "text-accent" : "text-faint group-hover:text-muted")} />
                <span className="flex-1">{n.label}</span>
                {n.badge && pending > 0 ? (
                  <span className="rounded-full bg-accent px-1.5 py-0.5 text-[10px] font-bold text-bg tabular">{pending}</span>
                ) : null}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-border p-3">
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button className="flex w-full items-center gap-3 rounded-[var(--radius-sm)] px-2 py-2 text-left transition-colors hover:bg-panel-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent">
                <div className="grid size-8 shrink-0 place-items-center rounded-full bg-panel-2 text-xs font-semibold text-accent">
                  {(me?.user?.name || me?.user?.email || "U").slice(0, 1).toUpperCase()}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">{me?.user?.name || me?.user?.email || "Account"}</p>
                  <p className="truncate text-xs text-muted">role · {me?.role ?? "—"}</p>
                </div>
                <ChevronsUpDown className="size-4 text-faint" />
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start" className="w-56">
              <DropdownMenuLabel>tenant · {me?.tenant?.name || me?.tenant?.id?.slice(0, 8) || "—"}</DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={logout}>
                <LogOut /> Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </aside>
    </>
  );
}