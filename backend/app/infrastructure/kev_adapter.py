"""Kev decision-model adapter (evidence-support scoring over HTTP).

Kev (github.com/jaredpalmer/kev) is a local decision model: it never writes
text, it returns calibrated probabilities. Here it answers one typed yes/no
question — "does this evidence support answering the question?" — over the
retrieved chunks as its document state. Any failure raises RuntimeError so
the QA service can fall back to the built-in heuristic checker; the project
must work with or without a Kev server.
"""

import json
import urllib.error
import urllib.request

from app.services.ports import ChunkData, EvidenceResult

_MAX_STATE_CHARS = 12_000


class KevEvidenceAdapter:
    def __init__(self, base_url: str, timeout_seconds: float = 30.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds

    def check(self, question: str, chunks: list[ChunkData]) -> EvidenceResult:
        state = "\n\n".join(chunk.text for chunk in chunks)[:_MAX_STATE_CHARS]
        payload = {
            "model": "kev-latest",
            "state": state,
            "questions": {
                "supported": {
                    "type": "noul",
                    "instructions": (f"Does the document provide information about: {question}?"),
                }
            },
        }
        request = urllib.request.Request(
            f"{self._base_url}/v1/systemone",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise RuntimeError("Kev server unreachable") from exc
        try:
            probability = float(body["answers"]["supported"]["noul"])
        except (KeyError, TypeError, ValueError) as exc:
            raise RuntimeError("Malformed Kev response") from exc
        return EvidenceResult(score=max(0.0, min(1.0, probability)), source="kev")
