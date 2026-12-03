import { Badge } from "../ui/badge";
import { meta } from "../../lib/run-state";
import { cn } from "../../lib/utils";

export function StateBadge({ state, className }: { state: string | null | undefined; className?: string }) {
  const m = meta(state);
  const variant = m.tone === "ok" ? "ok" : m.tone === "danger" ? "danger" : m.tone === "accent" ? "accent" : m.tone === "info" ? "info" : "muted";
  return (
    <Badge variant={variant} className={cn("capitalize", className)}>
      <span className={cn("h-1.5 w-1.5 rounded-full bg-current", m.group === "active" && "animate-pulse")} />
      {m.label}
    </Badge>
  );
}