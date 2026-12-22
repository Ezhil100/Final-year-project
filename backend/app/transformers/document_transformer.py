"""Transformers for the document QA feature: domain results -> DTOs."""

from app.dto.documents import (
    AskResponse,
    CitationResponse,
    DocumentListResponse,
    DocumentPreviewResponse,
    DocumentResponse,
    FolderListResponse,
    FolderResponse,
    RequirementResponse,
)
from app.services.document_service import DocumentPreview, DocumentSummary
from app.services.folder_service import FolderSummary
from app.services.qa_service import CitationData, QaResult


def to_document_response(summary: DocumentSummary) -> DocumentResponse:
    document = summary.document
    return DocumentResponse(
        id=document.id,
        filename=document.filename,
        content_type=document.content_type,
        size_bytes=document.size_bytes,
        chunk_count=summary.chunk_count,
        page_count=document.page_count,
        category=document.category,
        folder_id=document.folder_id,
        created_at=document.created_at,
    )


def to_folder_response(summary: FolderSummary) -> FolderResponse:
    folder = summary.folder
    return FolderResponse(
        id=folder.id,
        name=folder.name,
        parent_id=folder.parent_id,
        document_count=summary.document_count,
        created_at=folder.created_at,
    )


def to_folder_list_response(summaries: list[FolderSummary]) -> FolderListResponse:
    return FolderListResponse(
        items=[to_folder_response(summary) for summary in summaries],
        total=len(summaries),
    )


def to_preview_response(
    document_id: str, filename: str, preview: DocumentPreview
) -> DocumentPreviewResponse:
    return DocumentPreviewResponse(
        document_id=document_id,
        filename=filename,
        page_number=preview.page_number,
        total_pages=preview.total_pages,
        text=preview.text,
    )


def to_document_list_response(summaries: list[DocumentSummary]) -> DocumentListResponse:
    return DocumentListResponse(
        items=[to_document_response(summary) for summary in summaries],
        total=len(summaries),
    )


def _citation_response(citation: CitationData) -> CitationResponse:
    return CitationResponse(
        document_id=citation.document_id,
        filename=citation.filename,
        chunk_id=citation.chunk_id,
        chunk_index=citation.chunk_index,
        page_number=citation.page_number,
        excerpt=citation.excerpt,
    )


def to_ask_response(result: QaResult) -> AskResponse:
    return AskResponse(
        question=result.question,
        abstained=result.abstained,
        action=result.action,
        answer=result.answer,
        evidence_score=result.evidence_score,
        coverage=result.coverage,
        rounds=result.rounds,
        decision_source=result.decision_source,
        missing_requirements=result.missing_requirements,
        requirements=[
            RequirementResponse(
                text=requirement.text,
                covered=requirement.covered,
                evidence_score=requirement.evidence_score,
                citations=[_citation_response(c) for c in requirement.citations],
            )
            for requirement in result.requirements
        ],
        citations=[_citation_response(citation) for citation in result.citations],
    )
