"""Application settings for the Safeisol FastAPI backend.

Precedence (highest first): explicit ``Settings(...)`` arguments, process
environment variables, ``backend/.env``, defaults below.

The legacy repository-root ``.env`` is intentionally never read: the env file
path is anchored to ``backend/.env``, independent of the current directory.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent
DEFAULT_CONTENT_PRODUCTS_PATH = (REPO_DIR / "content" / "products.json").resolve()
DEFAULT_SQLITE_PATH = BACKEND_DIR / "safeisol.local.db"


class Settings(BaseSettings):
    """All runtime configuration is environment-driven (see backend/.env.example)."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Safeisol API"
    environment: str = "local"

    # SQLAlchemy URL. Local default: a SQLite file inside backend/.
    # Production: postgresql+psycopg://user:password@host:5432/dbname
    database_url: str = f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"

    # Source for GET /api/products/. Default resolves to <repo>/content/products.json.
    # A relative env value is resolved against backend/ (not the current directory).
    content_products_path: Path = DEFAULT_CONTENT_PRODUCTS_PATH

    # Trust the first address in X-Forwarded-For. Keep false for local/direct runs;
    # set true only when the API is reachable solely through the reverse proxy.
    trust_proxy: bool = False

    contact_rate_limit: int = 5
    contact_rate_window_seconds: int = 3600
    tracker_rate_limit: int = 120
    tracker_rate_window_seconds: int = 60

    # Any identical lead (name, phone, email, comment fingerprint) created within
    # this many hours is rejected with HTTP 409 "Заявка уже отправлена.".
    # Env: DUPLICATE_WINDOW_HOURS. Must be > 0.
    duplicate_window_hours: float = Field(default=24.0, gt=0)

    # memory:// or empty means "no broker": leads are saved but not enqueued.
    # Production/compose: redis://redis:6379/0
    celery_broker_url: str = "memory://"
    celery_task_always_eager: bool = False

    # STARTTLS defaults for smtp.yandex.ru:587. Sending is off until SMTP_ENABLED=true
    # and SMTP_FROM / LEAD_EMAIL_TO are set, so a local checkout never contacts a
    # real mail server by accident.
    smtp_enabled: bool = False
    smtp_host: str = "smtp.yandex.ru"
    smtp_port: int = 587
    smtp_use_starttls: bool = True
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_timeout_seconds: int = 15
    lead_email_to: str = ""
    email_retry_delay_seconds: int = 60

    @field_validator("content_products_path")
    @classmethod
    def _resolve_content_path(cls, value: Path) -> Path:
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = (BACKEND_DIR / path).resolve()
        return path

    @property
    def lead_recipients(self) -> list[str]:
        """LEAD_EMAIL_TO may hold one address or several comma-separated addresses."""
        return [part.strip() for part in self.lead_email_to.split(",") if part.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Process-wide settings. Tests should construct Settings directly instead."""
    return Settings()
