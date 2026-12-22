import "@/api/client";
import { askQuestion, listDocuments, uploadDocument } from "@/api/sdk/sdk.gen";
import type {
  AskResponse,
  DocumentListResponse,
  DocumentResponse,
} from "@/api/sdk/types.gen";

/** API service layer for the document QA feature. All backend contracts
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

export async function fetchDocuments(): Promise<DocumentListResponse> {
  const { data, error } = await listDocuments();
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not load documents"));
  }
  return data;
}

export async function askDocumentQuestion(question: string): Promise<AskResponse> {
  const { data, error } = await askQuestion({ body: { question } });
  if (error || !data) {
    throw new Error(errorMessage(error, "Could not answer the question"));
  }
  return data;
}
