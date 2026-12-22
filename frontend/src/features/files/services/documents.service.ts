import "@/api/client";
import { apiClientConfig } from "@/api/client";
import {
  askQuestion,
  createFolder,
  deleteDocument,
  deleteFolder,
  getHealth,
  listDocuments,
  listFolders,
  listQueries,
  previewDocument,
  reindexDocument,
  renameFolder,
  updateDocument,
  uploadDocument,
} from "@/api/sdk/sdk.gen";
import type {
  AskResponse,
  DocumentListResponse,
  DocumentPreviewResponse,
  DocumentResponse,
  FolderListResponse,
  FolderResponse,
  QueryListResponse,
} from "@/api/sdk/types.gen";

/** API service layer for file management + document QA. All backend contracts
 * come from the generated SDK — no hand-written API types here. */

function errorMessage(error: unknown, fallback: string): string {
  const candidate = (error as { message?: unknown } | null | undefined)?.message;
  return typeof candidate === "string" && candidate ? candidate : fallback;
}

export async function uploadDocumentFile(file: File): Promise<DocumentResponse> {
  const { data, error } = await uploadDocument({ body: { file } });
  if (error || !data) {
    throw new Error(errorMessage(error, "Upload failed"));
  }
  return data;
}

export interface DocumentFilters {
  query?: string;
  category?: string;
  folderId?: string;
}

export async function fetchDocuments(
  filters: DocumentFilters = {},
): Promise<DocumentListResponse> {
  const { data, error } = await listDocuments({
    query: {
      q: filters.query || undefined,
      category: filters.category || undefined,
      folder_id: filters.folderId || undefined,
    },
  });
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not load documents"));
  }
  return data;
}

export async function updateDocumentMeta(
  documentId: string,
  patch: { folderId?: string; category?: string },
): Promise<DocumentResponse> {
  const { data, error } = await updateDocument({
    path: { document_id: documentId },
    body: { folder_id: patch.folderId ?? null, category: patch.category ?? null },
  });
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not update the document"));
  }
  return data;
}

export async function deleteDocumentById(documentId: string): Promise<void> {
  const { error } = await deleteDocument({ path: { document_id: documentId } });
  if (error) {
    throw new Error(errorMessage(error, "Could not delete the document"));
  }
}

export async function previewDocumentPage(
  documentId: string,
  page: number,
): Promise<DocumentPreviewResponse> {
  const { data, error } = await previewDocument({
    path: { document_id: documentId },
    query: { page },
  });
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not load the preview"));
  }
  return data;
}

export async function reindexDocumentById(documentId: string): Promise<DocumentResponse> {
  const { data, error } = await reindexDocument({ path: { document_id: documentId } });
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not re-index the document"));
  }
  return data;
}

export function documentDownloadUrl(documentId: string): string {
  return `${apiClientConfig.baseUrl}/documents/${documentId}/download`;
}

export async function fetchFolders(): Promise<FolderListResponse> {
  const { data, error } = await listFolders();
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not load folders"));
  }
  return data;
}

export async function createFolderWithName(name: string): Promise<FolderResponse> {
  const { data, error } = await createFolder({ body: { name } });
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not create the folder"));
  }
  return data;
}

export async function renameFolderById(
  folderId: string,
  name: string,
): Promise<FolderResponse> {
  const { data, error } = await renameFolder({
    path: { folder_id: folderId },
    body: { name },
  });
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not rename the folder"));
  }
  return data;
}

export async function deleteFolderById(folderId: string): Promise<void> {
  const { error } = await deleteFolder({ path: { folder_id: folderId } });
  if (error) {
    throw new Error(errorMessage(error, "Could not delete the folder"));
  }
}

export async function fetchRecentQueries(limit = 10): Promise<QueryListResponse> {
  const { data, error } = await listQueries({ query: { limit } });
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not load recent queries"));
  }
  return data;
}

export async function fetchBackendHealth(): Promise<boolean> {
  const { data, error } = await getHealth();
  return !error && data?.status === "ok";
}

export async function askDocumentQuestion(
  question: string,
  documentId?: string,
): Promise<AskResponse> {
  const { data, error } = await askQuestion({
    body: { question, document_id: documentId ?? null },
  });
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not answer the question"));
  }
  return data;
}
