# Developer Header
# HE: מיגרציה שמוסיפה לטבלת הלקוחות את עמודת session_version, שנשמרת בכל אסימון התחברות ועולה
# HE: ביציאה, כדי שיציאה תבטל את כל החיבורים של הלקוח.
# HE: מופעלת ב-alembic upgrade ומתבטלת ב-alembic downgrade; אין לה נקודות קצה.
# EN: Adds users.session_version, which is copied into every session token and incremented on
# EN: logout, so logging out ends all of the customer's sessions.
# EN: Applied by `alembic upgrade` and rolled back by `alembic downgrade`; no endpoints.
# (The header is a comment because Alembic shows the docstring as the revision message.)
"""user session version

Revision ID: ed0fabbc960b
Revises: fce954045782
Create Date: 2026-11-30 23:08:57.999156

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "ed0fabbc960b"
down_revision: str | Sequence[str] | None = "fce954045782"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column("session_version", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_users_session_version_non_negative"), "users", "session_version >= 0"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f("ck_users_session_version_non_negative"), "users", type_="check")
    op.drop_column("users", "session_version")
