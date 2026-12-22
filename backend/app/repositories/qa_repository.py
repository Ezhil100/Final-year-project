"""QA traceability repository: persists queries, requirements, retrieval
attempts and evidence assessments. Flushes only — the service commits.
"""

from dataclasses import dataclass

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.models.query import (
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
            self._session.flush()
            self._session.refresh(record)
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not save the query record") from exc
        return record

    def commit(self) -> None:
        try:
            self._session.commit()
        except SQLAlchemyError as exc:
            raise DatabaseError("Could not save changes") from exc
