"""Evidence-aware QA use case (requirements §3).

Pipeline: decompose the question into requirements -> retrieve evidence per
requirement -> assess coverage per requirement (Kev when configured, lexical
heuristic otherwise or on any Kev failure) -> controller decision:
ANSWER when every requirement is covered, RETRIEVE MORE (targeted re-search
for uncovered requirements, bounded by rounds/progress), else ABSTAIN with
the missing requirements named. Every query, attempt and assessment is
persisted for traceability and evaluation.
"""

import logging
import re
import struct
from dataclasses import dataclass

from app.database.models.query import QueryRecord
from app.errors.app_error import NotFoundError
from app.repositories.document_repository import DocumentRepository
from app.repositories.qa_repository import (
    ConflictOutcomeData,
    QaRepository,
    RequirementOutcomeData,
    RetrievalAttemptData,
)
from app.services.ports import (
    ChunkData,
    EvidenceCheckerPort,
    EvidenceResult,
    LlmPort,
    RequirementDecomposerPort,
    RetrievalPort,
)
from app.utils.tokenizer import content_tokens, tokenize

logger = logging.getLogger(__name__)

_FIRST_ROUND_LIMIT = 2
_EXPANDED_LIMIT = 5
_CITATIONS_PER_REQUIREMENT = 2
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class CitationData:
    document_id: str
    filename: str
    chunk_id: str
    chunk_index: int
    page_number: int | None
    excerpt: str


@dataclass(frozen=True)
class RequirementResult:
    text: str
    covered: bool
    evidence_score: float
    citations: list[CitationData]


@dataclass(frozen=True)
class ClaimData:
    text: str
    chunk: ChunkData


@dataclass(frozen=True)
class ConflictData:
    requirement_text: str
    conflict_type: str
    claim_a: ClaimData
    claim_b: ClaimData


_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
_NEGATION_RE = re.compile(r"\b(not|no|never|none|cannot|can't)\b")


def _best_claim_sentence(requirement: str, chunk: ChunkData) -> str:
    tokens = content_tokens(requirement)
    best_text = ""
    best_overlap = -1
    for sentence in _SENTENCE_RE.split(" ".join(chunk.text.split())):
        overlap = len(tokens & set(tokenize(sentence)))
        if overlap > best_overlap:
            best_overlap = overlap
            best_text = sentence.strip()
    return best_text


def detect_conflicts(
    requirements: list[str], evidence: list[list[ChunkData]]
) -> list[ConflictData]:
    """Surface opposing claims per requirement (§3.6 heuristic v1).

    One best claim per evidence chunk; a pair conflicts when the claims share
    topic tokens but disagree on numbers or negation. Conflicts are presented
    with provenance, never auto-resolved.
    """
    conflicts: list[ConflictData] = []
    for requirement, chunks in zip(requirements, evidence, strict=True):
        claims: list[ClaimData] = []
        seen_chunks: set[str] = set()
        for chunk in chunks:
            if chunk.chunk_id in seen_chunks:
                continue
            seen_chunks.add(chunk.chunk_id)
            sentence = _best_claim_sentence(requirement, chunk)
            if sentence:
                claims.append(ClaimData(text=sentence, chunk=chunk))
        for index, claim_a in enumerate(claims):
            for claim_b in claims[index + 1 :]:
                if len(conflicts) >= 5:
                    return conflicts
                conflict_type = _classify_conflict(claim_a.text, claim_b.text)
                if conflict_type is not None:
                    conflicts.append(
                        ConflictData(
                            requirement_text=requirement,
                            conflict_type=conflict_type,
                            claim_a=claim_a,
                            claim_b=claim_b,
                        )
                    )
    return conflicts


def _classify_conflict(text_a: str, text_b: str) -> str | None:
    tokens_a = {token for token in tokenize(text_a) if not token.isdigit()}
    tokens_b = {token for token in tokenize(text_b) if not token.isdigit()}
    if len(tokens_a & tokens_b) < 2:
        return None
    numbers_a = set(_NUMBER_RE.findall(text_a.lower()))
    numbers_b = set(_NUMBER_RE.findall(text_b.lower()))
    if numbers_a and numbers_b and numbers_a != numbers_b:
        return "numeric"
    neg_a = bool(_NEGATION_RE.search(text_a.lower()))
    neg_b = bool(_NEGATION_RE.search(text_b.lower()))
    if neg_a != neg_b:
        return "negation"
    return None


@dataclass(frozen=True)
class QaResult:
    question: str
    abstained: bool
    action: str
    answer: str
    evidence_score: float
    coverage: float
    rounds: int
    decision_source: str
    requirements: list[RequirementResult]
    missing_requirements: list[str]
    citations: list[CitationData]
    conflicts: list[ConflictData]


@dataclass(frozen=True)
class _Attempt:
    round_number: int
    query_text: str
    chunk_ids: list[str]


class HeuristicEvidenceChecker:
    """Lexical evidence check: fraction of requirement content tokens covered
    by the best retrieved chunk. Deterministic and dependency-free; also the
    fallback whenever Kev is unavailable."""

    def check(self, question: str, chunks: list[ChunkData]) -> EvidenceResult:
        question_tokens = content_tokens(question)
        if not question_tokens or not chunks:
            return EvidenceResult(score=0.0, source="heuristic")
        best = 0.0
        for chunk in chunks:
            covered = question_tokens & set(tokenize(chunk.text))
            best = max(best, len(covered) / len(question_tokens))
        return EvidenceResult(score=best, source="heuristic")


def _split_list(text: str) -> list[str]:
    parts = text.replace(" and ", ", ").split(",")
    return [part.strip() for part in parts if part.strip()]


class HeuristicRequirementDecomposer:
    """Rule-based decomposition: comparison questions expand per item/aspect,
    multi-clause questions split on 'and', everything else stays one
    requirement. Deterministic fallback for the LLM decomposer."""

    def decompose(self, question: str) -> list[str]:
        cleaned = question.strip().rstrip("?.")
        match = re.match(r"compare\s+(.+?)\s+(?:of|between)\s+(.+)$", cleaned, re.IGNORECASE)
        if match:
            aspects_raw = re.sub(r"^the\s+", "", match.group(1).strip(), flags=re.IGNORECASE)
            aspects = _split_list(aspects_raw)
            items = _split_list(match.group(2))
            if aspects and len(items) >= 2:
                return [f"{aspect} of {item}" for item in items for aspect in aspects][:8]
        match = re.match(r"compare\s+(.+)$", cleaned, re.IGNORECASE)
        if match:
            items = _split_list(match.group(1))
            if len(items) >= 2:
                return items[:8]
        parts = [part.strip() for part in re.split(r",?\s+and\s+", cleaned) if part.strip()]
        if len(parts) >= 2 and all(len(part.split()) >= 3 for part in parts):
            return parts[:6]
        return [cleaned]


class QaService:
    def __init__(
        self,
        repository: DocumentRepository,
        qa_repository: QaRepository,
        retrieval: RetrievalPort,
        evidence_checker: EvidenceCheckerPort,
        fallback_checker: EvidenceCheckerPort,
        decomposer: RequirementDecomposerPort,
        fallback_decomposer: RequirementDecomposerPort,
        llm: LlmPort | None,
        evidence_threshold: float,
        max_rounds: int,
    ) -> None:
        self._repository = repository
        self._qa_repository = qa_repository
        self._retrieval = retrieval
        self._evidence_checker = evidence_checker
        self._fallback_checker = fallback_checker
        self._decomposer = decomposer
        self._fallback_decomposer = fallback_decomposer
        self._llm = llm
        self._evidence_threshold = evidence_threshold
        self._max_rounds = max(1, max_rounds)

    def ask_question(self, question: str, document_id: str | None) -> QaResult:
        if document_id is not None and self._repository.get_document(document_id) is None:
            raise NotFoundError(f"Document '{document_id}' was not found")

        chunks = [
            ChunkData(
                chunk_id=chunk.id,
                document_id=chunk.document_id,
                filename=chunk.document.filename if chunk.document is not None else "",
                chunk_index=chunk.chunk_index,
                page_number=chunk.page_number,
                text=chunk.text,
                embedding=self._unpack_embedding(chunk),
            )
            for chunk in self._repository.list_chunks(document_id)
        ]

        requirements = self._decompose(question)
        seen: list[set[str]] = [set() for _ in requirements]
        evidence: list[list[ChunkData]] = [[] for _ in requirements]
        scores = [0.0] * len(requirements)
        sources = ["heuristic"] * len(requirements)
        attempts: list[_Attempt] = []
        rounds_used = 0
        action = "ABSTAIN"

        for round_number in range(1, self._max_rounds + 1):
            rounds_used = round_number
            progress = False
            for index, requirement in enumerate(requirements):
                limit = _FIRST_ROUND_LIMIT if round_number == 1 else _EXPANDED_LIMIT
                query_text = requirement if round_number == 1 else f"{question} {requirement}"
                retrieved = self._retrieval.search(query_text, chunks, limit=limit)
                attempts.append(
                    _Attempt(
                        round_number=round_number,
                        query_text=query_text,
                        chunk_ids=[item.chunk.chunk_id for item in retrieved],
                    )
                )
                new_chunks = [
                    item.chunk for item in retrieved if item.chunk.chunk_id not in seen[index]
                ]
                if new_chunks:
                    progress = True
                    seen[index].update(chunk.chunk_id for chunk in new_chunks)
                    evidence[index].extend(new_chunks)
                evidence_result = self._check_evidence(requirement, evidence[index][:5])
                scores[index] = evidence_result.score
                sources[index] = evidence_result.source

            if all(score >= self._evidence_threshold for score in scores):
                action = "ANSWER"
                break
            if round_number == self._max_rounds or not progress:
                action = "ABSTAIN"
                break
            # Otherwise RETRIEVE MORE: next round expands the search for the
            # uncovered requirements only (covered ones keep their evidence).

        covered_flags = [score >= self._evidence_threshold for score in scores]
        coverage = sum(covered_flags) / len(requirements) if requirements else 0.0
        confidence = min(scores) if scores else 0.0
        decision_source = "kev" if "kev" in sources else "heuristic"
        missing = [
            requirement
            for requirement, covered in zip(requirements, covered_flags, strict=True)
            if not covered
        ]

        requirement_results: list[RequirementResult] = []
        global_citations: list[CitationData] = []
        seen_citations: set[str] = set()
        for index, requirement in enumerate(requirements):
            citations = (
                [self._citation(chunk) for chunk in evidence[index][:_CITATIONS_PER_REQUIREMENT]]
                if covered_flags[index]
                else []
            )
            requirement_results.append(
                RequirementResult(
                    text=requirement,
                    covered=covered_flags[index],
                    evidence_score=scores[index],
                    citations=citations,
                )
            )
            for citation in citations:
                if citation.chunk_id not in seen_citations:
                    seen_citations.add(citation.chunk_id)
                    global_citations.append(citation)

        if action == "ANSWER":
            answer = self._generate_answer(question, requirements, evidence, covered_flags)
            final_citations = global_citations
        else:
            missing_text = "; ".join(missing) if missing else "required information"
            answer = (
                "I don't know based on the provided documents. "
                f"Missing information: {missing_text}."
            )
            final_citations = []

        conflicts = detect_conflicts(requirements, evidence)
        result = QaResult(
            question=question,
            abstained=action == "ABSTAIN",
            action=action,
            answer=answer,
            evidence_score=confidence,
            coverage=coverage,
            rounds=rounds_used,
            decision_source=decision_source,
            requirements=requirement_results,
            missing_requirements=missing,
            citations=final_citations,
            conflicts=conflicts,
        )
        self._persist(
            result, document_id, confidence, requirements, covered_flags, scores, attempts
        )
        return result

    @staticmethod
    def _unpack_embedding(chunk: object) -> list[float] | None:
        record = getattr(chunk, "embedding_record", None)
        if record is None:
            return None
        try:
            return list(struct.unpack(f"<{record.dim}f", record.vector))
        except (struct.error, TypeError, AttributeError):
            return None

    def _decompose(self, question: str) -> list[str]:
        try:
            requirements = self._decomposer.decompose(question)
        except Exception:
            logger.warning("Requirement decomposer failed; using heuristic", exc_info=True)
            requirements = []
        cleaned = [req.strip() for req in requirements if req.strip()]
        return cleaned[:8] if cleaned else self._fallback_decomposer.decompose(question)

    def _check_evidence(self, requirement: str, chunks: list[ChunkData]) -> EvidenceResult:
        try:
            return self._evidence_checker.check(requirement, chunks)
        except Exception:
            logger.warning(
                "Evidence checker %s failed; falling back to heuristic",
                type(self._evidence_checker).__name__,
                exc_info=True,
            )
            return self._fallback_checker.check(requirement, chunks)

    def _generate_answer(
        self,
        question: str,
        requirements: list[str],
        evidence: list[list[ChunkData]],
        covered_flags: list[bool],
    ) -> str:
        contexts: list[str] = []
        seen_ids: set[str] = set()
        for index, covered in enumerate(covered_flags):
            if not covered:
                continue
            for chunk in evidence[index][:_CITATIONS_PER_REQUIREMENT]:
                if chunk.chunk_id not in seen_ids:
                    seen_ids.add(chunk.chunk_id)
                    contexts.append(chunk.text)
        if self._llm is not None:
            generated = self._llm.generate_answer(question, contexts)
            # A refusal here contradicts the coverage decision (evidence was
            # judged sufficient) — treat it as an LLM failure and extract.
            if generated and not generated.lower().startswith("i don't know"):
                return generated
        sentences: list[str] = []
        for index, requirement in enumerate(requirements):
            if not covered_flags[index]:
                continue
            sentence = self._best_sentence(requirement, evidence[index])
            if sentence:
                sentences.append(sentence)
        if sentences:
            return " ".join(sentences)
        return " ".join(contexts[0].split())[:500] if contexts else ""

    @staticmethod
    def _best_sentence(requirement: str, chunks: list[ChunkData]) -> str:
        tokens = content_tokens(requirement)
        best_text = ""
        best_overlap = 0
        for chunk in chunks:
            for sentence in _SENTENCE_RE.split(" ".join(chunk.text.split())):
                overlap = len(tokens & set(tokenize(sentence)))
                if overlap > best_overlap:
                    best_overlap = overlap
                    best_text = sentence.strip()
        return best_text

    @staticmethod
    def _citation(chunk: ChunkData) -> CitationData:
        excerpt = " ".join(chunk.text.split())[:240]
        return CitationData(
            document_id=chunk.document_id,
            filename=chunk.filename,
            chunk_id=chunk.chunk_id,
            chunk_index=chunk.chunk_index,
            page_number=chunk.page_number,
            excerpt=excerpt,
        )

    @staticmethod
    def _claim_dict(claim: ClaimData) -> dict[str, object]:
        return {
            "text": claim.text,
            "document_id": claim.chunk.document_id,
            "filename": claim.chunk.filename,
            "chunk_id": claim.chunk.chunk_id,
            "chunk_index": claim.chunk.chunk_index,
            "page_number": claim.chunk.page_number,
        }

    def list_recent_queries(self, limit: int = 10) -> list[QueryRecord]:
        return list(self._qa_repository.list_recent_queries(limit=limit))

    def _persist(
        self,
        result: QaResult,
        document_id: str | None,
        confidence: float,
        requirements: list[str],
        covered_flags: list[bool],
        scores: list[float],
        attempts: list[_Attempt],
    ) -> None:
        try:
            self._qa_repository.save_query(
                question=result.question,
                document_id=document_id,
                action=result.action,
                decision_source=result.decision_source,
                confidence=confidence,
                coverage=result.coverage,
                rounds=result.rounds,
                answer=result.answer,
                requirements=[
                    RequirementOutcomeData(text=text, covered=covered, evidence_score=score)
                    for text, covered, score in zip(
                        requirements, covered_flags, scores, strict=True
                    )
                ],
                attempts=[
                    RetrievalAttemptData(
                        round_number=attempt.round_number,
                        query_text=attempt.query_text,
                        chunk_ids=attempt.chunk_ids,
                    )
                    for attempt in attempts
                ],
                conflicts=[
                    ConflictOutcomeData(
                        requirement_text=conflict.requirement_text,
                        conflict_type=conflict.conflict_type,
                        claim_a=self._claim_dict(conflict.claim_a),
                        claim_b=self._claim_dict(conflict.claim_b),
                    )
                    for conflict in result.conflicts
                ],
            )
            self._qa_repository.commit()
        except Exception:
            logger.warning("Could not persist query record", exc_info=True)
