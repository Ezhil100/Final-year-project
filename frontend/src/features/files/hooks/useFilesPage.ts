import { useCallback, useEffect, useState } from "react";

import type {
  DocumentPreviewResponse,
  DocumentResponse,
  FolderResponse,
} from "@/api/sdk/types.gen";
import {
  createFolderWithName,
  deleteDocumentById,
  deleteFolderById,
  documentDownloadUrl,
  fetchDocuments,
  fetchFolders,
  previewDocumentPage,
  reindexDocumentById,
  renameFolderById,
  updateDocumentMeta,
  uploadDocumentFile,
} from "@/features/files/services/documents.service";

export interface PreviewState {
  document: DocumentResponse;
  page: number;
  data: DocumentPreviewResponse;
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong";
}

/** Files-page hook: documents, folders, filters, preview and all mutations. */
export function useFilesPage() {
  const [documents, setDocuments] = useState<DocumentResponse[]>([]);
  const [folders, setFolders] = useState<FolderResponse[]>([]);
  const [selectedFolderId, setSelectedFolderId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [preview, setPreview] = useState<PreviewState | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadFolders = useCallback(async () => {
    const data = await fetchFolders();
    setFolders(data.items);
  }, []);

  const loadDocuments = useCallback(async () => {
    const data = await fetchDocuments({
      query: searchQuery || undefined,
      category: categoryFilter || undefined,
      folderId: selectedFolderId ?? undefined,
    });
    setDocuments(data.items);
  }, [searchQuery, categoryFilter, selectedFolderId]);

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    loadDocuments()
      .catch((loadError: unknown) => {
        if (!cancelled) setError(errorMessage(loadError));
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [loadDocuments]);

  useEffect(() => {
    loadFolders().catch((loadError: unknown) => setError(errorMessage(loadError)));
  }, [loadFolders]);

  const refresh = useCallback(async () => {
    await loadFolders();
    await loadDocuments();
  }, [loadDocuments, loadFolders]);

  const mutate = useCallback(
    async (action: () => Promise<void>) => {
      setError(null);
      try {
        await action();
        await refresh();
      } catch (actionError) {
        setError(errorMessage(actionError));
      }
    },
    [refresh],
  );

  const upload = useCallback(
    async (file: File) => {
      setIsUploading(true);
      await mutate(async () => {
        await uploadDocumentFile(file);
      });
      setIsUploading(false);
    },
    [mutate],
  );

  const removeDocument = useCallback(
    async (documentId: string) => {
      await mutate(async () => {
        await deleteDocumentById(documentId);
      });
      setPreview((current) =>
        current?.document.id === documentId ? null : current,
      );
    },
    [mutate],
  );

  const reindexDocument = useCallback(
    async (documentId: string) => {
      await mutate(async () => {
        await reindexDocumentById(documentId);
      });
    },
    [mutate],
  );

  const moveDocument = useCallback(
    async (documentId: string, folderId: string | null, category?: string) => {
      await mutate(async () => {
        await updateDocumentMeta(documentId, {
          folderId: folderId ?? undefined,
          category,
        });
      });
    },
    [mutate],
  );

  const createFolder = useCallback(
    async (name: string) => {
      await mutate(async () => {
        await createFolderWithName(name);
      });
    },
    [mutate],
  );

  const renameFolder = useCallback(
    async (folderId: string, name: string) => {
      await mutate(async () => {
        await renameFolderById(folderId, name);
      });
    },
    [mutate],
  );

  const removeFolder = useCallback(
    async (folderId: string) => {
      await mutate(async () => {
        await deleteFolderById(folderId);
      });
      if (selectedFolderId === folderId) {
        setSelectedFolderId(null);
      }
    },
    [mutate, selectedFolderId],
  );

  const openPreview = useCallback(async (document: DocumentResponse, page = 1) => {
    setError(null);
    try {
      const data = await previewDocumentPage(document.id, page);
      setPreview({ document, page, data });
    } catch (previewError) {
      setError(errorMessage(previewError));
    }
  }, []);

  return {
    documents,
    folders,
    selectedFolderId,
    searchQuery,
    categoryFilter,
    isLoading,
    isUploading,
    preview,
    error,
    setSelectedFolderId,
    setSearchQuery,
    setCategoryFilter,
    upload,
    removeDocument,
    reindexDocument,
    moveDocument,
    createFolder,
    renameFolder,
    removeFolder,
    openPreview,
  };
}

export { documentDownloadUrl };
