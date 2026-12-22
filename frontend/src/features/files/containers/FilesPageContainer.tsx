import { FilesView } from "@/features/files/components/FilesView";
import { useFilesPage } from "@/features/files/hooks/useFilesPage";

export function FilesPageContainer() {
  const state = useFilesPage();
  return <FilesView {...state} />;
}
