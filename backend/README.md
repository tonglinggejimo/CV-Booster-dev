# Backend (FastAPI)

SQLite + SQLAlchemy persistence, FastAPI routes per the execution plan (auth, resume, templates, LLM/template stubs).

## Quick start

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- The first run creates `backend/app/cvbooster.db` and seeds two templates.
- Health check: `GET /health`
- Interactive docs: `http://127.0.0.1:8000/docs`

## Key modules

- `app/api/` — routers for auth, user, resume, templates.
- `app/db/` — `session.py` (SQLite engine/session), `models.py` (ORM tables), `bootstrap.py` (seed templates).
- `app/services/` — `llm_stub.py` for intake/review placeholders; `template_stub.py` for basic HTML preview.
- `app/models/schemas.py` — Pydantic models for request/response payloads.

## Notes / Next steps
- Swap stubs for real LLM calls and template rendering/PDF export.
- Add proper validation on `field_path` updates in `/api/resume/answer` (use JSON pointer/JSONPath).
- Introduce migrations (Alembic) before schema changes in production.
