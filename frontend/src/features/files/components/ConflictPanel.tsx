import { AlertTriangle } from "lucide-react";

import type { ConflictResponse } from "@/api/sdk/types.gen";

interface ConflictPanelProps {
  conflicts: ConflictResponse[];
}

function sourceLabel(conflict: ConflictResponse, side: "a" | "b"): string {
  const claim = side === "a" ? conflict.claim_a : conflict.claim_b;
  const page = claim.page_number ? ` · page ${claim.page_number}` : "";
  return `${claim.filename}${page}`;
}

/** Conflicting claims (§3.6): opposing statements shown with provenance.
 * The system never silently picks a winner. */
export function ConflictPanel({ conflicts }: ConflictPanelProps) {
  if (conflicts.length === 0) {
    return null;
  }
  return (
    <section
      className="rounded-xl border border-amber-300 bg-amber-50 p-4 shadow-sm"
      aria-label="Conflicting evidence"
    >
      <div className="flex items-center gap-2">
        <AlertTriangle className="h-4 w-4 text-amber-700" />
        <h2 className="text-sm font-semibold text-amber-900">Conflicting evidence detected</h2>
      </div>
      <p className="mt-1 text-xs text-amber-800">
        These claims disagree and are presented without automatic resolution.
      </p>
      <div className="mt-3 flex flex-col gap-3">
        {conflicts.map((conflict, index) => (
          <div key={`${conflict.requirement_text}-${index}`}>
            <p className="text-xs font-medium text-amber-900">
              {conflict.requirement_text} · {conflict.conflict_type} mismatch
            </p>
            <div className="mt-1 grid gap-2 md:grid-cols-2">
              {(["a", "b"] as const).map((side) => (
                <div key={side} className="rounded-md border border-amber-200 bg-white p-3">
                  <p className="text-sm leading-relaxed">
                    {side === "a" ? conflict.claim_a.text : conflict.claim_b.text}
                  </p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {sourceLabel(conflict, side)}
                  </p>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
