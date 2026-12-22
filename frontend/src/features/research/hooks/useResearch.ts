import { useEffect, useState } from "react";

import type { QueryRecordResponse } from "@/api/sdk/types.gen";
import { fetchRecentQueries } from "@/features/files/services/documents.service";

/** Research hook: decision statistics from the persisted query log. */
export function useResearch() {
  const [queries, setQueries] = useState<QueryRecordResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchRecentQueries(50)
      .then((data) => {
        if (!cancelled) setQueries(data.items);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load query history from the backend.");
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const answered = queries.filter((query) => query.action === "ANSWER").length;
  const abstained = queries.filter((query) => query.action === "ABSTAIN").length;
  const averageCoverage =
    queries.length > 0
      ? queries.reduce((sum, query) => sum + query.coverage, 0) / queries.length
      : 0;

  return { queries, answered, abstained, averageCoverage, isLoading, error };
}
