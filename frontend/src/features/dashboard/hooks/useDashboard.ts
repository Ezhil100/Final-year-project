import { useEffect, useState } from "react";

import type { DocumentResponse, FolderResponse, QueryRecordResponse } from "@/api/sdk/types.gen";
import {
  fetchBackendHealth,
  fetchDocuments,
  fetchFolders,
  fetchRecentQueries,
} from "@/features/files/services/documents.service";

/** Dashboard hook: document/folder totals, recent items and backend health. */
export function useDashboard() {
  const [documents, setDocuments] = useState<DocumentResponse[]>([]);
  const [folders, setFolders] = useState<FolderResponse[]>([]);
  const [queries, setQueries] = useState<QueryRecordResponse[]>([]);
  const [backendOk, setBackendOk] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.allSettled([fetchDocuments(), fetchFolders(), fetchRecentQueries(8)])
      .then((results) => {
        if (cancelled) return;
        const [docs, folderData, queryData] = results;
        if (docs.status === "fulfilled") setDocuments(docs.value.items);
        if (folderData.status === "fulfilled") setFolders(folderData.value.items);
        if (queryData.status === "fulfilled") setQueries(queryData.value.items);
        if (docs.status === "rejected") {
          setError("Could not reach the backend. Is it running on port 8000?");
        }
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    fetchBackendHealth()
      .then((ok) => {
        if (!cancelled) setBackendOk(ok);
      })
      .catch(() => {
        if (!cancelled) setBackendOk(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return { documents, folders, queries, backendOk, isLoading, error };
}
