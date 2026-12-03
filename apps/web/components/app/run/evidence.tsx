import { CopyButton } from "../copy-button";
import type { EvidenceRef } from "../../../lib/api/types";

export function Evidence({ evidence }: { evidence?: EvidenceRef[] }) {
  if (!evidence?.length) return <p className="text-sm text-faint">No evidence attached.</p>;
  return (
    <ul className="divide-y divide-border rounded-[var(--radius-sm)] border border-border">
      {evidence.map((e) => (
        <li key={e.id} className="flex items-center gap-3 px-3 py-2.5">
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm">{e.label || e.kind || e.id}</p>
            {e.content_hash ? <p className="truncate font-mono text-[11px] text-faint">hash {e.content_hash.slice(0, 12)}</p> : null}
          </div>
          {e.content_hash ? <CopyButton value={e.content_hash} label="hash" /> : null}
        </li>
      ))}
    </ul>
  );
}