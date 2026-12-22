import { FlaskConical } from "lucide-react";

import type { QueryRecordResponse } from "@/api/sdk/types.gen";

interface ResearchViewProps {
  queries: QueryRecordResponse[];
  answered: number;
  abstained: number;
  averageCoverage: number;
  isLoading: boolean;
  error: string | null;
}

/** Research page (§7): live decision-log statistics now; full evaluation
 * dataset, metrics and ablation runs arrive in Step 7. */
export function ResearchView({
  queries,
  answered,
  abstained,
  averageCoverage,
  isLoading,
  error,
}: ResearchViewProps) {
  const kevShare =
    queries.length > 0
      ? Math.round(
          (queries.filter((query) => query.decision_source === "kev").length /
            queries.length) *
            100,
        )
      : 0;
  const stats = [
    { label: "Queries logged", value: queries.length },
    { label: "Answered", value: answered },
    { label: "Abstained", value: abstained },
    { label: "Kev-decided", value: `${kevShare}%` },
    { label: "Avg. coverage", value: `${Math.round(averageCoverage * 100)}%` },
  ];
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 p-6">
      <header>
        <h1 className="flex items-center gap-2 text-2xl font-semibold">
          <FlaskConical className="h-6 w-6" /> Research
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Decision-log statistics from live usage. The full evaluation suite — dataset,
          baseline comparisons and ablation studies (§6) — is built in Step 7.
        </p>
      </header>

      {error ? (
        <p role="alert" className="rounded-md border border-destructive/40 p-3 text-sm">
          {error}
        </p>
      ) : null}

      <section className="grid grid-cols-2 gap-3 lg:grid-cols-5" aria-label="Decision statistics">
        {stats.map((stat) => (
          <div key={stat.label} className="rounded-xl border bg-background p-4 shadow-sm">
            <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
              {stat.label}
            </p>
            <p className="mt-2 text-2xl font-semibold tabular-nums">
              {isLoading ? "…" : stat.value}
            </p>
          </div>
        ))}
      </section>

      <section className="rounded-xl border bg-background p-4 shadow-sm" aria-label="Recent decisions">
        <h2 className="text-sm font-semibold">Recent decisions</h2>
        {queries.length === 0 ? (
          <p className="mt-3 text-sm text-muted-foreground">
            No queries yet — ask a question in the AI Assistant.
          </p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b text-xs uppercase text-muted-foreground">
                  <th className="py-2 pr-3 font-medium">Action</th>
                  <th className="py-2 pr-3 font-medium">Question</th>
                  <th className="py-2 pr-3 font-medium">Source</th>
                  <th className="py-2 pr-3 font-medium">Coverage</th>
                  <th className="py-2 font-medium">Rounds</th>
                </tr>
              </thead>
              <tbody>
                {queries.slice(0, 15).map((query) => (
                  <tr key={query.id} className="border-b last:border-0">
                    <td className="py-2 pr-3">
                      <span
                        className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                          query.action === "ANSWER"
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-red-100 text-red-800"
                        }`}
                      >
                        {query.action}
                      </span>
                    </td>
                    <td className="max-w-md truncate py-2 pr-3">{query.question}</td>
                    <td className="py-2 pr-3 text-muted-foreground">{query.decision_source}</td>
                    <td className="py-2 pr-3 tabular-nums">
                      {Math.round(query.coverage * 100)}%
                    </td>
                    <td className="py-2 tabular-nums">{query.rounds}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}
