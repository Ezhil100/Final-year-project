import { FileText, FolderOpen, Layers, Tags } from "lucide-react";

import type { PageId } from "@/app/layouts/AppLayout";
import type { QueryRecordResponse } from "@/api/sdk/types.gen";
import type { DocumentResponse, FolderResponse } from "@/api/sdk/types.gen";
import { SharedButton } from "@/shared/components/SharedButton";

interface DashboardViewProps {
  documents: DocumentResponse[];
  folders: FolderResponse[];
  queries: QueryRecordResponse[];
  backendOk: boolean;
  isLoading: boolean;
  error: string | null;
  onNavigate: (page: PageId) => void;
}

/** Dashboard (§7): totals, category overview, recent documents and queries. */
export function DashboardView({
  documents,
  folders,
  queries,
  backendOk,
  isLoading,
  error,
  onNavigate,
}: DashboardViewProps) {
  const totalChunks = documents.reduce((sum, doc) => sum + doc.chunk_count, 0);
  const categories = new Map<string, number>();
  for (const doc of documents) {
    categories.set(doc.category, (categories.get(doc.category) ?? 0) + 1);
  }
  const maxCategoryCount = Math.max(1, ...categories.values());
  const stats = [
    { label: "Documents", value: documents.length, icon: FileText },
    { label: "Folders", value: folders.length, icon: FolderOpen },
    { label: "Chunks indexed", value: totalChunks, icon: Layers },
    { label: "Categories", value: categories.size, icon: Tags },
  ];

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 p-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Dashboard</h1>
          <p className="text-sm text-muted-foreground">
            Your intelligent file manager at a glance.
          </p>
        </div>
        <SharedButton onClick={() => onNavigate("assistant")}>Ask your documents</SharedButton>
      </header>

      {error ? (
        <p role="alert" className="rounded-md border border-destructive/40 p-3 text-sm">
          {error}
        </p>
      ) : null}

      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4" aria-label="Totals">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div key={stat.label} className="rounded-xl border bg-background p-4 shadow-sm">
              <div className="flex items-center gap-2 text-muted-foreground">
                <Icon className="h-4 w-4" />
                <span className="text-xs font-medium uppercase tracking-wide">{stat.label}</span>
              </div>
              <p className="mt-2 text-3xl font-semibold tabular-nums">
                {isLoading ? "…" : stat.value}
              </p>
            </div>
          );
        })}
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-xl border bg-background p-4 shadow-sm" aria-label="Categories">
          <h2 className="text-sm font-semibold">Documents by category</h2>
          {categories.size === 0 ? (
            <p className="mt-3 text-sm text-muted-foreground">
              No documents yet — upload one from the Files page.
            </p>
          ) : (
            <ul className="mt-3 flex flex-col gap-2">
              {[...categories.entries()].map(([category, count]) => (
                <li key={category} className="flex items-center gap-3 text-sm">
                  <span className="w-40 shrink-0 truncate">{category}</span>
                  <span className="h-2 flex-1 overflow-hidden rounded-full bg-muted">
                    <span
                      className="block h-full bg-primary"
                      style={{ width: `${Math.round((count / maxCategoryCount) * 100)}%` }}
                    />
                  </span>
                  <span className="w-8 text-right tabular-nums text-muted-foreground">{count}</span>
                </li>
              ))}
            </ul>
          )}
          <p className="mt-4 flex items-center gap-2 text-xs text-muted-foreground">
            <span
              className={`h-2 w-2 rounded-full ${backendOk ? "bg-emerald-500" : "bg-destructive"}`}
            />
            Backend {backendOk ? "connected" : "unreachable"}
          </p>
        </section>

        <section className="rounded-xl border bg-background p-4 shadow-sm" aria-label="Recent activity">
          <h2 className="text-sm font-semibold">Recent documents</h2>
          {documents.length === 0 ? (
            <p className="mt-3 text-sm text-muted-foreground">Nothing uploaded yet.</p>
          ) : (
            <ul className="mt-3 flex flex-col gap-1">
              {documents.slice(0, 5).map((doc) => (
                <li
                  key={doc.id}
                  className="flex items-center justify-between gap-3 rounded-md px-2 py-1.5 text-sm hover:bg-muted/60"
                >
                  <span className="truncate">{doc.filename}</span>
                  <span className="shrink-0 rounded-full bg-muted px-2 py-0.5 text-xs">
                    {doc.category}
                  </span>
                </li>
              ))}
            </ul>
          )}
          <h2 className="mt-5 text-sm font-semibold">Recent questions</h2>
          {queries.length === 0 ? (
            <p className="mt-2 text-sm text-muted-foreground">No questions asked yet.</p>
          ) : (
            <ul className="mt-2 flex flex-col gap-1">
              {queries.slice(0, 5).map((query) => (
                <li key={query.id} className="flex items-center gap-2 px-2 py-1 text-sm">
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${
                      query.action === "ANSWER"
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-red-100 text-red-800"
                    }`}
                  >
                    {query.action}
                  </span>
                  <span className="truncate text-muted-foreground">{query.question}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </main>
  );
}
