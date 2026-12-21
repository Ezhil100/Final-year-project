"""Export the FastAPI-generated OpenAPI document to openapi/openapi.json.

FastAPI generates the spec from routes + Pydantic models, so the code is
the contract source of truth — there are no hand-written OpenAPI files.
Run this after changing any endpoint or DTO, before `pnpm generate:sdk`:
    python scripts/export_openapi.py
"""

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.main import app  # noqa: E402

OUTPUT = BACKEND_ROOT / "openapi" / "openapi.json"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
