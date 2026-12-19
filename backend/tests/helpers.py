"""Shared test helpers. Catalog data below is synthetic test-only data.

The real content/products.json is owned by content-curator; tests never read or
modify it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import Settings
from app.models import ContactRequest
from app.services.deduplication import compute_lead_fingerprint

TEST_PRODUCTS: list[dict[str, Any]] = [
    {
        "id": 1,
        "title": "Аппарат тестовый",
        "slug": "test-apparat",
        "category": 10,
        "keywords": "тест, аппарат",
        "description": "Описание для теста",
        "content": {"brief_desc": "Кратко", "images": ["a.jpg"], "tables": [], "documents": []},
        "unexpected_extra_key": "must be dropped from the API response",
    },
    {
        "id": 2,
        "title": "Второй товар",
        "slug": "second-product",
        "category": 20,
        "keywords": None,
        "description": None,
        "content": {},
    },
]


def make_settings(base_dir: Path, **overrides: Any) -> Settings:
    """Isolated local settings: temp SQLite, synthetic catalog, no broker/SMTP."""
    products_path = base_dir / "content" / "products.json"
    products_path.parent.mkdir(parents=True, exist_ok=True)
    products_path.write_text(json.dumps(TEST_PRODUCTS, ensure_ascii=False), encoding="utf-8")

    values: dict[str, Any] = {
        "database_url": f"sqlite:///{(base_dir / 'test.sqlite3').as_posix()}",
        "content_products_path": products_path,
        "trust_proxy": False,
        "contact_rate_limit": 5,
        "contact_rate_window_seconds": 3600,
        "tracker_rate_limit": 120,
        "tracker_rate_window_seconds": 60,
        "celery_broker_url": "memory://",
        "celery_task_always_eager": False,
        "smtp_enabled": False,
        "smtp_from": "",
        "lead_email_to": "",
    }
    values.update(overrides)
    # _env_file=None: tests must not depend on backend/.env or the repo root .env.
    return Settings(_env_file=None, **values)


def create_contact(session_factory: Any, **overrides: Any) -> int:
    """Insert a lead directly (bypassing the API) and return its id."""
    values: dict[str, Any] = {
        "name": "Иван",
        "phone": "+7 900 000-00-00",
        "email": "ivan@example.com",
        "comment": "",
        "page_title": "",
        "status": ContactRequest.STATUS_PENDING,
    }
    values.update(overrides)
    values.setdefault(
        "fingerprint",
        compute_lead_fingerprint(
            values["name"], values["phone"], values["email"], values["comment"]
        ),
    )
    with session_factory() as session:
        contact = ContactRequest(**values)
        session.add(contact)
        session.commit()
        return contact.id
