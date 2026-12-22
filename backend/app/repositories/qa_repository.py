"""QA traceability repository: persists queries, requirements, retrieval
attempts and evidence assessments. Flushes only — the service commits.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.database.models.query import (
    ConflictRecord,
    EvidenceAssessment,
    QueryRecord,
    QueryRequirement,
    RetrievalAttempt,
)
from app.errors.app_error import DatabaseError


@dataclass(frozen=True)
class RequirementOutcomeData:
    text: str
    covered: bool
    evidence_score: float


@dataclass(frozen=True)
class ConflictOutcomeData:
    requirement_text: str
    conflict_type: str
    claim_a: dict[str, object]
    claim_b: dict[str, object]


@dataclass(frozen=True)
class RetrievalAttemptData:
    round_number: int
    query_text: str
    chunk_ids: list[str]


class QaRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save_query(
        self,
        question: str,
        document_id: str | None,
        action: str,
        decision_source: str,
        confidence: float,
        coverage: float,
        rounds: int,
        answer: str,
        requirements: list[RequirementOutcomeData],
        attempts: list[RetrievalAttemptData],
        conflicts: list[ConflictOutcomeData] | None = None,
    ) -> QueryRecord:
        record = QueryRecord(
            question=question,
            document_id=document_id,
            action=action,
            decision_source=decision_source,
            confidence=confidence,
            coverage=coverage,
            rounds=rounds,
            answer=answer,
        )
        try:
            self._session.add(record)
            self._session.flush()
            for index, outcome in enumerate(requirements):
                requirement = QueryRequirement(
                    query_id=record.id,
                    requirement_index=index,
                    text=outcome.text,
                    covered=outcome.covered,
                    evidence_score=outcome.evidence_score,
                )
                self._session.add(requirement)
                self._session.flush()
                self._session.add(
                    EvidenceAssessment(
                        query_id=record.id,
                        requirement_id=requirement.id,
                        checker_source=decision_source,
                        score=outcome.evidence_score,
                        covered=outcome.covered,
                    )
                )
            for attempt in attempts:
                self._session.add(
                    RetrievalAttempt(
                        query_id=record.id,
                        round_number=attempt.round_number,
                        query_text=attempt.query_text,
                        chunk_ids=attempt.chunk_ids,
                    )
                )
            for conflict in conflicts or []:
                self._session.add(
                    ConflictRecord(
                        query_id=record.id,
                        requirement_text=conflict.requirement_text,
                        conflict_type=conflict.conflict_type,
                        claim_a=conflict.claim_a,
                        claim_b=conflict.claim_b,
                    )
                )
            self._session.flush()
            self._session.refresh(record)
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not save the query record") from exc
        return record

    def list_recent_queries(self, limit: int = 10) -> list[QueryRecord]:
        statement = (
            select(QueryRecord)
            .options(selectinload(QueryRecord.requirements))
            .order_by(QueryRecord.created_at.desc())
            .limit(limit)
        )
        try:
            return list(self._session.scalars(statement).all())
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not list recent queries") from exc

    def commit(self) -> None:
        try:
            self._session.commit()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not save changes") from exc
