"""POST /api/track/ - store tracker events (no external geo lookup here).

Validation and Russian error messages mirror main/views/api.py: missing
event_type/url -> "event_type и url обязательны", unknown type ->
"Неизвестный event_type: <value>". Geo enrichment is out of scope; the payload
is stored as received.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.deps import enforce_tracker_rate_limit, get_client_ip, get_db
from app.models import TRACKER_EVENT_TYPE_VALUES, TrackerEvent

logger = logging.getLogger(__name__)
router = APIRouter(tags=["tracker"])

MAX_URL_LENGTH = 1024
MAX_TEXT_FIELD_LENGTH = 255
MAX_COOKIE_ID_LENGTH = 64
MAX_IP_LENGTH = 64


def _failure(message: str, status_code: int = 400) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"success": False, "message": message})


def _coerce_optional_text(value: Any) -> str | None:
    """Legacy CharField-ish coercion for product/category; None means invalid."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return str(value)
    return None


@router.post("/api/track/", summary="Store a tracker event")
async def track_event(
    request: Request,
    rate_limit_check: None = Depends(enforce_tracker_rate_limit),
    session: Session = Depends(get_db),
) -> JSONResponse:
    try:
        data = await request.json()
    except Exception:
        return _failure("Некорректный JSON.")
    if not isinstance(data, dict):
        return _failure("Ожидается JSON-объект.")

    event_type = data.get("event_type")
    url = data.get("url", "")

    event_type_missing = event_type is None or (isinstance(event_type, str) and not event_type.strip())
    url_missing = url is None or (isinstance(url, str) and not url.strip())
    if event_type_missing or url_missing or not isinstance(url, str):
        return _failure("event_type и url обязательны")

    if not isinstance(event_type, str) or event_type not in TRACKER_EVENT_TYPE_VALUES:
        return _failure(f"Неизвестный event_type: {event_type}")

    if len(url) > MAX_URL_LENGTH:
        return _failure(f"url слишком длинный (максимум {MAX_URL_LENGTH} символа)")

    product = _coerce_optional_text(data.get("product"))
    if product is None or len(product) > MAX_TEXT_FIELD_LENGTH:
        return _failure(f"Некорректное значение product (строка до {MAX_TEXT_FIELD_LENGTH} символов)")
    category = _coerce_optional_text(data.get("category"))
    if category is None or len(category) > MAX_TEXT_FIELD_LENGTH:
        return _failure(f"Некорректное значение category (строка до {MAX_TEXT_FIELD_LENGTH} символов)")

    metadata = data.get("metadata", {})
    if metadata is None:
        metadata = {}

    event = TrackerEvent(
        event_type=event_type,
        url=url,
        product=product,
        category=category,
        # The legacy model's JSONField attribute is called "metadata"; the ORM
        # attribute is metadata_ because Declarative reserves .metadata.
        metadata_=metadata,
        ip_address=get_client_ip(request)[:MAX_IP_LENGTH],
        user_agent=request.headers.get("user-agent", ""),
        visitor_id=(request.cookies.get("visitor_id") or "")[:MAX_COOKIE_ID_LENGTH],
        session_id=(request.cookies.get("session_id") or "")[:MAX_COOKIE_ID_LENGTH],
    )
    try:
        session.add(event)
        session.commit()
    except Exception:
        session.rollback()
        logger.exception("Could not save tracker event")
        return _failure("Внутренняя ошибка", status_code=500)

    return JSONResponse(status_code=200, content={"success": True})
