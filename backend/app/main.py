"""Developer Header
HE: נקודת הכניסה של שרת FastAPI; יוצרת את האפליקציה, מחברת את הנתבים, מחזירה שגיאות קלט בעברית
HE: ומפעילה ועוצרת את עובד ההתראות ב-lifespan.
HE: מחברת את GET /api/health, את /api/auth/* (התחברות לקוחות), את /api/admin/* (ממשק הניהול), את
HE: הקטלוג (/api/categories, /api/products), GET /api/store ו-POST /api/feedback, ובמשימות הבאות
HE: את שאר נקודות הקצה.
EN: FastAPI entry point; creates the app, mounts the routers, returns input errors in Hebrew, and
EN: starts and stops the notification worker in the lifespan. Mounts GET /api/health,
EN: /api/auth/* (customer login), /api/admin/* (admin panel), the catalog (/api/categories,
EN: /api/products), GET /api/store and POST /api/feedback now, and the rest in later tasks.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api import admin, auth, catalog, feedback, health, store
from app.core.config import get_settings, require_secret_key
from app.core.rate_limit import SlidingWindowLimiter
from app.db.session import get_sessionmaker
from app.notifications.providers.factory import build_providers
from app.notifications.worker import NotificationWorker

INVALID_REQUEST = "הבקשה אינה תקינה. נא לבדוק את הפרטים ולנסות שוב."


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    require_secret_key(settings)
    worker: NotificationWorker | None = None
    if settings.notification_worker_enabled:
        worker = NotificationWorker(get_sessionmaker(), build_providers(settings), settings)
        worker.start()
    try:
        yield
    finally:
        if worker is not None:
            await worker.stop()


async def validation_error_handler(_: Request, __: Exception) -> JSONResponse:
    """Plain Hebrew, with no technical details for the customer (SPEC 4.1)."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": INVALID_REQUEST}
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Beit HaBalonim", lifespan=lifespan)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(admin.router)
    app.include_router(catalog.router)
    app.include_router(store.router)
    app.include_router(feedback.router)
    app.state.feedback_limiter = SlidingWindowLimiter()
    return app


app = create_app()
