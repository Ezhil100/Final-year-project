"""Document use cases: ingest an upload into searchable chunks.

Business logic only: validation, chunking policy, transaction boundary.
Extraction and persistence live behind the injected extractor port and
repository.
"""

import logging
from dataclasses import dataclass
from uuid import uuid4

from app.database.models.document import Document
from app.errors.app_error import NotFoundError, ValidationAppError
from app.repositories.document_repository import DocumentRepository
from app.repositories.folder_repository import FolderRepository
from app.services.ports import (
    EmbeddingPort,
    ExtractedText,
    FileStoragePort,
    TextExtractorPort,
)

logger = logging.getLogger(__name__)

_CHUNK_WORDS = 180
_CHUNK_OVERLAP_WORDS = 30

# Suggested taxonomy from requirements §2.1, in priority order for ties.
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Assignments": ["assignment", "homework", "tutorial sheet", "question paper"],
    "Research Papers": [
        "abstract",
        "arxiv",
        "journal",
        "proceedings",
        "conference",
        "doi",
        "literature review",
    ],
    "Lab Records": ["laboratory", "experiment", "observation", "lab record", "viva"],
    "Reports": ["report", "executive summary", "findings", "survey results"],
    "Datasets": ["dataset", "data set", "rows of data", "csv file"],
}
CATEGORY_NAMES: list[str] = [*CATEGORY_KEYWORDS.keys(), "General Documents"]


def auto_categorize(filename: str, text: str) -> str:
    """Score taxonomy keywords in filename (weighted) + opening text."""
    filename_lower = filename.lower()
    text_lower = text[:6000].lower()
    best_category = "General Documents"
    best_score = 0
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(
            3 * filename_lower.count(keyword) + text_lower.count(keyword) for keyword in keywords
        )
        if score > best_score:
            best_score = score
            best_category = category
    return best_category


@dataclass(frozen=True)
class DocumentPreview:
    filename: str
    page_number: int | None
    total_pages: int | None
    text: str


@dataclass(frozen=True)
class DocumentSummary:
    document: Document
    chunk_count: int


def chunk_pages(pages: list[str]) -> list[tuple[str, int | None]]:
    """Split extracted pages into overlapping word-window chunks.

    Chunks never cross a page boundary, so citations keep a true page number
    for PDFs. Returns (text, page_number) pairs in reading order.
    """
    chunks: list[tuple[str, int | None]] = []
    step = _CHUNK_WORDS - _CHUNK_OVERLAP_WORDS
    multiple_pages = len(pages) > 1
    for page_index, page_text in enumerate(pages):
        page_number = page_index + 1 if multiple_pages else None
        words = page_text.split()
        if not words:
            continue
        for start in range(0, len(words), step):
            window = words[start : start + _CHUNK_WORDS]
            if window:
                chunks.append((" ".join(window), page_number))
            if start + _CHUNK_WORDS >= len(words):
                break
    return chunks


class DocumentService:
    def __init__(
        self,
        repository: DocumentRepository,
        extractor: TextExtractorPort,
        max_upload_bytes: int,
        embedding_port: EmbeddingPort | None = None,
        embedding_model_name: str = "",
        storage: FileStoragePort | None = None,
        folder_repository: FolderRepository | None = None,
    ) -> None:
        self._repository = repository
        self._extractor = extractor
        self._max_upload_bytes = max_upload_bytes
        self._embedding_port = embedding_port
        self._embedding_model_name = embedding_model_name
        self._storage = storage
        self._folder_repository = folder_repository

    def create_document(
        self, filename: str, content_type: str | None, data: bytes
    ) -> DocumentSummary:
        if not data:
            raise ValidationAppError("The uploaded file is empty.")
        if len(data) > self._max_upload_bytes:
            limit_mb = self._max_upload_bytes // (1024 * 1024)
            raise ValidationAppError(f"File is too large. Maximum size is {limit_mb} MB.")

        extracted: ExtractedText = self._extractor.extract(filename, data)
        chunks = chunk_pages(extracted.pages)
        if not chunks:
            raise ValidationAppError(
                "No readable text was found in this file. Scanned/image PDFs "
                "need OCR, which this version does not do."
            )

        page_count = len(extracted.pages) if len(extracted.pages) > 1 else None
        embeddings = self._embed_chunks([text for text, _ in chunks])
        category = auto_categorize(filename, "\n".join(extracted.pages))
        document_id = str(uuid4())
        storage_path = self._storage.save(document_id, filename, data) if self._storage else None
        folder_id = self._folder_id_for_category(category)
        try:
            document = self._repository.create_document(
                filename=filename,
                content_type=content_type,
                size_bytes=len(data),
                page_count=page_count,
                chunks=chunks,
                embeddings=embeddings,
                embedding_model_name=self._embedding_model_name,
                document_id=document_id,
                storage_path=storage_path,
                category=category,
                folder_id=folder_id,
            )
            self._repository.commit()
        except Exception:
            if storage_path and self._storage is not None:
                self._storage.delete(storage_path)
            raise
        return DocumentSummary(document=document, chunk_count=len(chunks))

    def _folder_id_for_category(self, category: str) -> str | None:
        if self._folder_repository is None:
            return None
        folder = self._folder_repository.get_folder_by_name(category)
        if folder is None:
            folder = self._folder_repository.create_folder(name=category, parent_id=None)
        return folder.id

    def _embed_chunks(self, texts: list[str]) -> list[list[float]] | None:
        """Best-effort embedding: failure degrades to BM25-only retrieval."""
        if self._embedding_port is None:
            return None
        try:
            vectors = self._embedding_port.embed_texts(texts)
        except Exception:
            logger.warning("Chunk embedding failed; indexing without vectors", exc_info=True)
            return None
        return vectors if len(vectors) == len(texts) else None

    def list_documents(
        self,
        query: str | None = None,
        category: str | None = None,
        folder_id: str | None = None,
    ) -> list[DocumentSummary]:
        return [
            DocumentSummary(document=doc, chunk_count=len(doc.chunks))
            for doc in self._repository.list_documents(
                query=query, category=category, folder_id=folder_id
            )
        ]

    def get_summary(self, document_id: str) -> DocumentSummary:
        document = self._get_or_404(document_id)
        return DocumentSummary(document=document, chunk_count=len(document.chunks))

    def update_document(
        self, document_id: str, folder_id: str | None, category: str | None
    ) -> DocumentSummary:
        document = self._get_or_404(document_id)
        if (
            folder_id is not None
            and self._folder_repository is not None
            and self._folder_repository.get_folder(folder_id) is None
        ):
            raise NotFoundError(f"Folder '{folder_id}' was not found")
        updated = self._repository.update_document(document, folder_id, category)
        self._repository.commit()
        return DocumentSummary(document=updated, chunk_count=len(updated.chunks))

    def delete_document(self, document_id: str) -> None:
        document = self._get_or_404(document_id)
        storage_path = document.storage_path
        self._repository.delete_document(document)
        self._repository.commit()
        if storage_path and self._storage is not None:
            self._storage.delete(storage_path)

    def get_preview(self, document_id: str, page: int) -> DocumentPreview:
        document = self._get_or_404(document_id)
        extracted = self._extract_stored(document)
        if page < 1 or page > len(extracted.pages):
            raise ValidationAppError(
                f"Page {page} is out of range (document has {len(extracted.pages)} page(s))"
            )
        multiple = len(extracted.pages) > 1
        return DocumentPreview(
            filename=document.filename,
            page_number=page if multiple else None,
            total_pages=len(extracted.pages) if multiple else None,
            text=extracted.pages[page - 1],
        )

    def get_download(self, document_id: str) -> tuple[str, str, str]:
        document = self._get_or_404(document_id)
        if not document.storage_path or self._storage is None:
            raise NotFoundError("The original file is not available for this document")
        return (
            self._storage.resolve_path(document.storage_path),
            document.filename,
            document.content_type or "application/octet-stream",
        )

    def reindex_document(self, document_id: str) -> DocumentSummary:
        document = self._get_or_404(document_id)
        extracted = self._extract_stored(document)
        chunks = chunk_pages(extracted.pages)
        if not chunks:
            raise ValidationAppError("No readable text was found in this file.")
        embeddings = self._embed_chunks([text for text, _ in chunks])
        page_count = len(extracted.pages) if len(extracted.pages) > 1 else None
        updated = self._repository.replace_document_content(
            document, chunks, embeddings, self._embedding_model_name, page_count
        )
        self._repository.commit()
        return DocumentSummary(document=updated, chunk_count=len(updated.chunks))

    def _extract_stored(self, document: Document) -> ExtractedText:
        if not document.storage_path or self._storage is None:
            raise NotFoundError("The original file is not available for this document")
        return self._extractor.extract(document.filename, self._storage.read(document.storage_path))

    def _get_or_404(self, document_id: str) -> Document:
        document = self._repository.get_document(document_id)
        if document is None:
            raise NotFoundError(f"Document '{document_id}' was not found")
        return document
