"""Local filesystem storage for original uploads.

Keys are internally generated document ids plus a sanitized suffix, and every
resolved path is verified to stay inside the storage directory — user input
can never escape the upload area.
"""

import re
from pathlib import Path

from app.errors.app_error import ValidationAppError

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_SAFE_SUFFIX_RE = re.compile(r"^[a-z0-9]{1,10}$")


class LocalFileStorageAdapter:
    def __init__(self, base_dir: str) -> None:
        self._base_dir = Path(base_dir).resolve()

    def save(self, document_id: str, filename: str, data: bytes) -> str:
        if not _SAFE_ID_RE.match(document_id):
            raise ValidationAppError("Invalid document identifier")
        suffix = Path(filename).suffix.lower().lstrip(".")
        if not _SAFE_SUFFIX_RE.match(suffix):
            suffix = "bin"
        relative = f"{document_id}.{suffix}"
        path = self._resolve(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return relative

    def read(self, relative_path: str) -> bytes:
        return self._resolve(relative_path).read_bytes()

    def resolve_path(self, relative_path: str) -> str:
        return str(self._resolve(relative_path))

    def delete(self, relative_path: str) -> None:
        path = self._resolve(relative_path)
        path.unlink(missing_ok=True)

    def _resolve(self, relative_path: str) -> Path:
        path = (self._base_dir / relative_path).resolve()
        if not path.is_relative_to(self._base_dir):
            raise ValidationAppError("Invalid storage path")
        return path
