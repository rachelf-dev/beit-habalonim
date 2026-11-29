# beit-habalonim

Online store for helium balloons and pralines (Hebrew, RTL). Product spec: `SPEC.md`. Task plan: `TASKS.md`. Working rules: `CLAUDE.md`.

## Prerequisites
- Node 20+ and npm
- Python 3.12+ and [uv](https://docs.astral.sh/uv/) (`pip install uv` works too: use `python -m uv`)
- Docker Desktop (PostgreSQL and Mailpit)

## Setup
1. Copy `.env.example` to `.env` and fill in the values (never commit `.env`).
2. Start local services: `docker compose up -d` (PostgreSQL on 5432, Mailpit UI on http://localhost:8025).

## Run
- Backend: `cd backend && uv run uvicorn app.main:app --reload` (http://localhost:8000, health: `/api/health`, API docs: `/docs`).
- Frontend: `cd frontend && npm install && npm run dev` (http://localhost:5173, `/api` is proxied to the backend).

## Test and lint
- Backend: `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run mypy app`
- Frontend: `cd frontend && npm run test && npm run lint && npm run build`

## Layout
- `backend/` FastAPI app, `frontend/` Vue 3 app, `infra/` local infrastructure helpers, `design/` Stitch design (read-only).
