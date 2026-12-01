# Developer Header
# HE: מיגרציה שמוסיפה לטבלת המנהלת את עמודת session_version (עולה ביציאה ובאיפוס סיסמה ומבטלת את
# HE: כל החיבורים), ויוצרת את טבלת admin_login_attempts להגבלת ניסיונות הכניסה לפי IP.
# HE: מופעלת ב-alembic upgrade ומתבטלת ב-alembic downgrade; אין לה נקודות קצה.
# EN: Adds admins.session_version (incremented on logout and password reset, ending every admin
# EN: session) and creates admin_login_attempts for the per-IP admin login limit.
# EN: Applied by `alembic upgrade` and rolled back by `alembic downgrade`; no endpoints.
# (The header is a comment because Alembic shows the docstring as the revision message.)
"""admin session version and login attempts

Revision ID: 37637745cbc6
Revises: ed0fabbc960b
Create Date: 2026-12-01 11:27:55.997032

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "37637745cbc6"
down_revision: str | Sequence[str] | None = "ed0fabbc960b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "admin_login_attempts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ip", sa.String(length=45), nullable=True),
        sa.Column("succeeded", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_login_attempts")),
    )
    op.create_index(
        "ix_admin_login_attempts_ip_created_at",
        "admin_login_attempts",
        ["ip", "created_at"],
        unique=False,
    )
    op.add_column(
        "admins",
        sa.Column("session_version", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_admins_session_version_non_negative"), "admins", "session_version >= 0"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f("ck_admins_session_version_non_negative"), "admins", type_="check")
    op.drop_column("admins", "session_version")
    op.drop_index("ix_admin_login_attempts_ip_created_at", table_name="admin_login_attempts")
    op.drop_table("admin_login_attempts")
