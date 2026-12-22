"""Document text extraction adapter (PyMuPDF / python-docx).

The only module that imports the parsing libraries. Unsupported or unreadable
files become a client-facing ValidationAppError, never a raw library error.
"""

import io
from pathlib import Path

from app.errors.app_error import ValidationAppError
from app.services.ports import ExtractedText

_SUPPORTED = {".txt", ".md", ".pdf", ".docx"}


class DocumentExtractionAdapter:
    def extract(self, filename: str, data: bytes) -> ExtractedText:
        suffix = Path(filename).suffix.lower()
        if suffix not in _SUPPORTED:
            raise ValidationAppError(
                f"Unsupported file type '{suffix or '(none)'}'. "
                "Upload a .pdf, .docx, .txt or .md file."
            )
        try:
            if suffix in {".txt", ".md"}:
                return ExtractedText(pages=[data.decode("utf-8-sig", errors="replace")])
            if suffix == ".pdf":
                return self._extract_pdf(data)
            return self._extract_docx(data)
        except ValidationAppError:
            raise
        except Exception as exc:
            raise ValidationAppError(
                "Could not read this file. It may be corrupt or password-protected."
            ) from exc

    def _extract_pdf(self, data: bytes) -> ExtractedText:
        import pymupdf

        with pymupdf.open(stream=data, filetype="pdf") as doc:
            pages = [page.get_text() for page in doc]
        if doc.is_encrypted:
            raise ValidationAppError("This PDF is password-protected and cannot be read.")
        return ExtractedText(pages=pages)

    def _extract_docx(self, data: bytes) -> ExtractedText:
        import docx

        document = docx.Document(io.BytesIO(data))
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return ExtractedText(pages=["\n\n".join(parts)])
