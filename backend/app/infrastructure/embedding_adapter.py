"""CPU embedding adapter (fastembed/ONNX, BGE-small).

Chosen over a torch-based stack to fit a 4GB-VRAM laptop: embeddings run on
CPU via ONNX with a ~130MB model, leaving VRAM free for Kev/Ollama. The
model downloads once into the HF cache and then works offline. The model is
loaded lazily on first use — never at import time.
"""

import os

# Windows cannot create the symlinks huggingface_hub uses by default
# (WinError 1314 without Developer Mode); copying files works instead.
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS", "1")

from typing import Any


class FastEmbedAdapter:
    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5") -> None:
        self._model_name = model_name
        self._model: Any = None

    def _load(self) -> Any:
        if self._model is None:
            from fastembed import TextEmbedding

            self._model = TextEmbedding(model_name=self._model_name)
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._load().embed(texts)
        return [[float(value) for value in vector] for vector in vectors]

    def embed_query(self, query: str) -> list[float]:
        return self.embed_texts([query])[0]
