# Evidence-Aware Adaptive Retrieval for Intelligent File Management

Final-year research project: an intelligent file manager (upload / organise /
search PDF, DOCX, TXT) with multi-document RAG question answering that checks
evidence coverage per query requirement before answering — answering with
citations, retrieving more, or abstaining (Kev decision controller).

> Status: **in progress on `feat/mvp-document-qa`.** Working: document
> upload/extraction/chunking into PostgreSQL (Docker on port 5433) with
> originals stored on disk, folders + auto-categories + search/preview/
> download/delete/re-index, hybrid BM25+semantic (FAISS) retrieval, query
> decomposition, per-requirement evidence coverage with a Kev/heuristic
> ANSWER–RETRIEVE MORE–ABSTAIN controller, adaptive retrieval loop, LLM
> (Ollama) or extractive answers with citations, full query traceability
> logs (including detected evidence conflicts), and the full web UI
> (dashboard, files with folders/search/preview, AI assistant with evidence/
> decision/conflict panels, research page). Remaining: evaluation
> dataset/metrics/ablations (Step 7) and final documentation (Step 8).

## Base setup contents

- `backend/` — Python + FastAPI skeleton with the layered structure
  (Routes → Middleware → Services → Repositories/infrastructure ports,
  Transformers at the HTTP boundary),
  centralized `AppError` handling, settings from environment, SQLAlchemy
  session factory (no models yet). FastAPI auto-generates the OpenAPI
  document from routes + Pydantic models — there are no hand-written
  OpenAPI files; `backend/openapi/openapi.json` is the generated export
  consumed by the frontend SDK generator.
- `frontend/` — Vite + React + TypeScript skeleton following
  `.opencode/skills/frontend-architecture` (features / shared / api / config,
  shadcn-style tokens and button in `shared`), pnpm scripts for SDK generation.
- `docker-compose.yml` — local PostgreSQL 16 (only service; run backend/frontend on host).
- `.opencode/skills/` — mandatory project skills (see below).

## Skills adaptation (agreed approach)

The backend skill (`.opencode/skills/backend-architecture`) is written
natively for this project's Python + FastAPI stack: FastAPI generates the
OpenAPI document from routes + Pydantic models (no hand-written OpenAPI
files), strict layering is Routes → Middleware → Services → Repositories /
infrastructure ports with Transformers at the HTTP boundary, and errors,
configuration, and dependency wiring are centralized. After changing
endpoints/models: re-export with `python scripts/export_openapi.py`, then
`pnpm generate:sdk`. Frontend rules apply as written.

## Run (base setup smoke check)

Backend (Python 3.11–3.13):

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows; `source .venv/bin/activate` on Linux/macOS
pip install -e ".[dev]"
python scripts/export_openapi.py   # writes openapi/openapi.json from FastAPI
python -m pytest tests -q
ruff check app tests scripts && ruff format --check app tests scripts && mypy app
python -m uvicorn app.main:app --reload --port 8000   # GET http://localhost:8000/health
```

Frontend (Node 20+, pnpm):

```bash
pnpm install
pnpm generate:sdk     # regenerates frontend/src/api/sdk from backend/openapi/openapi.json
pnpm --filter evidence-file-management-frontend build
pnpm --filter evidence-file-management-frontend dev   # http://localhost:5173
```

PostgreSQL (optional in base setup — no endpoint uses the DB yet):

```bash
docker compose up -d postgres
```

Copy `.env.example` to `.env` (backend) / `frontend/.env.example` to
`frontend/.env` (frontend) and adjust. Never commit real secrets.

## Deferred to feature phases (deliberately NOT in base setup)

- ML/retrieval dependencies (faiss-cpu, sentence-transformers/torch, rank-bm25,
  PyMuPDF, python-docx, cross-encoder) — declared under the optional
  `retrieval` extra in `backend/pyproject.toml`, installed in Phase 1 after a
  compatibility spike.
- Authentication/users, file/folder features, ingestion, hybrid retrieval,
  decomposition/evidence/Kev/adaptive/conflict/abstention, evaluation
  (dataset, baselines, ablations, metrics), Alembic migrations, lint/CI wiring.
- Open decisions pending: definition/source of "Kev", LLM provider or local
  model, auth/multi-user scope, evaluation dataset sourcing/labelling, Git remote.

## Git workflow (once a remote repo is provided)

Per `.opencode/skills/safe-feature-workflow`: inspect state, verify
`origin`/`staging`, work on `feat/<kebab-name>` branches from a freshly synced
`staging`, stage only reviewed paths, conventional commits, PR against
`staging`. When the developer confirms a merge: fetch, switch `staging`,
`pull --ff-only`, verify local `staging` == `origin/staging` and tree clean,
then create the next feature branch from `staging`. Rebase is not run
automatically — only with explicit instruction for that specific operation.
