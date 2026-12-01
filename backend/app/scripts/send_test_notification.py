"""Developer Header
HE: פקודת פיתוח לשליחת הודעת בדיקה מכל סוג (או מכולם) לכתובת מייל או למספר וואטסאפ: שומרת את ההודעות
HE: בתיבת היוצאים ומריצה את עובד ההתראות עד שהן נשלחות. אסור להריץ אותה בסביבת ייצור.
HE: מופעלת בפקודה python -m app.scripts.send_test_notification --type all --to <email|phone>; אין לה
HE: נקודות קצה.
EN: Development command that sends a test message of one type (or all types) to an email address
EN: or WhatsApp number: it queues them in the outbox and runs the worker until they are sent.
EN: Refuses to run in production. Run with
EN: `python -m app.scripts.send_test_notification --type all --to <email|phone>`; no endpoints.
"""

import argparse
import asyncio
import logging
import re
import sys

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import get_sessionmaker
from app.domain.enums import Channel, NotificationStatus, NotificationType
from app.models.notifications import NotificationOutbox
from app.notifications.channels import Recipient
from app.notifications.providers.factory import build_providers
from app.notifications.service import NotificationService
from app.notifications.templates import EMAIL_ONLY_TYPES, SAMPLE_PARAMS
from app.notifications.worker import NotificationWorker

E164 = re.compile(r"^\+[1-9][0-9]{7,14}$")
MAX_PASSES = 10


def parse_recipient(value: str) -> Recipient:
    value = value.strip()
    if "@" in value:
        return Recipient(Channel.EMAIL, value.lower())
    if E164.match(value):
        return Recipient(Channel.WHATSAPP, value)
    raise argparse.ArgumentTypeError("--to must be an email address or an E.164 phone (+9725...)")


async def send_test(types: list[NotificationType], recipient: Recipient) -> int:
    settings = get_settings()
    # Retry quickly so a failing provider is reported within seconds.
    settings = settings.model_copy(
        update={"notification_retry_base_seconds": 0.5, "notification_max_attempts": 3}
    )
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        service = NotificationService(session, settings)
        rows = [
            await service.enqueue(recipient, notification_type, SAMPLE_PARAMS[notification_type])
            for notification_type in types
        ]
        await session.commit()
    ids = [row.id for row in rows]

    worker = NotificationWorker(sessionmaker, build_providers(settings), settings)
    for _ in range(MAX_PASSES):
        await worker.run_once()
        async with sessionmaker() as session:
            results = (
                await session.scalars(
                    select(NotificationOutbox).where(NotificationOutbox.id.in_(ids))
                )
            ).all()
        if all(row.status is not NotificationStatus.PENDING for row in results):
            break
        await asyncio.sleep(1)

    failures = 0
    for row in sorted(results, key=lambda r: r.id):
        print(f"{row.template.value:<26} {row.channel.value:<9} {row.status.value}", end="")
        print(f"  ({row.last_error})" if row.last_error else "")
        failures += row.status is not NotificationStatus.SENT
    return failures


def main() -> None:
    if get_settings().app_env == "production":
        sys.exit("Refusing to send test notifications in production.")
    parser = argparse.ArgumentParser(description="Send test notifications.")
    parser.add_argument(
        "--type",
        default="all",
        choices=["all", *[t.value for t in NotificationType]],
        help="Notification type to send (default: all).",
    )
    parser.add_argument("--to", required=True, type=parse_recipient, help="Email or E.164 phone.")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    types = list(NotificationType) if args.type == "all" else [NotificationType(args.type)]
    if args.to.channel is Channel.WHATSAPP:
        skipped = [t for t in types if t in EMAIL_ONLY_TYPES]
        types = [t for t in types if t not in EMAIL_ONLY_TYPES]
        for notification_type in skipped:
            print(f"{notification_type.value:<26} skipped (email only)")
        if not types:
            sys.exit(0)
    failures = asyncio.run(send_test(types, args.to))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
