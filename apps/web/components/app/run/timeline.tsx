import { Check } from "lucide-react";
import { cn } from "../../../lib/utils";
import { meta } from "../../../lib/run-state";

const STEPS = ["Queued", "Investigating", "Reproduced", "Patching", "Validating", "Approval", "PR opened"];

function displayStep(state: string): number {
  switch (state) {
    case "queued": case "planning": return 0;
    case "investigating": case "awaiting_tier2_approval": return 1;
    case "reproducing": case "reproduced": case "not_reproduced": return 2;
    case "patching": return 3;
    case "validating": case "tests_failed": return 4;
    case "awaiting_tier3_approval": case "publishing": case "blocked": case "rejected": return 5;
    case "pr_opened": case "merged": return 6;
    default: return 0;
  }
}

export function RunTimeline({ state }: { state: string }) {
  const current = displayStep(state);
  const m = meta(state);
  const terminalBad = m.tone === "danger" || state === "cancelled";
  return (
    <div>
      <ol className="grid grid-cols-7 gap-1">
        {STEPS.map((label, i) => {
          const done = i < current || (i === current && m.group === "terminal" && !terminalBad);
          const active = i === current && m.group !== "terminal";
          return (
            <li key={label} className="flex flex-col items-center gap-1.5">
              <div
                className={cn(
                  "grid size-7 place-items-center rounded-full border text-[10px] font-semibold transition-colors",
                  done && "border-ok/40 bg-ok-soft text-ok",
                  active && !terminalBad && "border-accent/50 bg-accent-soft text-accent",
                  active && terminalBad && "border-danger/50 bg-danger-soft text-danger",
                  !done && !active && "border-border bg-panel-2 text-faint",
                )}
              >
                {done ? <Check className="size-3.5" /> : i + 1}
              </div>
              <span className={cn("text-center text-[10px] leading-tight", active ? "text-text" : "text-faint")}>{label}</span>
            </li>
          );
        })}
      </ol>
      <p className="mt-3 text-center text-xs text-muted">{m.description}</p>
    </div>
  );
}