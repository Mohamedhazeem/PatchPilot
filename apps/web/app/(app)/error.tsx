"use client";
import { useEffect } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { Button } from "../../components/ui/button";

export default function AppError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);
  return (
    <div className="grid min-h-[60vh] place-items-center">
      <div className="max-w-md text-center">
        <AlertTriangle className="mx-auto size-8 text-danger" />
        <h1 className="mt-3 font-display text-xl font-semibold">Something went wrong</h1>
        <p className="mt-2 text-sm text-muted">An unexpected error occurred in this view.</p>
        {error.digest ? <p className="mt-1 font-mono text-xs text-faint">ref {error.digest.slice(0, 8)}</p> : null}
        <Button variant="secondary" onClick={reset} className="mt-5"><RefreshCw /> Try again</Button>
      </div>
    </div>
  );
}