import { FileDiff } from "lucide-react";
import { cn } from "../../../lib/utils";
import type { DiffFile } from "../../../lib/api/types";

function DiffLines({ patch }: { patch: string }) {
  const lines = patch.split("\n");
  return (
    <pre className="overflow-x-auto rounded-[var(--radius-sm)] border border-border bg-bg p-3 font-mono text-xs leading-relaxed">
      {lines.map((line, i) => {
        const kind = line.startsWith("+") && !line.startsWith("+++") ? "add"
          : line.startsWith("-") && !line.startsWith("---") ? "del"
          : line.startsWith("@@") ? "hunk" : "ctx";
        return (
          <div key={i} className={cn(
            kind === "add" && "bg-ok-soft text-ok",
            kind === "del" && "bg-danger-soft text-danger",
            kind === "hunk" && "text-info",
            kind === "ctx" && "text-muted",
          )}>
            {line || " "}
          </div>
        );
      })}
    </pre>
  );
}

export function DiffView({ files, patch, changedPaths }: { files?: DiffFile[]; patch?: string; changedPaths?: string[] }) {
  if (patch) return <DiffLines patch={patch} />;
  if (!files?.length && !changedPaths?.length) return <p className="text-sm text-faint">No diff available.</p>;
  return (
    <div className="space-y-3">
      {changedPaths?.length ? (
        <ul className="flex flex-wrap gap-1.5">
          {changedPaths.map((p) => (
            <li key={p} className="inline-flex items-center gap-1 rounded-[var(--radius-sm)] border border-border bg-panel-2 px-2 py-1 font-mono text-[11px] text-muted">
              <FileDiff className="size-3" /> {p}
            </li>
          ))}
        </ul>
      ) : null}
      {files?.map((f) => (
        <div key={f.path} className="rounded-[var(--radius-sm)] border border-border">
          <div className="flex items-center justify-between border-b border-border px-3 py-1.5 text-xs">
            <span className="font-mono text-muted">{f.path}</span>
            <span className="tabular"><span className="text-ok">+{f.added ?? 0}</span> <span className="text-danger">-{f.removed ?? 0}</span></span>
          </div>
          {f.patch ? <DiffLines patch={f.patch} /> : null}
        </div>
      ))}
    </div>
  );
}