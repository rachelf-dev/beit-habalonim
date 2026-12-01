# Developer Header
# HE: מיגרציה שמוסיפה את סוג ההתראה "feedback" (משוב מבועת המשוב באתר) לבדיקת הערכים של עמודת
# HE: template בטבלת notification_outbox. מופעלת ב-alembic upgrade ומתבטלת ב-alembic downgrade.
# EN: Adds the "feedback" notification type (site feedback bubble) to the CHECK constraint on
# EN: notification_outbox.template. Applied by `alembic upgrade`, rolled back by
# EN: `alembic downgrade`.
# (The header is a comment because Alembic shows the docstring as the revision message.)
"""feedback notification type

Revision ID: b3f1c9a2d4e7
Revises: 37637745cbc6
Create Date: 2026-12-01 14:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b3f1c9a2d4e7"
down_revision: str | Sequence[str] | None = "37637745cbc6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CONSTRAINT = "ck_notification_outbox_outbox_template"
OLD_VALUES = (
    "login_code",
    "new_order",
    "order_approved",
    "payment_received",
    "order_status_changed",
    "chat_message_to_customer",
    "chat_message_to_admin",
)
NEW_VALUES = (*OLD_VALUES, "feedback")


def _condition(values: tuple[str, ...]) -> str:
    listed = ", ".join(f"'{value}'" for value in values)
    return f"template IN ({listed})"


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint(op.f(CONSTRAINT), "notification_outbox", type_="check")
    op.create_check_constraint(op.f(CONSTRAINT), "notification_outbox", _condition(NEW_VALUES))


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DELETE FROM notification_outbox WHERE template = 'feedback'")
    op.drop_constraint(op.f(CONSTRAINT), "notification_outbox", type_="check")
    op.create_check_constraint(op.f(CONSTRAINT), "notification_outbox", _condition(OLD_VALUES))
