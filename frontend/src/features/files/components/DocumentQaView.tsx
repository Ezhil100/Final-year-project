import { useState, type FormEvent } from "react";
import { FileText, Send, Upload } from "lucide-react";

import type { AskResponse, DocumentResponse } from "@/api/sdk/types.gen";
import { ConflictPanel } from "@/features/files/components/ConflictPanel";
import { DecisionPanel } from "@/features/files/components/DecisionPanel";
import { EvidencePanel } from "@/features/files/components/EvidencePanel";
import { SharedButton } from "@/shared/components/SharedButton";

interface DocumentQaViewProps {
  documents: DocumentResponse[];
  result: AskResponse | null;
  isUploading: boolean;
  isAsking: boolean;
  error: string | null;
  onUpload: (file: File) => void;
  onAsk: (question: string, documentId?: string) => void;
}

/** AI Assistant page (§7): upload, scope selection, question, answer with
 * citations, evidence coverage, decision monitoring and conflict panels. */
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
  const [scopeId, setScopeId] = useState("");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = question.trim();
    if (trimmed.length >= 3) {
      onAsk(trimmed, scopeId || undefined);
    }
  };

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 p-6">
      <header>
        <h1 className="text-2xl font-semibold">AI Assistant</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Ask across your documents. Every answer is checked against the evidence —
          and the system abstains when the evidence isn’t enough.
        </p>
      </header>

      {error ? (
        <p role="alert" className="rounded-md border border-destructive/40 p-3 text-sm">
          {error}
        </p>
      ) : null}

      <section className="flex flex-wrap items-center gap-3 rounded-xl border bg-background p-4 shadow-sm">
        <label className="flex items-center gap-2 text-sm font-medium" htmlFor="qa-upload">
          <Upload className="h-4 w-4" /> Add a document
        </label>
        <input
          id="qa-upload"
          type="file"
          accept=".pdf,.docx,.txt,.md"
          disabled={isUploading}
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) onUpload(file);
            event.target.value = "";
          }}
        />
        {isUploading ? (
          <span className="text-sm text-muted-foreground">Indexing…</span>
        ) : (
          <span className="text-sm text-muted-foreground">
            {documents.length} document(s) available
          </span>
        )}
      </section>

      <form
        onSubmit={handleSubmit}
        className="flex flex-col gap-3 rounded-xl border bg-background p-4 shadow-sm"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label htmlFor="question" className="text-sm font-medium">
            Your question
          </label>
          <label className="flex items-center gap-2 text-xs text-muted-foreground">
            Scope
            <select
              value={scopeId}
              onChange={(event) => setScopeId(event.target.value)}
              className="rounded-md border bg-background px-2 py-1 text-sm text-foreground"
              aria-label="Document scope"
            >
              <option value="">All documents</option>
              {documents.map((document) => (
                <option key={document.id} value={document.id}>
                  {document.filename}
                </option>
              ))}
            </select>
          </label>
        </div>
        <textarea
          id="question"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="e.g. Compare the advantages and limitations of RAG and GraphRAG"
          rows={3}
          className="rounded-md border bg-background p-3 text-sm outline-none focus:ring-2 focus:ring-ring"
        />
        <SharedButton type="submit" disabled={isAsking || question.trim().length < 3}>
          <Send className="h-4 w-4" /> {isAsking ? "Checking evidence…" : "Ask"}
        </SharedButton>
      </form>

      {result ? (
        <div className="flex flex-col gap-4" aria-live="polite">
          <DecisionPanel result={result} />
          <section className="rounded-xl border bg-background p-4 shadow-sm" aria-label="Answer">
            <p className="text-sm leading-relaxed">{result.answer}</p>
            {result.missing_requirements.length > 0 ? (
              <p className="mt-2 text-sm text-destructive">
                Missing: {result.missing_requirements.join("; ")}
              </p>
            ) : null}
            {result.citations.length > 0 ? (
              <ul className="mt-3 flex flex-col gap-2">
                {result.citations.map((citation) => (
                  <li key={citation.chunk_id} className="rounded-md bg-muted/60 p-3 text-xs">
                    <span className="flex items-center gap-1 font-medium">
                      <FileText className="h-3.5 w-3.5" />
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
          <EvidencePanel requirements={result.requirements} />
          <ConflictPanel conflicts={result.conflicts} />
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">
          Ask a question and the decomposition, evidence scores, decision and any
          conflicts will appear here.
        </p>
      )}
    </main>
  );
}
