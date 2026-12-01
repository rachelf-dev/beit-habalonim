# Learned Lessons

Scan this file before complex tasks. Add an entry after every non-trivial bug.

Format:

## <short title>
- **Description:** what went wrong
- **Cause:** why it happened
- **Solution:** how it was fixed

## Money snapshot stored "0" instead of "0.00"
- **Description:** An order item's options snapshot (JSONB) saved `price_delta` as `"0"` for one option and `"0.00"` for another, depending on whether the option had just been created or was read from the database.
- **Cause:** `str(Decimal)` keeps whatever scale the value has. `Decimal("0")` in memory is not the same string as the `Numeric(10, 2)` value `0.00` read back from PostgreSQL.
- **Solution:** Every amount copied into a snapshot goes through `to_agorot()` (`app/domain/order_snapshot.py`), which quantizes to 2 decimal places. Never `str()` a money Decimal without quantizing it first.

## Alembic shows the Developer Header as the revision message
- **Description:** `alembic history` and the upgrade log showed "Developer Header" in place of the migration's message.
- **Cause:** Alembic uses the first line of a migration's module docstring as its message.
- **Solution:** In migration files (and `alembic/script.py.mako`) the Developer Header is a `#` comment block above the docstring.

## Ruff sorted `alembic` imports into two different groups
- **Description:** `from alembic import command` and `from alembic.config import Config` ended up in different import blocks.
- **Cause:** The local `backend/alembic/` folder makes ruff treat `alembic` as a first-party package.
- **Solution:** `known-third-party = ["alembic"]` under `[tool.ruff.lint.isort]` in `pyproject.toml`.

## MissingGreenlet after `expire_all()` in an async test
- **Description:** Notification tests failed with `sqlalchemy.exc.MissingGreenlet` when they read `order.id` after a helper re-queried the outbox.
- **Cause:** The helper called `session.expire_all()` to see rows the worker changed through its own sessions. That also expired `order`, and reading an expired attribute triggers a lazy load, which cannot run implicitly on an `AsyncSession`.
- **Solution:** Refresh only the rows being queried, with `.execution_options(populate_existing=True)`. Never `expire_all()` in async code that still reads other objects; use `await session.refresh(obj)` when one object needs a reload.

## Test client sent an old session cookie after a new login
- **Description:** In the logout test, a new login after a hand-set cookie still got 401 from `/api/auth/me`.
- **Cause:** `client.cookies.set(name, value)` stores the cookie with no domain. The server's `Set-Cookie` is stored separately under `testserver`, so the httpx jar held two `bh_session` cookies and sent both. The server read the stale one.
- **Solution:** Call `client.cookies.clear()` before a test logs in again after setting a cookie by hand, or set it with `domain="testserver.local"` so it replaces the server's cookie. Not `domain="testserver"`: the standard cookie jar stores a dotless host as `testserver.local`, so a cookie set for `testserver` is never sent, and a test that expects 401 passes without testing anything.

## Outbox worker tests failed once a fixed test date passed
- **Description:** On 2026-12-01 after 10:00 UTC, six tests in `test_notification_outbox.py` failed: `worker.run_once()` sent 0 rows instead of 2. The code was unchanged.
- **Cause:** `FakeClock` was pinned to `2026-12-01 10:00 UTC`, but `NotificationService.enqueue()` sets `next_attempt_at` from the real clock. Once real time passed the pinned time, every new row looked "not due" to the worker's fake clock.
- **Solution:** `FakeClock` starts one minute after the real clock. A fake clock that is compared with timestamps written by real-time code must start from real time, never from a hard-coded date.

## Feedback text lost the space where a tab was
- **Description:** A feedback message "שורה\tשנייה" reached the admin as "שורהשנייה".
- **Cause:** `normalize_message` deleted every Unicode control character (category `C*`) before collapsing whitespace. A tab is a control character, so the words were glued together.
- **Solution:** Replace control characters with a space, then collapse runs of spaces (`app/api/feedback.py`). When cleaning user text, replace unwanted characters with a separator; never delete them outright.

## `?raw` import of a stylesheet is empty in Vitest
- **Description:** A test that imported `tokens.scss?raw` to check design values got an empty string.
- **Cause:** Vitest stubs every CSS/SCSS import as empty unless the file matches `test.css.include`; the `?raw` query does not bypass that.
- **Solution:** `test.css.include: [/tokens\.scss/]` in `vite.config.ts`, and import with `?inline` to get the compiled CSS (`src/lib/lib.spec.ts`). Testing the compiled output also proves the SCSS builds.

## FastAPI 0.165 no longer lists included routes in `app.routes`
- **Description:** The admin role test walked `app.routes` to find every `/api/admin` endpoint and found none.
- **Cause:** FastAPI 0.165 keeps an included router as one private `_IncludedRouter` entry instead of copying its routes into `app.routes`.
- **Solution:** List endpoints from the public OpenAPI schema (`app.openapi()["paths"]`), as `tests/test_admin_auth.py` does. Do not rely on `app.routes` or FastAPI's private routing classes. An endpoint with `include_in_schema=False` is missing from that list, so admin endpoints stay in the schema.

## Header search test saw the old route after submitting
- **Description:** In `AppHeader.spec.ts`, after submitting the search form and calling `flushPromises()`, the route was still `home` instead of `search`.
- **Cause:** The catalog page is a lazy route (`() => import(...)`). The router waits for that dynamic import, and the import (with SCSS compile in Vitest) takes longer than one `flushPromises()`.
- **Solution:** Wait for the result instead of a fixed number of ticks: `await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('search'))`. Any test that navigates to a lazy route should wait this way.

## `prettier --write src` marked every frontend file as modified
- **Description:** After formatting new files with `npx prettier --write src`, `git status` listed about 30 untouched files as modified, with an empty `git diff`.
- **Cause:** The repository uses `core.autocrlf=true`, so working copies have CRLF. Prettier's default `endOfLine: "lf"` rewrote them to LF. The normalized content was identical, so only the working copy changed.
- **Solution:** Run Prettier only on the files you changed (`npx prettier --write <files>`), and restore stray files with `git checkout -- <file>`. `git diff --name-only` does not list them (no content change), so take the list from `git status --porcelain`.
