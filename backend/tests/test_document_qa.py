"""Unit + integration tests for document upload and evidence-aware QA."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.database.models import Base
from app.database.session import get_db
from app.infrastructure.bm25_adapter import Bm25RetrievalAdapter
from app.main import create_app
from app.services.document_service import chunk_pages
from app.services.ports import ChunkData
from app.services.qa_service import HeuristicEvidenceChecker

SAMPLE_TEXT = (
    "The Eiffel Tower is located in Paris, France. "
    "It was completed in 1889 and is 330 metres tall.\n\n"
    "Photosynthesis is the process by which green plants use sunlight "
    "to make food from carbon dioxide and water."
)


def _chunk(chunk_id: str, text: str, embedding: list[float] | None = None) -> ChunkData:
    return ChunkData(
        chunk_id=chunk_id,
        document_id="doc-1",
        filename="sample.txt",
        chunk_index=0,
        page_number=None,
        text=text,
        embedding=embedding,
    )


def test_bm25_ranks_relevant_chunk_first():
    chunks = [
        _chunk("1", "Photosynthesis converts sunlight into chemical energy in plants."),
        _chunk("2", "The Eiffel Tower in Paris was completed in 1889."),
    ]
    results = Bm25RetrievalAdapter().search("Where is the Eiffel Tower?", chunks, limit=2)
    assert results[0].chunk.chunk_id == "2"


def test_chunk_pages_preserves_page_numbers_and_bounds_size():
    long_page = " ".join(f"word{i}" for i in range(500))
    chunks = chunk_pages([long_page, "second page text"])
    assert len(chunks) > 2
    assert all(len(text.split()) <= 180 for text, _ in chunks)
    assert chunks[-1] == ("second page text", 2)


def test_heuristic_evidence_checker_scores_coverage():
    checker = HeuristicEvidenceChecker()
    supported = checker.check(
        "Where is the Eiffel Tower located?",
        [_chunk("1", "The Eiffel Tower is located in Paris, France.")],
    )
    assert supported.score == pytest.approx(1.0)
    unsupported = checker.check(
        "What is the capital of Mars?", [_chunk("1", "The Eiffel Tower is in Paris.")]
    )
    assert unsupported.score == 0.0


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch, tmp_path) -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Generator[Session, None, None]:
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    # Deterministic answers in tests: no local LLM server involved.
    monkeypatch.setattr(
        "app.api.deps.get_settings",
        lambda: Settings(
            llm_enabled=False,
            retrieval_mode="bm25",
            upload_dir=str(tmp_path / "uploads"),
        ),
    )

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client


def test_upload_then_answerable_question_returns_cited_answer(client: TestClient):
    upload = client.post(
        "/documents",
        files={"file": ("sample.txt", SAMPLE_TEXT.encode("utf-8"), "text/plain")},
    )
    assert upload.status_code == 201
    document = upload.json()
    assert document["filename"] == "sample.txt"
    assert document["chunk_count"] >= 1

    listed = client.get("/documents")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    response = client.post("/ask", json={"question": "Where is the Eiffel Tower located?"})
    assert response.status_code == 200
    body = response.json()
    assert body["abstained"] is False
    assert "Paris" in body["answer"]
    assert body["evidence_score"] >= 0.35
    assert body["decision_source"] == "heuristic"
    assert body["citations"]
    assert body["citations"][0]["filename"] == "sample.txt"


def test_unanswerable_question_abstains(client: TestClient):
    upload = client.post(
        "/documents",
        files={"file": ("sample.txt", SAMPLE_TEXT.encode("utf-8"), "text/plain")},
    )
    assert upload.status_code == 201

    response = client.post("/ask", json={"question": "What is the capital city of Mars colony?"})
    assert response.status_code == 200
    body = response.json()
    assert body["abstained"] is True
    assert body["citations"] == []
    assert "don't know" in body["answer"].lower()


def test_unsupported_file_type_is_rejected(client: TestClient):
    response = client.post(
        "/documents", files={"file": ("evil.exe", b"MZ", "application/octet-stream")}
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_ask_with_unknown_document_id_is_404(client: TestClient):
    response = client.post("/ask", json={"question": "Anything?", "document_id": "missing-id"})
    assert response.status_code == 404


def test_kev_adapter_parses_probability(monkeypatch: pytest.MonkeyPatch):
    import io
    import json

    import app.infrastructure.kev_adapter as kev_module

    seen: dict = {}

    class FakeResponse(io.BytesIO):
        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, *args: object) -> None:
            return None

    def fake_urlopen(request, timeout=None):  # noqa: ANN001, ANN202
        seen["body"] = json.loads(request.data.decode("utf-8"))
        payload = {"answers": {"supported": {"type": "noul", "noul": 0.87}}}
        return FakeResponse(json.dumps(payload).encode("utf-8"))

    monkeypatch.setattr(kev_module.urllib.request, "urlopen", fake_urlopen)
    adapter = kev_module.KevEvidenceAdapter("http://localhost:8008")
    result = adapter.check("the location of the Eiffel Tower", [_chunk("1", "Paris.")])

    assert result.score == 0.87
    assert result.source == "kev"
    instructions = seen["body"]["questions"]["supported"]["instructions"]
    assert "provide information about" in instructions


class _FakeEmbeddingPort:
    def __init__(self, vector: list[float]) -> None:
        self._vector = vector

    def embed_query(self, query: str) -> list[float]:
        return self._vector

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._vector for _ in texts]


def _hybrid_chunks() -> list[ChunkData]:
    return [
        _chunk("1", "automobile car vehicle road travel", embedding=[1.0, 0.0]),
        _chunk("2", "banana fruit yellow tropical snack", embedding=[0.0, 1.0]),
        _chunk("3", "car car car engine motor", embedding=[0.7, 0.7]),
    ]


def test_hybrid_rrf_fuses_bm25_and_semantic():
    from app.infrastructure.hybrid_adapter import HybridRetrievalAdapter

    adapter = HybridRetrievalAdapter(
        Bm25RetrievalAdapter(), _FakeEmbeddingPort([1.0, 0.0]), mode="hybrid"
    )
    results = adapter.search("car", _hybrid_chunks(), limit=2)
    assert {item.chunk.chunk_id for item in results} == {"1", "3"}


def test_semantic_mode_finds_matches_bm25_misses():
    from app.infrastructure.hybrid_adapter import HybridRetrievalAdapter

    adapter = HybridRetrievalAdapter(
        Bm25RetrievalAdapter(), _FakeEmbeddingPort([1.0, 0.0]), mode="semantic"
    )
    results = adapter.search("vehicle travel", _hybrid_chunks(), limit=1)
    assert results[0].chunk.chunk_id == "1"


def test_bm25_mode_never_calls_embeddings():
    from app.infrastructure.hybrid_adapter import HybridRetrievalAdapter

    class ExplodingPort:
        def embed_query(self, query: str) -> list[float]:
            raise AssertionError("embeddings must not be called in bm25 mode")

        def embed_texts(self, texts: list[str]) -> list[list[float]]:
            raise AssertionError("embeddings must not be called in bm25 mode")

    adapter = HybridRetrievalAdapter(Bm25RetrievalAdapter(), ExplodingPort(), mode="bm25")  # type: ignore[arg-type]
    results = adapter.search("car", _hybrid_chunks(), limit=2)
    assert [item.chunk.chunk_id for item in results] == ["3", "1"]


def _fake_ollama_urlopen(payload: dict):
    import io
    import json

    class FakeResponse(io.BytesIO):
        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, *args: object) -> None:
            return None

    def fake_urlopen(request, timeout=None):  # noqa: ANN001, ANN202
        return FakeResponse(json.dumps(payload).encode("utf-8"))

    return fake_urlopen


def test_ollama_llm_adapter_parses_response(monkeypatch: pytest.MonkeyPatch):
    import app.infrastructure.ollama_adapter as ollama_module

    monkeypatch.setattr(
        ollama_module.urllib.request,
        "urlopen",
        _fake_ollama_urlopen({"response": "Paris."}),
    )
    adapter = ollama_module.OllamaLlmAdapter("http://localhost:11434", "qwen2.5:3b")
    assert adapter.generate_answer("Where?", ["evidence"]) == "Paris."


def test_ollama_decomposer_parses_json_array(monkeypatch: pytest.MonkeyPatch):
    import app.infrastructure.ollama_adapter as ollama_module

    monkeypatch.setattr(
        ollama_module.urllib.request,
        "urlopen",
        _fake_ollama_urlopen({"response": '["advantages of RAG", "limitations of RAG"]'}),
    )
    decomposer = ollama_module.OllamaRequirementDecomposer("http://localhost:11434", "qwen2.5:3b")
    assert decomposer.decompose("Compare RAG") == [
        "advantages of RAG",
        "limitations of RAG",
    ]


def test_auto_categorize_uses_filename_and_content():
    from app.services.document_service import auto_categorize

    assert auto_categorize("assignment1.txt", "Some questions to solve") == "Assignments"
    assert (
        auto_categorize("paper.txt", "Abstract — this journal paper studies...")
        == "Research Papers"
    )
    assert (
        auto_categorize("data.txt", "Observations from the laboratory experiment") == "Lab Records"
    )
    assert auto_categorize("notes.txt", "The Eiffel Tower is in Paris") == "General Documents"


def test_storage_adapter_rejects_path_traversal(tmp_path) -> None:
    from app.errors.app_error import ValidationAppError
    from app.infrastructure.file_storage_adapter import LocalFileStorageAdapter

    adapter = LocalFileStorageAdapter(str(tmp_path))
    with pytest.raises(ValidationAppError):
        adapter.save("../evil", "x.txt", b"hi")
    relative = adapter.save("doc-1", "notes.txt", b"hello")
    assert adapter.read(relative) == b"hello"


def test_file_management_flow(client: TestClient):
    upload = client.post(
        "/documents",
        files={"file": ("sample.txt", SAMPLE_TEXT.encode("utf-8"), "text/plain")},
    )
    assert upload.status_code == 201
    document = upload.json()
    doc_id = document["id"]
    assert document["category"] == "General Documents"
    assert document["folder_id"] is not None

    folder = client.post("/folders", json={"name": "Thesis Chapter"})
    assert folder.status_code == 201
    folder_id = folder.json()["id"]

    updated = client.patch(
        f"/documents/{doc_id}", json={"folder_id": folder_id, "category": "Reports"}
    )
    assert updated.status_code == 200
    assert updated.json()["folder_id"] == folder_id
    assert updated.json()["category"] == "Reports"

    assert client.get("/documents", params={"folder_id": folder_id}).json()["total"] == 1
    assert client.get("/documents", params={"category": "Reports"}).json()["total"] == 1
    assert client.get("/documents", params={"q": "sample"}).json()["total"] == 1
    assert client.get("/documents", params={"q": "nomatch"}).json()["total"] == 0

    preview = client.get(f"/documents/{doc_id}/preview", params={"page": 1})
    assert preview.status_code == 200
    assert "Eiffel Tower" in preview.json()["text"]
    assert client.get(f"/documents/{doc_id}/preview", params={"page": 9}).status_code == 422

    download = client.get(f"/documents/{doc_id}/download")
    assert download.status_code == 200
    assert download.content == SAMPLE_TEXT.encode("utf-8")

    reindexed = client.post(f"/documents/{doc_id}/reindex")
    assert reindexed.status_code == 200
    assert reindexed.json()["chunk_count"] >= 1

    renamed = client.patch(f"/folders/{folder_id}", json={"name": "Thesis Draft"})
    assert renamed.json()["name"] == "Thesis Draft"

    assert client.delete(f"/folders/{folder_id}").status_code == 204
    assert client.get(f"/documents/{doc_id}").json()["folder_id"] is None

    assert client.delete(f"/documents/{doc_id}").status_code == 204
    assert client.get(f"/documents/{doc_id}").status_code == 404
    assert client.get(f"/documents/{doc_id}/download").status_code == 404


def test_detect_conflicts_numeric_mismatch():
    from app.services.qa_service import detect_conflicts

    chunks_a = [_chunk("a", "The experiment resulted in a temperature of 100 degrees.")]
    chunks_b = [_chunk("b", "The experiment resulted in a temperature of 80 degrees.")]
    conflicts = detect_conflicts(["temperature of the experiment"], [chunks_a[0:1] + chunks_b[0:1]])
    assert len(conflicts) == 1
    assert conflicts[0].conflict_type == "numeric"
    texts = {conflicts[0].claim_a.text, conflicts[0].claim_b.text}
    assert any("100" in text for text in texts)
    assert any("80" in text for text in texts)


def test_detect_conflicts_none_when_agreeing():
    from app.services.qa_service import detect_conflicts

    chunks = [
        _chunk("a", "The experiment resulted in a temperature of 100 degrees."),
        _chunk("b", "The experiment resulted in a temperature of 100 degrees."),
    ]
    assert detect_conflicts(["temperature of the experiment"], [chunks]) == []


def test_conflicting_documents_surface_conflict(client: TestClient):
    doc_a = "The experiment resulted in a temperature of 100 degrees Celsius."
    doc_b = "The experiment resulted in a temperature of 80 degrees Celsius."
    assert (
        client.post(
            "/documents",
            files={"file": ("exp-a.txt", doc_a.encode("utf-8"), "text/plain")},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/documents",
            files={"file": ("exp-b.txt", doc_b.encode("utf-8"), "text/plain")},
        ).status_code
        == 201
    )

    response = client.post(
        "/ask", json={"question": "What temperature did the experiment result in?"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["conflicts"], body
    conflict = body["conflicts"][0]
    claim_texts = {conflict["claim_a"]["text"], conflict["claim_b"]["text"]}
    assert any("100" in text for text in claim_texts)
    assert any("80" in text for text in claim_texts)

    queries = client.get("/queries", params={"limit": 5})
    assert queries.status_code == 200
    assert queries.json()["total"] >= 1
    assert queries.json()["items"][0]["action"] in {"ANSWER", "ABSTAIN"}


def test_openapi_declares_document_qa_paths():
    schema = create_app().openapi()
    assert schema["paths"]["/documents"]["post"]["operationId"] == "uploadDocument"
    assert schema["paths"]["/ask"]["post"]["operationId"] == "askQuestion"


def test_heuristic_decomposer_expands_comparison():
    from app.services.qa_service import HeuristicRequirementDecomposer

    result = HeuristicRequirementDecomposer().decompose(
        "Compare the advantages and limitations of RAG, GraphRAG and Self-RAG."
    )
    assert set(result) == {
        "advantages of RAG",
        "limitations of RAG",
        "advantages of GraphRAG",
        "limitations of GraphRAG",
        "advantages of Self-RAG",
        "limitations of Self-RAG",
    }


def test_heuristic_decomposer_keeps_simple_question_whole():
    from app.services.qa_service import HeuristicRequirementDecomposer

    assert HeuristicRequirementDecomposer().decompose("Where is the Eiffel Tower located?") == [
        "Where is the Eiffel Tower located"
    ]


class _FakeQaRepository:
    def __init__(self) -> None:
        self.saved: dict = {}

    def save_query(self, **kwargs: object) -> None:
        self.saved = kwargs

    def commit(self) -> None:
        return None


def _fake_document_repo(chunk_texts: list[str]):
    from types import SimpleNamespace

    class FakeRepo:
        def get_document(self, document_id: str) -> None:
            return None

        def list_chunks(self, document_id: str | None) -> list:
            document = SimpleNamespace(filename="fake.txt")
            return [
                SimpleNamespace(
                    id=f"chunk-{index}",
                    document_id="doc-1",
                    document=document,
                    chunk_index=index,
                    page_number=None,
                    text=text,
                )
                for index, text in enumerate(chunk_texts)
            ]

    return FakeRepo()


def _scripted_retrieval():
    from app.services.ports import RetrievedChunk

    class ScriptedRetrieval:
        def search(self, query: str, chunks: list, limit: int) -> list:
            pool = chunks if limit >= 5 else chunks[:1]
            return [RetrievedChunk(chunk=chunk, score=1.0) for chunk in pool[:limit]]

    return ScriptedRetrieval()


def _make_qa_service(repo, qa_repo) -> object:
    from app.services.qa_service import (
        HeuristicRequirementDecomposer,
        QaService,
    )

    return QaService(
        repository=repo,
        qa_repository=qa_repo,
        retrieval=_scripted_retrieval(),
        evidence_checker=HeuristicEvidenceChecker(),
        fallback_checker=HeuristicEvidenceChecker(),
        decomposer=HeuristicRequirementDecomposer(),
        fallback_decomposer=HeuristicRequirementDecomposer(),
        llm=None,
        evidence_threshold=0.35,
        max_rounds=3,
    )


def test_adaptive_loop_retrieves_more_until_covered():
    qa_repo = _FakeQaRepository()
    service = _make_qa_service(
        _fake_document_repo(
            [
                "Italian cooking recipes for pasta and pizza at home.",
                "The Eiffel Tower is located in Paris, France.",
            ]
        ),
        qa_repo,
    )
    result = service.ask_question("Where is the Eiffel Tower located?", None)  # type: ignore[attr-defined]
    assert result.action == "ANSWER"
    assert result.rounds >= 2
    assert result.coverage == 1.0
    assert "Paris" in result.answer
    assert qa_repo.saved["action"] == "ANSWER"
    assert qa_repo.saved["rounds"] >= 2


def test_loop_abstains_when_no_progress(client: TestClient):
    # integration-level: covered + missing requirements in one comparison
    upload = client.post(
        "/documents",
        files={"file": ("sample.txt", SAMPLE_TEXT.encode("utf-8"), "text/plain")},
    )
    assert upload.status_code == 201

    covered = client.post("/ask", json={"question": "Compare the Eiffel Tower and photosynthesis"})
    assert covered.status_code == 200
    body = covered.json()
    assert body["action"] == "ANSWER"
    assert body["coverage"] == 1.0
    assert len(body["requirements"]) == 2
    assert all(req["covered"] for req in body["requirements"])

    missing = client.post("/ask", json={"question": "Compare the Eiffel Tower and the Mars colony"})
    assert missing.status_code == 200
    body = missing.json()
    assert body["action"] == "ABSTAIN"
    assert body["abstained"] is True
    assert any("Mars" in req for req in body["missing_requirements"])
