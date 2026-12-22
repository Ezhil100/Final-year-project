import { DocumentQaView } from "@/features/files/components/DocumentQaView";
import { useDocumentQa } from "@/features/files/hooks/useDocumentQa";

/** Container: coordinates the document-QA hook and composes the view.
 * No markup or styling lives here. */
export function DocumentQaContainer() {
  const { documents, result, isUploading, isAsking, error, upload, ask } = useDocumentQa();

  return (
    <DocumentQaView
      documents={documents}
      result={result}
      isUploading={isUploading}
      isAsking={isAsking}
      error={error}
      onUpload={(file) => void upload(file)}
      onAsk={(question, documentId) => void ask(question, documentId)}
    />
  );
}
