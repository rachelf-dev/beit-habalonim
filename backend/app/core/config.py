"""Developer Header
HE: מודול הגדרות המערכת; קורא את כל ההגדרות ממשתני סביבה (קובץ .env) ומחזיר אובייקט הגדרות יחיד.
HE: משמש את כל המודולים בשרת; אין לו נקודות קצה משלו.
EN: System settings module; reads every setting from environment variables (.env).
EN: It exposes one settings object.
EN: Used by all backend modules; it has no endpoints of its own.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# The .env file lives in the repository root, whatever folder a command runs from.
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://beit:beit@localhost:5432/beit_habalonim"
    test_database_url: str = "postgresql+asyncpg://beit:beit@localhost:5432/beit_habalonim_test"
    secret_key: str = ""
    session_lifetime_days: int = 30
    cors_origins: str = "http://localhost:5173"

    # Email ("smtp", or "fake" for development and tests).
    email_provider: str = "smtp"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = False
    smtp_timeout_seconds: float = 15.0
    email_from: str = ""

    # WhatsApp Business API. The provider is not chosen yet; "fake" for development and tests.
    whatsapp_provider: str = "fake"
    whatsapp_api_key: str = ""
    whatsapp_phone_number_id: str = ""

    # Notifications to the admin go to both of these.
    admin_email: str = ""
    admin_whatsapp_phone: str = ""

    # Notification outbox worker (runs inside the FastAPI process).
    notification_worker_enabled: bool = True
    notification_max_attempts: int = 5
    notification_retry_base_seconds: float = 30.0
    notification_poll_seconds: float = 5.0
    notification_lease_seconds: float = 120.0
    notification_batch_size: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()
