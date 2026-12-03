"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Check, Loader2, X } from "lucide-react";
import { signUp } from "../../../lib/auth-client";
import { checkPassword } from "../../../lib/password";
import { Button } from "../../../components/ui/button";
import { Input } from "../../../components/ui/input";
import { Label } from "../../../components/ui/label";

export default function SignupPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const pw = useMemo(() => checkPassword(password), [password]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!pw.ok) {
      setError(`Password needs ${pw.errors.join(", ").toLowerCase()}.`);
      return;
    }
    setBusy(true);
    try {
      const res = await signUp.email({ name, email, password });
      if (res.error) {
        setError("Could not create account. It may already exist.");
        return;
      }
      router.push("/dashboard");
      router.refresh();
    } catch {
      setError("Could not create account.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1 className="font-display text-2xl font-semibold tracking-tight">Create your account</h1>
      <p className="mt-1 text-sm text-muted">Use 12+ characters with a symbol.</p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        <div className="space-y-1.5">
          <Label htmlFor="name">Name</Label>
          <Input id="name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="Ada Lovelace" autoComplete="name" />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="email">Email</Label>
          <Input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@company.com" autoComplete="email" />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="password">Password</Label>
          <Input id="password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••••••" autoComplete="new-password" aria-describedby="pw-rules" />
          <ul id="pw-rules" className="mt-1 grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
            {[
              ["12+ characters", password.length >= 12],
              ["Uppercase", /[A-Z]/.test(password)],
              ["Lowercase", /[a-z]/.test(password)],
              ["Number", /[0-9]/.test(password)],
              ["Symbol", /[^A-Za-z0-9]/.test(password)],
            ].map(([label, ok]) => (
              <li key={String(label)} className={ok ? "text-ok" : "text-faint"}>
                {ok ? <Check className="mr-1 inline size-3" /> : <X className="mr-1 inline size-3" />}
                {label}
              </li>
            ))}
          </ul>
        </div>
        {error ? (
          <p className="text-sm text-danger" role="alert">
            {error}
          </p>
        ) : null}
        <Button type="submit" className="w-full" disabled={busy || !pw.ok}>
          {busy ? <Loader2 className="animate-spin" /> : null}
          Create account
        </Button>
      </form>
      <p className="mt-6 text-center text-sm text-muted">
        Already have an account?{" "}
        <Link href="/login" className="text-accent hover:underline">
          Sign in
        </Link>
      </p>
    </div>
  );
}