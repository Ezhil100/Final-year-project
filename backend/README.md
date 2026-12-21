# Backend (base setup)

FastAPI skeleton implementing `.opencode/skills/backend-architecture`:
`GET /health`, centralized error handling + correlation IDs, layered
packages with no feature logic yet. See repo-root `README.md` for run steps.

Structure: `app/api` (routes + `deps.py` factories) → `app/services`
(business logic, `ports.py` protocols) → `app/repositories` (database only) /
`app/infrastructure` (third-party adapters, added per feature), with
`app/transformers` mapping entities to Pydantic DTOs (`app/dto`) at the HTTP
boundary. FastAPI generates OpenAPI from routes + DTOs — export it with
`python scripts/export_openapi.py` before `pnpm generate:sdk`; never
hand-edit `openapi/openapi.json`.

Quality gates: `ruff check app tests scripts`, `ruff format --check app tests scripts`,
`mypy app`, `pytest`. ML/retrieval dependencies are deferred to Phase 1
(optional `retrieval` extra in `pyproject.toml`).
