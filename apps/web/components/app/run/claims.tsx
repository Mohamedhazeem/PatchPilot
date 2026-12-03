import { Badge } from "../../ui/badge";
import type { Claim, ClaimClassification } from "../../../lib/api/types";

const TONE: Record<ClaimClassification, "muted" | "info" | "ok" | "accent" | "danger"> = {
  observed: "info",
  reproduced: "accent",
  validated: "ok",
  hypothesis: "muted",
  unverified: "danger",
};

export function Claims({ claims }: { claims?: Claim[] }) {
  if (!claims?.length) return <p className="text-sm text-faint">No claims recorded.</p>;
  return (
    <ul className="space-y-3">
      {claims.map((c, i) => (
        <li key={c.id ?? i} className="rounded-[var(--radius-sm)] border border-border bg-panel-2 p-3">
          <div className="flex items-center gap-2">
            <Badge variant={TONE[c.classification] ?? "muted"}>{c.classification}</Badge>
            {c.evidence_ids?.length ? <span className="font-mono text-[10px] text-faint">{c.evidence_ids.length} evidence</span> : null}
          </div>
          <p className="mt-2 text-sm text-text">{c.statement}</p>
        </li>
      ))}
    </ul>
  );
}