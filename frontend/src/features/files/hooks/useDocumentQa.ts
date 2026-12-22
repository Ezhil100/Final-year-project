import { useCallback, useEffect, useState } from "react";

import type { AskResponse, DocumentResponse } from "@/api/sdk/types.gen";
import {
  askDocumentQuestion,
  fetchDocuments,
  uploadDocumentFile,
} from "@/features/files/services/documents.service";

interface DocumentQaState {
  documents: DocumentResponse[];
  result: AskResponse | null;
  isUploading: boolean;
  isAsking: boolean;
  error: string | null;
}

interface DocumentQaActions {
  upload: (file: File) => Promise<void>;
  ask: (question: string, documentId?: string) => Promise<void>;
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong";
}

/** Feature hook: owns document-QA state and workflows (upload, list, ask).
 * Components stay presentation-only and receive state + actions as props. */
export function useDocumentQa(): DocumentQaState & DocumentQaActions {
  const [documents, setDocuments] = useState<DocumentResponse[]>([]);
  const [result, setResult] = useState<AskResponse | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshDocuments = useCallback(async () => {
    const data = await fetchDocuments();
    setDocuments(data.items);
  }, []);

  useEffect(() => {
    let cancelled = false;
    fetchDocuments()
      .then((data) => {
        if (!cancelled) setDocuments(data.items);
      })
      .catch(() => {
        if (!cancelled) setError("Could not reach the backend. Is it running on port 8000?");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const upload = useCallback(
    async (file: File) => {
      setIsUploading(true);
      setError(null);
      try {
        await uploadDocumentFile(file);
        await refreshDocuments();
      } catch (uploadError) {
        setError(errorMessage(uploadError));
      } finally {
        setIsUploading(false);
      }
    },
    [refreshDocuments],
  );

  const ask = useCallback(async (question: string, documentId?: string) => {
    setIsAsking(true);
    setError(null);
    try {
      setResult(await askDocumentQuestion(question, documentId));
    } catch (askError) {
      setError(errorMessage(askError));
    } finally {
      setIsAsking(false);
    }
  }, []);

  return { documents, result, isUploading, isAsking, error, upload, ask };
}
