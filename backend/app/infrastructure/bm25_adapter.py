"""BM25 lexical retrieval adapter (pure stdlib).

Right-sized for this project's scale (hundreds to a few thousand chunks):
scoring is linear in corpus size and needs no external index or model
download, so the system works offline on a laptop. A dense/FAISS adapter can
replace this behind RetrievalPort later without touching services.
"""

import math
from collections import Counter

from app.services.ports import ChunkData, RetrievedChunk
from app.utils.tokenizer import tokenize


class Bm25RetrievalAdapter:
    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self._k1 = k1
        self._b = b

    def search(self, query: str, chunks: list[ChunkData], limit: int) -> list[RetrievedChunk]:
        if not chunks or limit <= 0:
            return []
        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        doc_tokens = [tokenize(chunk.text) for chunk in chunks]
        doc_freqs = [Counter(tokens) for tokens in doc_tokens]
        avg_len = sum(len(tokens) for tokens in doc_tokens) / len(doc_tokens) or 1.0
        doc_freq = Counter(token for tokens in doc_tokens for token in set(tokens))
        n_docs = len(chunks)

        def idf(term: str) -> float:
            df = doc_freq.get(term, 0)
            return math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))

        scored: list[RetrievedChunk] = []
        for chunk, tokens, freqs in zip(chunks, doc_tokens, doc_freqs, strict=True):
            length = len(tokens)
            norm = 1.0 - self._b + self._b * (length / avg_len)
            score = 0.0
            for term in query_tokens:
                tf = freqs.get(term, 0)
                if tf:
                    score += idf(term) * (tf * (self._k1 + 1.0)) / (tf + self._k1 * norm)
            if score > 0.0:
                scored.append(RetrievedChunk(chunk=chunk, score=score))
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:limit]
