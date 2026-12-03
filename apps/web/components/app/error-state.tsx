"use client";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { Button } from "../ui/button";
import { cn } from "../../lib/utils";

export function ErrorState({
  message,
  requestId,
  onRetry,
  className,
}: {
  message?: string;
  requestId?: string | null;
  onRetry?: () => void;
  className?: string;
}) {
  return (
    <div className={cn("flex flex-col items-center justify-center gap-3 rounded-[var(--radius)] border border-danger/30 bg-danger-soft/40 px-6 py-14 text-center", className)}>
      <AlertTriangle className="size-8 text-danger" />
      <h3 className="font-display text-lg font-semibold">Couldn’t load this view</h3>
      <p className="max-w-md text-sm text-muted">{message || "The API request failed. Please try again."}</p>
      {requestId ? <p className="font-mono text-xs text-faint">ref {requestId.slice(0, 8)}</p> : null}
      {onRetry ? (
        <Button variant="secondary" size="sm" onClick={onRetry} className="mt-1">
          <RefreshCw /> Retry
        </Button>
      ) : null}
    </div>
  );
}