import { useEffect, useState, type DragEvent } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Download,
  Eye,
  FolderPlus,
  Pencil,
  RefreshCw,
  Search,
  Trash2,
  Upload,
} from "lucide-react";

import type { useFilesPage } from "@/features/files/hooks/useFilesPage";
import { documentDownloadUrl } from "@/features/files/services/documents.service";
import { SharedButton } from "@/shared/components/SharedButton";

type FilesViewProps = ReturnType<typeof useFilesPage>;

const TAXONOMY = [
  "Assignments",
  "Research Papers",
  "Lab Records",
  "Reports",
  "Datasets",
  "General Documents",
];

/** Files page (§7): folders sidebar, search/filter, document actions, preview. */
export function FilesView(props: FilesViewProps) {
  const {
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
  } = props;

  const [newFolderName, setNewFolderName] = useState("");
  const [editingFolderId, setEditingFolderId] = useState<string | null>(null);
  const [editingName, setEditingName] = useState("");
  const [previewFolderId, setPreviewFolderId] = useState("");
  const [previewCategory, setPreviewCategory] = useState("");

  useEffect(() => {
    if (preview) {
      setPreviewFolderId(preview.document.folder_id ?? "");
      setPreviewCategory(preview.document.category);
    }
  }, [preview?.document.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const folderName = (folderId: string | null | undefined) =>
    folders.find((folder) => folder.id === folderId)?.name ?? "—";

  const handleDrop = (event: DragEvent) => {
    event.preventDefault();
    const file = event.dataTransfer.files?.[0];
    if (file) void upload(file);
  };

  return (
    <main className="mx-auto flex w-full max-w-7xl flex-col gap-6 p-6">
      <header>
        <h1 className="text-2xl font-semibold">Files</h1>
        <p className="text-sm text-muted-foreground">
          Upload, organize, search and manage your documents.
        </p>
      </header>

      {error ? (
        <p role="alert" className="rounded-md border border-destructive/40 p-3 text-sm">
          {error}
        </p>
      ) : null}

      <div
        className="flex flex-col items-start gap-3 rounded-xl border border-dashed bg-background p-5 shadow-sm"
        onDragOver={(event) => event.preventDefault()}
        onDrop={handleDrop}
      >
        <p className="flex items-center gap-2 text-sm font-medium">
          <Upload className="h-4 w-4" /> Drop a PDF, DOCX or TXT file here
        </p>
        <input
          type="file"
          accept=".pdf,.docx,.txt,.md"
          disabled={isUploading}
          aria-label="Choose a document to upload"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) void upload(file);
            event.target.value = "";
          }}
        />
        {isUploading ? <p className="text-sm text-muted-foreground">Indexing…</p> : null}
      </div>

      <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
        <aside className="flex flex-col gap-4">
          <section className="rounded-xl border bg-background p-4 shadow-sm" aria-label="Folders">
            <h2 className="text-sm font-semibold">Folders</h2>
            <ul className="mt-2 flex flex-col gap-1 text-sm">
              <li>
                <button
                  type="button"
                  onClick={() => setSelectedFolderId(null)}
                  className={`w-full rounded-md px-2 py-1.5 text-left ${
                    selectedFolderId === null ? "bg-primary text-primary-foreground" : "hover:bg-muted"
                  }`}
                >
                  All documents
                </button>
              </li>
              {folders.map((folder) => (
                <li key={folder.id} className="group flex items-center gap-1">
                  {editingFolderId === folder.id ? (
                    <>
                      <input
                        value={editingName}
                        onChange={(event) => setEditingName(event.target.value)}
                        className="min-w-0 flex-1 rounded-md border bg-background px-2 py-1 text-sm"
                        aria-label="Folder name"
                      />
                      <SharedButton
                        type="button"
                        onClick={() => {
                          void renameFolder(folder.id, editingName.trim());
                          setEditingFolderId(null);
                        }}
                      >
                        Save
                      </SharedButton>
                    </>
                  ) : (
                    <>
                      <button
                        type="button"
                        onClick={() => setSelectedFolderId(folder.id)}
                        className={`min-w-0 flex-1 truncate rounded-md px-2 py-1.5 text-left ${
                          selectedFolderId === folder.id
                            ? "bg-primary text-primary-foreground"
                            : "hover:bg-muted"
                        }`}
                      >
                        {folder.name}{" "}
                        <span className="text-xs opacity-70">({folder.document_count})</span>
                      </button>
                      <button
                        type="button"
                        aria-label={`Rename ${folder.name}`}
                        className="rounded-md p-1 text-muted-foreground hover:bg-muted"
                        onClick={() => {
                          setEditingFolderId(folder.id);
                          setEditingName(folder.name);
                        }}
                      >
                        <Pencil className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        aria-label={`Delete ${folder.name}`}
                        className="rounded-md p-1 text-muted-foreground hover:bg-muted"
                        onClick={() => {
                          if (window.confirm(`Delete folder “${folder.name}”? Documents are kept.`)) {
                            void removeFolder(folder.id);
                          }
                        }}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </>
                  )}
                </li>
              ))}
            </ul>
            <form
              className="mt-3 flex gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                if (newFolderName.trim()) {
                  void createFolder(newFolderName.trim());
                  setNewFolderName("");
                }
              }}
            >
              <input
                value={newFolderName}
                onChange={(event) => setNewFolderName(event.target.value)}
                placeholder="New folder name"
                className="min-w-0 flex-1 rounded-md border bg-background px-2 py-1.5 text-sm"
                aria-label="New folder name"
              />
              <SharedButton type="submit" disabled={!newFolderName.trim()}>
                <FolderPlus className="h-4 w-4" />
              </SharedButton>
            </form>
          </section>
        </aside>

        <div className="flex min-w-0 flex-col gap-4">
          <section className="flex flex-wrap gap-2" aria-label="Search and filter">
            <label className="flex min-w-56 flex-1 items-center gap-2 rounded-md border bg-background px-3 py-2 shadow-sm">
              <Search className="h-4 w-4 text-muted-foreground" />
              <input
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
                placeholder="Search by filename…"
                className="w-full bg-transparent text-sm outline-none"
                aria-label="Search by filename"
              />
            </label>
            <select
              value={categoryFilter}
              onChange={(event) => setCategoryFilter(event.target.value)}
              className="rounded-md border bg-background px-3 py-2 text-sm shadow-sm"
              aria-label="Filter by category"
            >
              <option value="">All categories</option>
              {TAXONOMY.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
          </section>

          {isLoading ? (
            <p className="text-sm text-muted-foreground">Loading documents…</p>
          ) : documents.length === 0 ? (
            <p className="rounded-xl border bg-background p-6 text-sm text-muted-foreground shadow-sm">
              No documents match. Upload one above to get started.
            </p>
          ) : (
            <ul className="flex flex-col gap-2">
              {documents.map((document) => (
                <li
                  key={document.id}
                  className="flex flex-wrap items-center gap-3 rounded-xl border bg-background px-4 py-3 shadow-sm"
                >
                  <div className="min-w-40 flex-1">
                    <p className="truncate text-sm font-medium">{document.filename}</p>
                    <p className="text-xs text-muted-foreground">
                      {folderName(document.folder_id)} · {document.chunk_count} chunks
                      {document.page_count ? ` · ${document.page_count} pages` : ""} ·{" "}
                      {new Date(document.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <span className="rounded-full bg-muted px-2 py-0.5 text-xs">
                    {document.category}
                  </span>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      aria-label={`Preview ${document.filename}`}
                      title="Preview"
                      className="rounded-md p-2 hover:bg-muted"
                      onClick={() => void openPreview(document, 1)}
                    >
                      <Eye className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      aria-label={`Download ${document.filename}`}
                      title="Download"
                      className="rounded-md p-2 hover:bg-muted"
                      onClick={() => window.open(documentDownloadUrl(document.id), "_blank")}
                    >
                      <Download className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      aria-label={`Re-index ${document.filename}`}
                      title="Re-index"
                      className="rounded-md p-2 hover:bg-muted"
                      onClick={() => void reindexDocument(document.id)}
                    >
                      <RefreshCw className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete ${document.filename}`}
                      title="Delete"
                      className="rounded-md p-2 hover:bg-muted"
                      onClick={() => {
                        if (window.confirm(`Delete “${document.filename}” permanently?`)) {
                          void removeDocument(document.id);
                        }
                      }}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}

          {preview ? (
            <section
              className="rounded-xl border bg-background p-4 shadow-sm"
              aria-label="Document preview"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-sm font-semibold">{preview.document.filename}</h2>
                <div className="flex items-center gap-1 text-sm">
                  <button
                    type="button"
                    aria-label="Previous page"
                    className="rounded-md p-1 hover:bg-muted disabled:opacity-40"
                    disabled={preview.page <= 1}
                    onClick={() => void openPreview(preview.document, preview.page - 1)}
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </button>
                  <span className="tabular-nums text-muted-foreground">
                    Page {preview.page}
                    {preview.data.total_pages ? ` of ${preview.data.total_pages}` : ""}
                  </span>
                  <button
                    type="button"
                    aria-label="Next page"
                    className="rounded-md p-1 hover:bg-muted disabled:opacity-40"
                    disabled={
                      preview.data.total_pages != null &&
                      preview.page >= preview.data.total_pages
                    }
                    onClick={() => void openPreview(preview.document, preview.page + 1)}
                  >
                    <ChevronRight className="h-4 w-4" />
                  </button>
                </div>
              </div>
              <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap rounded-md bg-muted/50 p-3 text-sm leading-relaxed">
                {preview.data.text || "(No extractable text on this page)"}
              </pre>
              <form
                className="mt-3 flex flex-wrap items-end gap-2"
                onSubmit={(event) => {
                  event.preventDefault();
                  void moveDocument(
                    preview.document.id,
                    previewFolderId || null,
                    previewCategory.trim() || undefined,
                  );
                }}
              >
                <label className="flex flex-col gap-1 text-xs text-muted-foreground">
                  Folder
                  <select
                    value={previewFolderId}
                    onChange={(event) => setPreviewFolderId(event.target.value)}
                    className="rounded-md border bg-background px-2 py-1.5 text-sm text-foreground"
                  >
                    <option value="">(none)</option>
                    {folders.map((folder) => (
                      <option key={folder.id} value={folder.id}>
                        {folder.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="flex flex-col gap-1 text-xs text-muted-foreground">
                  Category
                  <input
                    value={previewCategory}
                    onChange={(event) => setPreviewCategory(event.target.value)}
                    className="rounded-md border bg-background px-2 py-1.5 text-sm text-foreground"
                    list="category-suggestions"
                  />
                  <datalist id="category-suggestions">
                    {TAXONOMY.map((category) => (
                      <option key={category} value={category} />
                    ))}
                  </datalist>
                </label>
                <SharedButton type="submit">Save organization</SharedButton>
              </form>
            </section>
          ) : null}
        </div>
      </div>
    </main>
  );
}
