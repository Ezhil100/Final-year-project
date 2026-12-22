"""Ports (Protocols) that services depend on.

Infrastructure adapters in ``app/infrastructure/`` implement these interfaces;
services never import concrete third-party libraries. The evidence-decision
port is where Kev plugs in (HTTP adapter) behind the same interface as the
built-in lexical heuristic, so swapping checkers never touches service code.
"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ExtractedText:
    """Pages of extracted text, in document order (single entry for txt/docx)."""

    pages: list[str]


@dataclass(frozen=True)
class ChunkData:
    chunk_id: str
    document_id: str
    filename: str
    chunk_index: int
    page_number: int | None
    text: str
    embedding: list[float] | None = None


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: ChunkData
    score: float


@dataclass(frozen=True)
class EvidenceResult:
    """Calibrated-ish support score in [0, 1] for answering from the evidence."""

    score: float
    source: str


class TextExtractorPort(Protocol):
    def extract(self, filename: str, data: bytes) -> ExtractedText:
        """Extract per-page text from raw upload bytes."""
        ...


class RetrievalPort(Protocol):
    def search(self, query: str, chunks: list[ChunkData], limit: int) -> list[RetrievedChunk]:
        """Return the best-matching chunks for a query, best first."""
        ...


class EvidenceCheckerPort(Protocol):
    def check(self, question: str, chunks: list[ChunkData]) -> EvidenceResult:
        """Score how well the retrieved evidence supports answering the question."""
        ...


class RequirementDecomposerPort(Protocol):
    def decompose(self, question: str) -> list[str]:
        """Split a question into independently assessable requirement texts."""
        ...


class FileStoragePort(Protocol):
    def save(self, document_id: str, filename: str, data: bytes) -> str:
        """Store original upload bytes; returns the storage-relative path."""
        ...

    def read(self, relative_path: str) -> bytes:
        """Read stored bytes for a document."""
        ...

    def resolve_path(self, relative_path: str) -> str:
        """Absolute filesystem path for a stored file (download responses)."""
        ...

    def delete(self, relative_path: str) -> None:
        """Remove a stored file if present."""
        ...


class EmbeddingPort(Protocol):
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts (chunk ingestion)."""
        ...

    def embed_query(self, query: str) -> list[float]:
        """Embed a single retrieval query."""
        ...


class LlmPort(Protocol):
    def generate_answer(self, question: str, contexts: list[str]) -> str | None:
        """Generate an answer grounded in contexts, or None if unavailable."""
        ...
