# CLAUDE.md - Beit HaBalonim

Online store for helium balloons and pralines. Product spec: `SPEC.md` (Hebrew). Task plan with prompts: `TASKS.md`. Design: `design/` (read-only, never edit).

## Stack
- Frontend: Vue 3 + TypeScript + Vite, Vue Router, Pinia, plain SCSS with design tokens (no Bootstrap).
- Backend: Python 3.12, FastAPI, SQLAlchemy 2 (async) + Alembic, PostgreSQL.
- Storage: Cloudflare R2. AI: Gemini Flash (later task). Notifications: email + WhatsApp only.
- Tooling: uv (Python), npm (Node 20+), Docker Compose (Postgres, Mailpit), ruff, pytest, ESLint, Stylelint, Vitest.

## Language rules
- Talk to me in English only: chat replies, code comments, commit messages, PR descriptions. This applies even when I write in Hebrew.
- All user-facing app text (UI, messages, errors, emails, WhatsApp templates) is in Hebrew, RTL.
- Developer Headers stay bilingual (Hebrew and English), as SPEC section 3 requires.

## Standing rules
- No SMS and no phone calls anywhere.
- Customers have no passwords: login is a one-time code on every login (WhatsApp for a phone number, email for an email address). The admin keeps a password login.
- Money is `Numeric` in ILS, never float.
- Prices are always computed on the server. The client never sends a price.
- Every client-side validation is repeated on the server.
- Time zone is Asia/Jerusalem. Requested order date and time must be in the future.
- Every module and page starts with a Developer Header: two sentences in Hebrew and English (purpose and actions; linked pages or API endpoints).
- Scan `LEARNED_LESSONS.md` before complex tasks, and add an entry (description, cause, solution) after every non-trivial bug.
- Secrets live in environment variables only. `.env.example` has no real values.
- Product model: every balloon is its own product and its own cart line. A number balloon is its own product (the customer picks the digit). No bouquets, bundles or upgrades.
- Design: values come from the prose of `design/DESIGN.md`, defined once as CSS variables in `frontend/src/styles/tokens.scss`. Page background is `#FFFBF7`, primary button `#C93F5B`, out-of-stock text `#5F6170`. Ignore bundles, the greeting-card component and bestseller/new/quality badges. SPEC.md wins over the design.
- RTL: use CSS logical properties only (`margin-inline-start`, not `margin-left`).
- If a task needs a decision that is not in SPEC.md, ask instead of guessing.

## Layout
- `backend/` FastAPI app (`app/`), tests in `backend/tests/`.
- `frontend/` Vue app (`src/`).
- `infra/` local infrastructure helpers.
- Run instructions: `README.md`.
