import { Check, X } from "lucide-react";

import type { RequirementResponse } from "@/api/sdk/types.gen";

interface EvidencePanelProps {
  requirements: RequirementResponse[];
}

/** Per-requirement evidence coverage (§3.3): covered/missing with scores. */
export function EvidencePanel({ requirements }: EvidencePanelProps) {
  if (requirements.length === 0) {
    return null;
  }
  return (
    <section className="rounded-xl border bg-background p-4 shadow-sm" aria-label="Evidence coverage">
      <h2 className="text-sm font-semibold">Evidence coverage</h2>
      <p className="mt-0.5 text-xs text-muted-foreground">
        Each decomposed requirement and the strength of its retrieved support.
      </p>
      <ul className="mt-3 flex flex-col gap-2">
        {requirements.map((requirement) => (
          <li
            key={requirement.text}
            className="flex items-center gap-3 rounded-md border px-3 py-2 text-sm"
          >
            {requirement.covered ? (
              <Check className="h-4 w-4 shrink-0 text-emerald-600" aria-label="Covered" />
            ) : (
              <X className="h-4 w-4 shrink-0 text-destructive" aria-label="Missing" />
            )}
            <span className="min-w-0 flex-1 truncate" title={requirement.text}>
              {requirement.text}
            </span>
            <span className="hidden h-2 w-24 overflow-hidden rounded-full bg-muted sm:block">
              <span
                className={`block h-full ${requirement.covered ? "bg-emerald-500" : "bg-destructive"}`}
                style={{ width: `${Math.round(requirement.evidence_score * 100)}%` }}
              />
            </span>
            <span className="w-10 text-right tabular-nums text-muted-foreground">
              {requirement.evidence_score.toFixed(2)}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
