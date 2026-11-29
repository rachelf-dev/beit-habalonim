"""Developer Header
HE: נקודת הכניסה של שרת FastAPI; יוצרת את האפליקציה ומחברת אליה את הנתבים.
HE: מחברת את GET /api/health, ובמשימות הבאות את שאר נקודות הקצה.
EN: FastAPI entry point; creates the app and mounts the routers.
EN: Mounts GET /api/health now, and the remaining endpoints in later tasks.
"""

from fastapi import FastAPI

from app.api import health


def create_app() -> FastAPI:
    app = FastAPI(title="Beit HaBalonim")
    app.include_router(health.router)
    return app


app = create_app()
