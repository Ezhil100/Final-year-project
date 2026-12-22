"""ORM models for query traceability: questions, requirements, retrieval
attempts and evidence assessments (requirements §4)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.models.base import Base


def _new_id() -> str:
    return str(uuid4())


def _now() -> datetime:
    return datetime.now(UTC)


class QueryRecord(Base):
    __tablename__ = "queries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    document_id: Mapped[str | None] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)  # ANSWER | ABSTAIN
    decision_source: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    coverage: Mapped[float] = mapped_column(Float, nullable=False)
    rounds: Mapped[int] = mapped_column(Integer, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )

    requirements: Mapped[list[QueryRequirement]] = relationship(
        back_populates="query",
        cascade="all, delete-orphan",
        order_by="QueryRequirement.requirement_index",
    )
    attempts: Mapped[list[RetrievalAttempt]] = relationship(
        back_populates="query",
        cascade="all, delete-orphan",
        order_by="RetrievalAttempt.round_number",
    )
    assessments: Mapped[list[EvidenceAssessment]] = relationship(
        back_populates="query", cascade="all, delete-orphan"
    )
    conflicts: Mapped[list[ConflictRecord]] = relationship(
        back_populates="query", cascade="all, delete-orphan"
    )


class QueryRequirement(Base):
    __tablename__ = "query_requirements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    query_id: Mapped[str] = mapped_column(
        ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    covered: Mapped[bool] = mapped_column(Boolean, nullable=False)
    evidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )

    query: Mapped[QueryRecord] = relationship(back_populates="requirements")


class RetrievalAttempt(Base):
    __tablename__ = "retrieval_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    query_id: Mapped[str] = mapped_column(
        ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )

    query: Mapped[QueryRecord] = relationship(back_populates="attempts")


class ConflictRecord(Base):
    """Two opposing claims detected for one requirement (§3.6). Claims are
    stored as JSON snapshots so they stay traceable if documents change."""

    __tablename__ = "conflicts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    query_id: Mapped[str] = mapped_column(
        ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_text: Mapped[str] = mapped_column(Text, nullable=False)
    conflict_type: Mapped[str] = mapped_column(String(32), nullable=False)
    claim_a: Mapped[dict] = mapped_column(JSON, nullable=False)
    claim_b: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )

    query: Mapped[QueryRecord] = relationship(back_populates="conflicts")


class EvidenceAssessment(Base):
    __tablename__ = "evidence_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    query_id: Mapped[str] = mapped_column(
        ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_id: Mapped[str | None] = mapped_column(
        ForeignKey("query_requirements.id", ondelete="CASCADE"), nullable=True, index=True
    )
    checker_source: Mapped[str] = mapped_column(String(32), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    covered: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )

    query: Mapped[QueryRecord] = relationship(back_populates="assessments")
