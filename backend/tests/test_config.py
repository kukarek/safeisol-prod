from __future__ import annotations

from pathlib import Path

from app.config import BACKEND_DIR, Settings


def test_env_file_is_backend_env_only() -> None:
    env_file = Path(Settings.model_config["env_file"])
    assert env_file == BACKEND_DIR / ".env"
    assert env_file != BACKEND_DIR.parent / ".env"


def test_local_defaults_do_not_enable_external_services(monkeypatch) -> None:
    for name in ("SMTP_ENABLED", "CELERY_BROKER_URL", "TRUST_PROXY", "DATABASE_URL", "CONTENT_PRODUCTS_PATH", "DUPLICATE_WINDOW_HOURS"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings(_env_file=None)
    assert settings.smtp_enabled is False
    assert settings.smtp_host == "smtp.yandex.ru"
    assert settings.smtp_port == 587
    assert settings.smtp_use_starttls is True
    assert settings.trust_proxy is False
    assert settings.celery_broker_url == "memory://"
    assert settings.database_url.startswith("sqlite:///")
    assert settings.content_products_path == (BACKEND_DIR.parent / "content" / "products.json").resolve()
    assert settings.duplicate_window_hours == 24.0

def test_duplicate_window_hours_env_override(monkeypatch) -> None:
    monkeypatch.setenv("DUPLICATE_WINDOW_HOURS", "2.5")
    settings = Settings(_env_file=None)
    assert settings.duplicate_window_hours == 2.5
