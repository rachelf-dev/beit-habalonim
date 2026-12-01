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
    # Signs customer session tokens and hashes login codes. At least 32 characters.
    secret_key: str = ""
    session_lifetime_days: int = 30
    # Browsers accept Secure cookies on http://localhost, so this stays true outside tests.
    session_cookie_secure: bool = True
    cors_origins: str = "http://localhost:5173"

    # Customer login with one-time codes (SPEC 4.1 and 5.5).
    login_code_ttl_minutes: int = 10
    login_code_max_attempts: int = 5
    login_code_resend_cooldown_seconds: int = 60
    login_code_max_per_identifier_per_hour: int = 5
    login_code_max_per_ip_per_hour: int = 20

    # Admin password login (SPEC 6).
    admin_password_min_length: int = 16
    admin_login_max_attempts: int = 5
    admin_lockout_minutes: int = 15
    admin_login_max_failures_per_ip_per_hour: int = 20
    admin_session_lifetime_hours: int = 24

    # Site feedback bubble (POST /api/feedback). The per-IP count is kept in process memory, the
    # site-wide count in the notification outbox.
    feedback_max_per_ip_per_hour: int = 5
    feedback_max_per_hour: int = 30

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

    # Notifications to the admin go to both of these. ADMIN_EMAIL is also the default login email
    # of `python -m app.scripts.create_admin`.
    admin_email: str = ""
    admin_whatsapp_phone: str = ""

    # Notification outbox worker (runs inside the FastAPI process).
    notification_worker_enabled: bool = True
    notification_max_attempts: int = 5
    notification_retry_base_seconds: float = 30.0
    notification_poll_seconds: float = 5.0
    notification_lease_seconds: float = 120.0
    notification_batch_size: int = 20

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


MIN_SECRET_KEY_LENGTH = 32


def require_secret_key(settings: Settings) -> str:
    """SECRET_KEY, or a clear error when it is missing or too short."""
    if len(settings.secret_key) < MIN_SECRET_KEY_LENGTH:
        raise RuntimeError(
            f"SECRET_KEY must be set to at least {MIN_SECRET_KEY_LENGTH} characters "
            '(generate one with: python -c "import secrets; print(secrets.token_urlsafe(48))")'
        )
    return settings.secret_key


@lru_cache
def get_settings() -> Settings:
    return Settings()
