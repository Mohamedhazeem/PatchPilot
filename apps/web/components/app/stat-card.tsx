import { Card } from "../ui/card";
import { cn } from "../../lib/utils";

export function StatCard({
  label,
  value,
  hint,
  icon,
  tone = "default",
  className,
}: {
  label: string;
  value: React.ReactNode;
  hint?: React.ReactNode;
  icon?: React.ReactNode;
  tone?: "default" | "accent" | "ok" | "danger";
  className?: string;
}) {
  const toneRing =
    tone === "accent" ? "border-accent/30" : tone === "ok" ? "border-ok/30" : tone === "danger" ? "border-danger/30" : "border-border";
  return (
    <Card className={cn("p-5", toneRing, className)}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium uppercase tracking-wide text-muted">{label}</span>
        {icon ? <span className="text-faint [&_svg]:size-4">{icon}</span> : null}
      </div>
      <div className="mt-3 font-display text-3xl font-semibold tabular">{value}</div>
      {hint ? <div className="mt-1 text-xs text-muted">{hint}</div> : null}
    </Card>
  );
}