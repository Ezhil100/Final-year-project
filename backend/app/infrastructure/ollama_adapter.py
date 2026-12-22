"""Ollama LLM adapter (local answer generation).

Calls a local Ollama server with stdlib urllib — no SDK dependency. Any
failure (server down, timeout, bad response) returns None so the QA service
falls back to extractive answering and the project always works.
"""

import json
import urllib.error
import urllib.request

_PROMPT_TEMPLATE = """Answer the question strictly from the evidence passages below.

Rules:
- Use only information found in the evidence. Do not add outside knowledge.
- Answer every part of the question. For comparison questions, state what the \
evidence says about each topic being compared.
- Evidence about a topic counts even when it is phrased differently from the \
question — do not refuse if relevant information is present.
- If evidence passages disagree with each other, mention both positions and \
their sources instead of choosing one.
- Only if the evidence contains no relevant information at all, reply exactly \
"I don't know based on the provided documents."

Evidence:
{contexts}

Question: {question}"""


# One shared context size: Ollama reloads the model whenever num_ctx changes
# between calls, which otherwise adds tens of seconds per request.
NUM_CTX = 4096


class OllamaLlmAdapter:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_seconds: float = 180.0,
        num_ctx: int = NUM_CTX,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout_seconds
        self._num_ctx = num_ctx

    def generate_answer(self, question: str, contexts: list[str]) -> str | None:
        joined = "\n\n---\n\n".join(contexts)
        prompt = _PROMPT_TEMPLATE.format(contexts=joined, question=question)
        payload = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.1, "num_ctx": self._num_ctx},
        }
        request = urllib.request.Request(
            f"{self._base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError):
            return None
        answer = body.get("response")
        if not isinstance(answer, str) or not answer.strip():
            return None
        return answer.strip()


_DECOMPOSE_PROMPT = """Split the user's question into at most 6 independently \
assessable information requirements. Each requirement is a short phrase naming \
one aspect that must be supported by evidence (for comparisons, one per aspect \
per item). Return ONLY a JSON array of strings, no other text.

Question: {question}"""


class OllamaRequirementDecomposer:
    """LLM-backed RequirementDecomposerPort. Raises RuntimeError on any
    failure so the QA service falls back to the heuristic decomposer."""

    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_seconds: float = 120.0,
        num_ctx: int = NUM_CTX,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout_seconds
        self._num_ctx = num_ctx

    def decompose(self, question: str) -> list[str]:
        payload = {
            "model": self._model,
            "prompt": _DECOMPOSE_PROMPT.format(question=question),
            "stream": False,
            "options": {"temperature": 0.0, "num_ctx": self._num_ctx},
        }
        request = urllib.request.Request(
            f"{self._base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise RuntimeError("Ollama decomposer unreachable") from exc
        raw = body.get("response")
        if not isinstance(raw, str):
            raise RuntimeError("Malformed decomposer response")
        start, end = raw.find("["), raw.rfind("]")
        if start == -1 or end <= start:
            raise RuntimeError("Decomposer returned no JSON array")
        try:
            parsed = json.loads(raw[start : end + 1])
        except ValueError as exc:
            raise RuntimeError("Decomposer returned invalid JSON") from exc
        if not isinstance(parsed, list):
            raise RuntimeError("Decomposer response is not a list")
        requirements = [
            str(item).strip() for item in parsed if isinstance(item, str) and str(item).strip()
        ]
        if not requirements:
            raise RuntimeError("Decomposer returned no requirements")
        return requirements[:6]
