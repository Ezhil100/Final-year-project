"""API contract models for document upload and question answering."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    id: str
    filename: str
    content_type: str | None = None
    size_bytes: int
    chunk_count: int
    page_count: int | None = None
    category: str
    folder_id: str | None = None
    created_at: datetime


class FolderResponse(BaseModel):
    id: str
    name: str
    parent_id: str | None = None
    document_count: int
    created_at: datetime


class FolderListResponse(BaseModel):
    items: list[FolderResponse]
    total: int


class FolderCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=128)
    parent_id: str | None = None


class FolderUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=128)


class DocumentUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    folder_id: str | None = None
    category: str | None = Field(default=None, min_length=1, max_length=64)


class DocumentPreviewResponse(BaseModel):
    document_id: str
    filename: str
    page_number: int | None = None
    total_pages: int | None = None
    text: str


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=3, max_length=2000)
    document_id: str | None = None


class CitationResponse(BaseModel):
    document_id: str
    filename: str
    chunk_id: str
    chunk_index: int
    page_number: int | None = None
    excerpt: str


class RequirementResponse(BaseModel):
    text: str
    covered: bool
    evidence_score: float
    citations: list[CitationResponse]


class ConflictClaimResponse(BaseModel):
    text: str
    document_id: str
    filename: str
    chunk_id: str
    page_number: int | None = None


class ConflictResponse(BaseModel):
    requirement_text: str
    conflict_type: str
    claim_a: ConflictClaimResponse
    claim_b: ConflictClaimResponse


class AskResponse(BaseModel):
    question: str
    abstained: bool
    action: str
    answer: str
    evidence_score: float
    coverage: float
    rounds: int
    decision_source: str
    requirements: list[RequirementResponse]
    missing_requirements: list[str]
    citations: list[CitationResponse]
    conflicts: list[ConflictResponse]


class QueryRecordResponse(BaseModel):
    id: str
    question: str
    action: str
    decision_source: str
    coverage: float
    rounds: int
    requirement_count: int
    created_at: datetime


class QueryListResponse(BaseModel):
    items: list[QueryRecordResponse]
    total: int
