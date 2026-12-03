import { cn } from "../../lib/utils";

export function Section({
  title,
  description,
  actions,
  children,
  className,
  contentClassName,
}: {
  title: string;
  description?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
  contentClassName?: string;
}) {
  return (
    <section className={cn("rounded-[var(--radius)] border border-border bg-panel", className)}>
      <header className="flex items-center justify-between gap-3 border-b border-border px-5 py-3">
        <div>
          <h2 className="font-display text-sm font-semibold uppercase tracking-wide text-muted">{title}</h2>
          {description ? <p className="mt-0.5 text-xs text-faint">{description}</p> : null}
        </div>
        {actions ? <div className="flex items-center gap-2">{actions}</div> : null}
      </header>
      <div className={cn("p-5", contentClassName)}>{children}</div>
    </section>
  );
}