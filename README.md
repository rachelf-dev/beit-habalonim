# beit-habalonim

Online store for helium balloons and pralines (Hebrew, RTL). Product spec: `SPEC.md`. Task plan: `TASKS.md`. Working rules: `CLAUDE.md`.

## Prerequisites
- Node 20+ and npm
- Python 3.12+ and [uv](https://docs.astral.sh/uv/) (`pip install uv` works too: use `python -m uv`)
- Docker Desktop (PostgreSQL and Mailpit)

## Setup
1. Copy `.env.example` to `.env` and fill in the values (never commit `.env`). `SECRET_KEY` is required (at least 32 characters); the backend refuses to start without it.
2. Start local services: `docker compose up -d` (PostgreSQL on 5432, Mailpit UI on http://localhost:8025).
3. Create the database schema: `cd backend && uv run alembic upgrade head`.
4. Load development data (categories, sample products, store settings; safe to run again): `cd backend && uv run python -m app.scripts.seed`.

## Database migrations
- Apply: `uv run alembic upgrade head`. Roll back everything: `uv run alembic downgrade base`.
- After changing a model in `backend/app/models/`: `uv run alembic revision --autogenerate -m "<what changed>"`, review the generated file, fill in its Developer Header, then run `uv run alembic check` (it must report no new operations).
- Tests rebuild the schema in the separate `beit_habalonim_test` database (`TEST_DATABASE_URL`), so they need Docker running.

## Run
- Backend: `cd backend && uv run uvicorn app.main:app --reload` (http://localhost:8000, health: `/api/health`, API docs: `/docs`).
- Frontend: `cd frontend && npm install && npm run dev` (http://localhost:5173, `/api` is proxied to the backend).

## Notifications
- Every email and WhatsApp message is queued in the `notification_outbox` table and sent by a worker loop that runs inside the backend process (started in the FastAPI lifespan; `NOTIFICATION_WORKER_ENABLED=false` turns it off). Each attempt is recorded in `notification_log`.
- Development: email goes to Mailpit (http://localhost:8025). WhatsApp uses the fake provider (`WHATSAPP_PROVIDER=fake`), which prints messages to the backend log. That includes login codes.
- Send a test message of every type: `cd backend && uv run python -m app.scripts.send_test_notification --to you@example.com` (or `--to +972501234567` for WhatsApp, `--type login_code` for one type).

## Customer login
- Passwordless: `POST /api/auth/request-code` with a phone or email sends a 6-digit code (WhatsApp or email), and `POST /api/auth/verify-code` starts the session. The account is created at the first login. Also `GET`/`PATCH /api/auth/me` (read the customer, save the full name) and `POST /api/auth/logout`.
- The session is a signed JWT in the HttpOnly `bh_session` cookie. Logged-in POST/PATCH/DELETE requests must send the `bh_csrf` cookie's value in the `X-CSRF-Token` header. Logout ends the customer's sessions on every device.
- Limits (code lifetime, wrong attempts, resend cooldown, codes per identifier and per IP per hour) are `LOGIN_CODE_*` settings in `.env`.
- Development: an email code arrives in Mailpit, and a phone code is printed in the backend log by the fake WhatsApp provider.

## Test and lint
- Backend: `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run mypy app alembic tests`
- Frontend: `cd frontend && npm run test && npm run lint && npm run build`

## Layout
- `backend/` FastAPI app, `frontend/` Vue 3 app, `infra/` local infrastructure helpers, `design/` Stitch design (read-only).
