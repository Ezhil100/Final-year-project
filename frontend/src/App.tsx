import { useEffect, useState } from "react";

import { AppLayout, type PageId } from "@/app/layouts/AppLayout";
import { DashboardContainer } from "@/features/dashboard";
import { DocumentQaContainer, FilesPageContainer } from "@/features/files";
import { fetchBackendHealth } from "@/features/files/services/documents.service";
import { ResearchContainer } from "@/features/research";

/** App composition root: page state + backend health, delegating all
 * feature logic to feature containers. */
export default function App() {
  const [currentPage, setCurrentPage] = useState<PageId>("dashboard");
  const [backendOk, setBackendOk] = useState<boolean | null>(null);

  useEffect(() => {
    let cancelled = false;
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

  return (
    <AppLayout currentPage={currentPage} backendOk={backendOk} onNavigate={setCurrentPage}>
      {currentPage === "dashboard" ? (
        <DashboardContainer onNavigate={setCurrentPage} />
      ) : currentPage === "files" ? (
        <FilesPageContainer />
      ) : currentPage === "assistant" ? (
        <DocumentQaContainer />
      ) : (
        <ResearchContainer />
      )}
    </AppLayout>
  );
}
