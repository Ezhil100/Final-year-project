import { useState, type FormEvent } from "react";

import type { AskResponse, DocumentResponse } from "@/api/sdk/types.gen";
import { SharedButton } from "@/shared/components/SharedButton";

interface DocumentQaViewProps {
  documents: DocumentResponse[];
  result: AskResponse | null;
  isUploading: boolean;
  isAsking: boolean;
  error: string | null;
  onUpload: (file: File) => void;
  onAsk: (question: string) => void;
}

/** Presentation-only view for document upload + evidence-aware QA.
 * Receives all data and callbacks via props; performs no API calls. */
export function DocumentQaView({
  documents,
  result,
  isUploading,
  isAsking,
  error,
  onUpload,
  onAsk,
}: DocumentQaViewProps) {
  const [question, setQuestion] = useState("");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = question.trim();
    if (trimmed.length >= 3) {
      onAsk(trimmed);
    }
  };

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-8 p-8">
      <header className="flex flex-col gap-1">
        <h1 className="text-2xl font-semibold">Ask your documents</h1>
        <p className="text-muted-foreground">
          Upload a PDF, DOCX or TXT file, then ask a question. Answers come with
          citations — or an honest “I don’t know” when the evidence isn’t there.
        </p>
      </header>

      {error ? (
        <p role="alert" className="rounded-md border border-destructive/40 p-3 text-sm">
          {error}
        </p>
      ) : null}

      <section className="flex flex-col gap-3">
        <label htmlFor="document-upload" className="text-sm font-medium">
          Upload a document
        </label>
        <input
          id="document-upload"
          type="file"
          accept=".pdf,.docx,.txt,.md"
          disabled={isUploading}
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) onUpload(file);
            event.target.value = "";
          }}
        />
        {isUploading ? <p className="text-sm text-muted-foreground">Uploading…</p> : null}
        {documents.length > 0 ? (
          <ul className="flex flex-col gap-1 text-sm">
            {documents.map((document) => (
              <li key={document.id} className="flex justify-between rounded-md border p-2">
                <span>{document.filename}</span>
                <span className="text-muted-foreground">
                  {document.chunk_count} chunks
                  {document.page_count ? ` · ${document.page_count} pages` : ""}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted-foreground">No documents uploaded yet.</p>
        )}
      </section>

      <form onSubmit={handleSubmit} className="flex flex-col gap-3">
        <label htmlFor="question" className="text-sm font-medium">
          Your question
        </label>
        <textarea
          id="question"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="e.g. Where is the Eiffel Tower located?"
          rows={3}
          className="rounded-md border bg-background p-3 text-sm"
        />
        <SharedButton type="submit" disabled={isAsking || question.trim().length < 3}>
          {isAsking ? "Thinking…" : "Ask"}
        </SharedButton>
      </form>

      {result ? (
        <section className="flex flex-col gap-3 rounded-md border p-4" aria-live="polite">
          <p className="text-sm font-medium">
            {result.abstained ? "Abstained — evidence too weak" : "Answer"}
            <span className="ml-2 font-normal text-muted-foreground">
              evidence score {result.evidence_score.toFixed(2)} via {result.decision_source}
            </span>
          </p>
          <p className="text-sm leading-relaxed">{result.answer}</p>
          {result.citations.length > 0 ? (
            <ul className="flex flex-col gap-2">
              {result.citations.map((citation) => (
                <li key={citation.chunk_id} className="rounded-md bg-muted p-3 text-xs">
                  <span className="font-medium">
                    {citation.filename}
                    {citation.page_number ? ` · page ${citation.page_number}` : ""} · chunk{" "}
                    {citation.chunk_index + 1}
                  </span>
                  <p className="mt-1 text-muted-foreground">{citation.excerpt}</p>
                </li>
              ))}
            </ul>
          ) : null}
        </section>
      ) : null}
    </main>
  );
}
