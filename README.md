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

## Admin login
- There is one admin and no registration. Create it with `cd backend && uv run python -m app.scripts.create_admin` (the email defaults to `ADMIN_EMAIL`, or pass `--email`). It asks for the password twice; for a non-interactive run set `ADMIN_INITIAL_PASSWORD` in the shell for that command only. The password needs at least `ADMIN_PASSWORD_MIN_LENGTH` (16) characters. The script refuses to create a second admin.
- Forgot the password, or locked out: `uv run python -m app.scripts.create_admin --reset-password`. It replaces the password, clears the lockout and ends every admin session.
- `POST /api/admin/auth/login` (email and password), `POST /api/admin/auth/logout`, `GET /api/admin/auth/me`. The session is a JWT in the HttpOnly `bh_admin_session` cookie (24 hours by default), separate from the customer cookie. Admin POST/PATCH/PUT/DELETE requests must send the `bh_admin_csrf` cookie's value in the `X-CSRF-Token` header.
- 5 failed logins lock the account for 15 minutes, and an IP is limited to 20 failed logins per hour (`ADMIN_LOGIN_*` and `ADMIN_LOCKOUT_MINUTES` in `.env`).
- Every admin endpoint is mounted through `protected_router` in `backend/app/api/admin/__init__.py`, which requires an admin session. Add new admin routers there.

## Public endpoints and feedback
- `GET /api/categories` (visible categories in display order) and `GET /api/store` (store name, phone, address and weekly opening hours; 404 until the settings row exists, which the seed creates).
- `POST /api/feedback`: the floating feedback bubble. Any visitor may send it (no login). Message 2 to 1000 characters, optional phone or email for a reply, and the page path. It goes to `ADMIN_EMAIL` by **email only** (no WhatsApp) and is not stored in a table. If `ADMIN_EMAIL` is empty, the attempt is recorded as failed in `notification_log`. Limits: `FEEDBACK_MAX_PER_IP_PER_HOUR` (kept in process memory, reset on restart) and `FEEDBACK_MAX_PER_HOUR` site-wide (counted in the outbox).

## Frontend
- `src/styles/tokens.scss` is the only place for design values (CSS variables from the prose of `design/DESIGN.md`). Breakpoints are SCSS mixins in `src/styles/_breakpoints.scss` (`@include bp.tablet { … }`), because `@media` cannot read CSS variables. Stylelint rejects hex colors, named colors and color functions everywhere else, and only CSS logical properties are allowed (RTL).
- Shared classes in `src/styles/base.scss`: `.container`, `.btn` (`--primary`, `--ghost`, `--link`, `--block`), `.field` and its parts.
- API calls go through `src/api/client.ts`, which adds the `X-CSRF-Token` header on writes and turns errors into Hebrew messages (never server internals).
- Every page and component has a Developer Header comment, and, in development mode, a small collapsible "DEV" tag (`DevHeader`). Leaf components rendered inside links or buttons (icons, illustrations, category tiles) keep only the comment.
- Routes not built yet (`/category/:id`, `/cart`, `/privacy`, `/terms`) show a temporary "coming soon" page.

## Test and lint
- Backend: `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run mypy app alembic tests`
- Frontend: `cd frontend && npm run test && npm run lint && npm run build`

## Layout
- `backend/` FastAPI app, `frontend/` Vue 3 app, `infra/` local infrastructure helpers, `design/` Stitch design (read-only).
