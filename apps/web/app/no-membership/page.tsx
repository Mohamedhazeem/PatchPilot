"use client";
import { useRouter } from "next/navigation";
import { UserX, LogOut } from "lucide-react";
import { signOut } from "../../lib/auth-client";
import { Button } from "../../components/ui/button";

export default function NoMembership() {
  const router = useRouter();
  async function logout() {
    await signOut();
    router.push("/login");
    router.refresh();
  }
  return (
    <div className="relative grid min-h-screen place-items-center overflow-hidden bg-bg px-4">
      <div className="bg-grid pointer-events-none absolute inset-0 opacity-30" aria-hidden />
      <div className="relative w-full max-w-md rounded-[var(--radius-lg)] border border-border bg-panel p-8 text-center">
        <div className="mx-auto mb-4 grid size-12 place-items-center rounded-full bg-panel-2 text-faint">
          <UserX className="size-6" />
        </div>
        <h1 className="font-display text-xl font-semibold">No tenant membership</h1>
        <p className="mt-2 text-sm text-muted">
          You’re signed in, but your account isn’t a member of any PatchPilot tenant yet. Ask your tenant
          administrator to add you, then refresh this page.
        </p>
        <Button variant="secondary" onClick={logout} className="mt-6">
          <LogOut /> Sign out
        </Button>
      </div>
    </div>
  );
}