import { Gavel } from "lucide-react";

import type { AskResponse } from "@/api/sdk/types.gen";

interface DecisionPanelProps {
  result: Pick<AskResponse, "action" | "coverage" | "rounds" | "decision_source" | "evidence_score">;
}

/** Decision monitoring (§7): the controller's action, confidence and rounds. */
export function DecisionPanel({ result }: DecisionPanelProps) {
  const isAnswer = result.action === "ANSWER";
  return (
    <section
      className="flex flex-col gap-3 rounded-xl border bg-background p-4 shadow-sm"
      aria-label="Controller decision"
    >
      <div className="flex flex-wrap items-center gap-3">
        <Gavel className="h-4 w-4 text-muted-foreground" />
        <h2 className="text-sm font-semibold">Decision: {result.action}</h2>
        <span
          className={`rounded-full px-2 py-0.5 text-xs font-medium ${
            isAnswer ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-800"
          }`}
        >
          {isAnswer ? "Evidence sufficient" : "Abstained"}
        </span>
        <span className="text-xs text-muted-foreground">
          via {result.decision_source === "kev" ? "Kev" : "heuristic checker"}
        </span>
      </div>
      <dl className="grid grid-cols-3 gap-2 text-center">
        <div className="rounded-md bg-muted/60 px-2 py-2">
          <dt className="text-[11px] uppercase tracking-wide text-muted-foreground">Coverage</dt>
          <dd className="text-sm font-semibold tabular-nums">
            {Math.round(result.coverage * 100)}%
          </dd>
        </div>
        <div className="rounded-md bg-muted/60 px-2 py-2">
          <dt className="text-[11px] uppercase tracking-wide text-muted-foreground">Confidence</dt>
          <dd className="text-sm font-semibold tabular-nums">
            {result.evidence_score.toFixed(2)}
          </dd>
        </div>
        <div className="rounded-md bg-muted/60 px-2 py-2">
          <dt className="text-[11px] uppercase tracking-wide text-muted-foreground">Rounds</dt>
          <dd className="text-sm font-semibold tabular-nums">{result.rounds}</dd>
        </div>
      </dl>
    </section>
  );
}
