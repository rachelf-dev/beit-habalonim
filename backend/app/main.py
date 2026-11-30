"""Developer Header
HE: נקודת הכניסה של שרת FastAPI; יוצרת את האפליקציה, מחברת את הנתבים ומפעילה ועוצרת את עובד
HE: ההתראות ב-lifespan.
HE: מחברת את GET /api/health, ובמשימות הבאות את שאר נקודות הקצה.
EN: FastAPI entry point; creates the app, mounts the routers, and starts and stops the notification
EN: worker in the lifespan. Mounts GET /api/health now, and the remaining endpoints in later tasks.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health
from app.core.config import get_settings
from app.db.session import get_sessionmaker
from app.notifications.providers.factory import build_providers
from app.notifications.worker import NotificationWorker


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    worker: NotificationWorker | None = None
    if settings.notification_worker_enabled:
        worker = NotificationWorker(get_sessionmaker(), build_providers(settings), settings)
        worker.start()
    try:
        yield
    finally:
        if worker is not None:
            await worker.stop()


def create_app() -> FastAPI:
    app = FastAPI(title="Beit HaBalonim", lifespan=lifespan)
    app.include_router(health.router)
    return app


app = create_app()
