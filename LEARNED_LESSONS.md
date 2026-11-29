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
