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


@lru_cache
def get_settings() -> Settings:
    return Settings()
