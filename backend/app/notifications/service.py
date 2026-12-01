"""Developer Header
HE: שירות ההתראות האחיד: לכל אירוע (קוד כניסה, הזמנה חדשה, אישור, תשלום, שינוי סטטוס, הודעת צ'אט,
HE: משוב מהאתר) הוא בוחר נמענים ושומר שורה בתיבת היוצאים באותה טרנזקציה של הפעולה; עובד הרקע שולח
HE: אחרי ה-commit. משמש את ההתחברות (משימה 4), את POST /api/feedback, ההזמנות (משימה 8), הצ'אט
HE: (משימה 9) וניהול ההזמנות (משימה 11); אין לו נקודות קצה.
EN: The single notification service: for each event (login code, new order, approval, payment,
EN: status change, chat message, site feedback) it picks recipients and adds an outbox row in the
EN: caller's transaction; the background worker sends it after commit. Used by login (Task 4),
EN: POST /api/feedback, orders (Task 8), chat (Task 9) and admin order management (Task 11).
"""

from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.timezone import STORE_TZ
from app.domain.enums import (
    Channel,
    DeliveryType,
    IdentifierType,
    MessageSender,
    NotificationStatus,
    NotificationType,
)
from app.domain.order_snapshot import to_agorot
from app.domain.order_status import STATUS_LABELS_HE, OrderStatus
from app.models.notifications import NotificationLog, NotificationOutbox
from app.models.orders import Order
from app.models.users import User
from app.notifications import worker
from app.notifications.channels import (
    Recipient,
    admin_channels,
    customer_recipient,
    login_code_recipient,
)
from app.notifications.templates import EMAIL_ONLY_TYPES, required_params

DELIVERY_TYPE_LABELS_HE: Mapping[DeliveryType, str] = {
    DeliveryType.PICKUP: "איסוף עצמי",
    DeliveryType.DELIVERY: "משלוח",
}

# Keys in Session.info.
_PENDING_WAKE = "notifications_pending_wake"
_LISTENERS_ADDED = "notifications_listeners_added"


def format_ils(amount: Decimal) -> str:
    return f"₪{to_agorot(amount)}"


def format_store_datetime(value: datetime) -> str:
    return value.astimezone(STORE_TZ).strftime("%d/%m/%Y %H:%M")


class NotificationService:
    """Queues notifications in the caller's session. The caller commits."""

    def __init__(self, session: AsyncSession, settings: Settings | None = None) -> None:
        self._session = session
        self._settings = settings or get_settings()

    # ----- Events -------------------------------------------------------------------------

    async def send_login_code(
        self, identifier: str, identifier_type: IdentifierType, code: str
    ) -> None:
        params = {"code": code, "minutes": str(self._settings.login_code_ttl_minutes)}
        await self.enqueue(
            login_code_recipient(identifier, identifier_type), NotificationType.LOGIN_CODE, params
        )

    async def notify_new_order(self, order: Order) -> None:
        await self._to_admin(
            NotificationType.NEW_ORDER,
            {
                "order_id": str(order.id),
                "customer_name": order.customer_name_snapshot,
                "delivery_type": DELIVERY_TYPE_LABELS_HE[order.delivery_type],
                "requested_datetime": format_store_datetime(order.requested_datetime),
                "total": format_ils(order.total_amount),
            },
        )

    async def notify_status_changed(self, order: Order) -> None:
        """Tell the customer about order.status. Approval sends the payment message instead."""
        if order.status is OrderStatus.APPROVED_AWAITING_PAYMENT:
            if not order.payment_info:
                raise ValueError("An approved order needs payment_info before notifying")
            await self._to_customer(
                order,
                NotificationType.ORDER_APPROVED,
                {"order_id": str(order.id), "payment_info": order.payment_info},
            )
            return
        await self._to_customer(
            order,
            NotificationType.ORDER_STATUS_CHANGED,
            {"order_id": str(order.id), "status": STATUS_LABELS_HE[order.status]},
        )

    async def notify_payment_received(self, order: Order) -> None:
        await self._to_admin(
            NotificationType.PAYMENT_RECEIVED,
            {
                "order_id": str(order.id),
                "customer_name": order.customer_name_snapshot,
                "total": format_ils(order.total_amount),
            },
        )

    async def notify_chat_message(self, order: Order, sender: MessageSender) -> None:
        """Notify the other side of the order chat."""
        if sender is MessageSender.ADMIN:
            await self._to_customer(
                order, NotificationType.CHAT_MESSAGE_TO_CUSTOMER, {"order_id": str(order.id)}
            )
        else:
            await self._to_admin(
                NotificationType.CHAT_MESSAGE_TO_ADMIN,
                {"order_id": str(order.id), "customer_name": order.customer_name_snapshot},
            )

    async def notify_feedback(self, params: Mapping[str, str]) -> bool:
        """Site feedback to the admin, by email only (no WhatsApp template).

        Returns False when ADMIN_EMAIL is not configured (the miss is logged).
        """
        address = admin_channels(self._settings)[Channel.EMAIL]
        if not address:
            self._log_missing_admin_address(Channel.EMAIL, NotificationType.FEEDBACK)
            return False
        await self.enqueue(Recipient(Channel.EMAIL, address), NotificationType.FEEDBACK, params)
        return True

    # ----- Building blocks ----------------------------------------------------------------

    async def enqueue(
        self,
        recipient: Recipient,
        notification_type: NotificationType,
        params: Mapping[str, str],
    ) -> NotificationOutbox:
        """Add one outbox row to the session. It is sent only if the caller commits."""
        if recipient.channel is Channel.WHATSAPP and notification_type in EMAIL_ONLY_TYPES:
            raise ValueError(f"{notification_type} is sent by email only")
        missing = [name for name in required_params(notification_type) if not params.get(name)]
        if missing:
            raise ValueError(f"{notification_type} is missing params: {missing}")
        row = NotificationOutbox(
            user_id=recipient.user_id,
            channel=recipient.channel,
            address=recipient.address,
            template=notification_type,
            params=dict(params),
            status=NotificationStatus.PENDING,
            attempts=0,
            next_attempt_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self._session.flush()
        self._wake_worker_after_commit()
        return row

    async def _to_customer(
        self, order: Order, notification_type: NotificationType, params: Mapping[str, str]
    ) -> None:
        user = await self._session.get(User, order.user_id)
        if user is None:
            raise ValueError(f"Order {order.id} has no user")
        await self.enqueue(customer_recipient(user), notification_type, params)

    async def _to_admin(
        self, notification_type: NotificationType, params: Mapping[str, str]
    ) -> None:
        for channel, address in admin_channels(self._settings).items():
            if address:
                await self.enqueue(Recipient(channel, address), notification_type, params)
            else:
                self._log_missing_admin_address(channel, notification_type)

    def _log_missing_admin_address(
        self, channel: Channel, notification_type: NotificationType
    ) -> None:
        setting = "ADMIN_EMAIL" if channel is Channel.EMAIL else "ADMIN_WHATSAPP_PHONE"
        self._session.add(
            NotificationLog(
                channel=channel,
                template=notification_type.value,
                status=NotificationStatus.FAILED,
                error=f"{setting} is not configured",
            )
        )

    def _wake_worker_after_commit(self) -> None:
        """Wake the worker once the rows are committed (polling would find them later anyway)."""
        sync_session = self._session.sync_session
        sync_session.info[_PENDING_WAKE] = True
        if sync_session.info.get(_LISTENERS_ADDED):
            return
        sync_session.info[_LISTENERS_ADDED] = True
        event.listen(sync_session, "after_commit", _on_commit)
        event.listen(sync_session, "after_rollback", _on_rollback)


def _on_commit(session: Session) -> None:
    if session.info.pop(_PENDING_WAKE, False):
        worker.wake_active_worker()


def _on_rollback(session: Session) -> None:
    session.info.pop(_PENDING_WAKE, None)
