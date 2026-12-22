"""Hybrid retrieval adapter: BM25 + semantic (FAISS) fused with RRF.

Mode is configuration, which is what makes the §6 baselines one-line
switches: ``bm25`` (keyword only), ``semantic`` (vectors only), or
``hybrid`` (Reciprocal Rank Fusion of both). Semantic search builds a flat
FAISS index per query from the stored chunk vectors — exact search, right
sized for this corpus; it falls back to numpy cosine if FAISS is absent and
to BM25-only if embeddings are unavailable, so retrieval never hard-fails.
"""

import logging

from app.services.ports import ChunkData, EmbeddingPort, RetrievalPort, RetrievedChunk

logger = logging.getLogger(__name__)

_RRF_K = 60


class HybridRetrievalAdapter:
    def __init__(
        self,
        bm25: RetrievalPort,
        embedding_port: EmbeddingPort | None,
        mode: str = "hybrid",
    ) -> None:
        self._bm25 = bm25
        self._embeddings = embedding_port
        self._mode = mode.lower()

    def search(self, query: str, chunks: list[ChunkData], limit: int) -> list[RetrievedChunk]:
        if not chunks or limit <= 0:
            return []
        internal_limit = min(len(chunks), max(limit * 3, 10))

        bm25_ranked: list[RetrievedChunk] = []
        if self._mode in {"hybrid", "bm25"}:
            bm25_ranked = self._bm25.search(query, chunks, limit=internal_limit)

        semantic_ranked: list[RetrievedChunk] = []
        if self._mode in {"hybrid", "semantic"} and self._embeddings is not None:
            semantic_ranked = self._semantic_search(query, chunks, internal_limit)

        if self._mode == "bm25":
            return bm25_ranked[:limit]
        if self._mode == "semantic":
            return semantic_ranked[:limit]
        if not semantic_ranked:
            return bm25_ranked[:limit]

        fused: dict[str, tuple[ChunkData, float]] = {}
        for ranked in (bm25_ranked, semantic_ranked):
            for rank, item in enumerate(ranked, start=1):
                chunk_id = item.chunk.chunk_id
                score = 1.0 / (_RRF_K + rank)
                if chunk_id in fused:
                    existing_chunk, existing_score = fused[chunk_id]
                    fused[chunk_id] = (existing_chunk, existing_score + score)
                else:
                    fused[chunk_id] = (item.chunk, score)
        results = [RetrievedChunk(chunk=chunk, score=score) for chunk, score in fused.values()]
        results.sort(key=lambda item: item.score, reverse=True)
        return results[:limit]

    def _semantic_search(
        self, query: str, chunks: list[ChunkData], limit: int
    ) -> list[RetrievedChunk]:
        try:
            query_vector = self._embeddings.embed_query(query)  # type: ignore[union-attr]
        except Exception:
            logger.warning("Query embedding failed; semantic search skipped", exc_info=True)
            return []
        dim = len(query_vector)
        candidates = [
            chunk for chunk in chunks if chunk.embedding is not None and len(chunk.embedding) == dim
        ]
        if not candidates:
            return []
        order = self._faiss_order(query_vector, candidates, limit)
        if order is None:
            order = self._numpy_order(query_vector, candidates, limit)
        return [
            RetrievedChunk(chunk=candidates[index], score=0.0)
            for index in order
            if 0 <= index < len(candidates)
        ]

    @staticmethod
    def _faiss_order(
        query_vector: list[float], candidates: list[ChunkData], limit: int
    ) -> list[int] | None:
        try:
            import faiss
            import numpy as np
        except ImportError:
            return None
        matrix = np.asarray([chunk.embedding for chunk in candidates], dtype="float32")
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0.0] = 1.0
        matrix = matrix / norms
        query = np.asarray([query_vector], dtype="float32")
        query_norm = float(np.linalg.norm(query))
        if query_norm > 0.0:
            query = query / query_norm
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        scores, indices = index.search(query, min(limit, len(candidates)))
        return [int(i) for i in indices[0] if i >= 0]

    @staticmethod
    def _numpy_order(
        query_vector: list[float], candidates: list[ChunkData], limit: int
    ) -> list[int]:
        import numpy as np

        matrix = np.asarray([chunk.embedding for chunk in candidates], dtype="float32")
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0.0] = 1.0
        scores = (matrix / norms) @ (
            np.asarray(query_vector, dtype="float32") / (np.linalg.norm(query_vector) or 1.0)
        )
        return [int(i) for i in np.argsort(-scores)[:limit]]
