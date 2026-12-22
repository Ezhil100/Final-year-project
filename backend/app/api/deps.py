"""FastAPI dependency assembly point.

Routes depend on the factories here; this module is the only place that
knows how services are constructed from sessions, settings, and adapters.
"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.infrastructure.bm25_adapter import Bm25RetrievalAdapter
from app.infrastructure.embedding_adapter import FastEmbedAdapter
from app.infrastructure.extraction_adapter import DocumentExtractionAdapter
from app.infrastructure.file_storage_adapter import LocalFileStorageAdapter
from app.infrastructure.hybrid_adapter import HybridRetrievalAdapter
from app.infrastructure.kev_adapter import KevEvidenceAdapter
from app.infrastructure.ollama_adapter import OllamaLlmAdapter, OllamaRequirementDecomposer
from app.repositories.document_repository import DocumentRepository
from app.repositories.folder_repository import FolderRepository
from app.repositories.qa_repository import QaRepository
from app.services.document_service import DocumentService
from app.services.folder_service import FolderService
from app.services.health_service import HealthService
from app.services.ports import (
    EmbeddingPort,
    EvidenceCheckerPort,
    LlmPort,
    RequirementDecomposerPort,
)
from app.services.qa_service import (
    HeuristicEvidenceChecker,
    HeuristicRequirementDecomposer,
    QaService,
)

__all__ = [
    "get_db",
    "get_health_service",
    "get_document_service",
    "get_qa_service",
    "get_folder_service",
]


def get_health_service() -> HealthService:
    return HealthService()


@lru_cache(maxsize=4)
def _embedding_port_cached(model_name: str) -> EmbeddingPort:
    """One lazily-loaded embedding model per process (downloads/ONNX load
    happen on first embed, never at wiring time)."""
    return FastEmbedAdapter(model_name)


def _embedding_port() -> EmbeddingPort | None:
    settings = get_settings()
    if settings.retrieval_mode.lower() == "bm25":
        return None
    return _embedding_port_cached(settings.embedding_model)


def get_document_service(
    db: Annotated[Session, Depends(get_db)],
) -> DocumentService:
    settings = get_settings()
    return DocumentService(
        repository=DocumentRepository(db),
        extractor=DocumentExtractionAdapter(),
        max_upload_bytes=settings.max_upload_bytes,
        embedding_port=_embedding_port(),
        embedding_model_name=settings.embedding_model,
        storage=LocalFileStorageAdapter(settings.upload_dir),
        folder_repository=FolderRepository(db),
    )


def get_folder_service(
    db: Annotated[Session, Depends(get_db)],
) -> FolderService:
    return FolderService(FolderRepository(db))


def _evidence_checker() -> EvidenceCheckerPort:
    settings = get_settings()
    if settings.decision_adapter.lower() == "kev":
        return KevEvidenceAdapter(settings.kev_base_url)
    return HeuristicEvidenceChecker()


def _llm() -> LlmPort | None:
    settings = get_settings()
    if not settings.llm_enabled:
        return None
    return OllamaLlmAdapter(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
    )


def _decomposer() -> RequirementDecomposerPort:
    settings = get_settings()
    if settings.decomposition_adapter.lower() == "llm":
        return OllamaRequirementDecomposer(settings.ollama_base_url, settings.ollama_model)
    return HeuristicRequirementDecomposer()


def get_qa_service(
    db: Annotated[Session, Depends(get_db)],
) -> QaService:
    settings = get_settings()
    return QaService(
        repository=DocumentRepository(db),
        qa_repository=QaRepository(db),
        retrieval=HybridRetrievalAdapter(
            Bm25RetrievalAdapter(), _embedding_port(), settings.retrieval_mode
        ),
        evidence_checker=_evidence_checker(),
        fallback_checker=HeuristicEvidenceChecker(),
        decomposer=_decomposer(),
        fallback_decomposer=HeuristicRequirementDecomposer(),
        llm=_llm(),
        evidence_threshold=settings.evidence_threshold,
        max_rounds=settings.max_retrieval_rounds,
    )
