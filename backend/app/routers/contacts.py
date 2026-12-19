"""POST /api/send_contacts/ (alias POST /form/) - lead form endpoint.

Accepts application/x-www-form-urlencoded, multipart/form-data and JSON. A lead
that is identical to a recent one inside DUPLICATE_WINDOW_HOURS (fingerprint of
normalized name, phone, email, comment) is rejected with HTTP 409 and is neither
saved nor enqueued. Otherwise the lead is saved first with status=pending and the
Celery task is then enqueued explicitly. An enqueue failure is logged and never
loses the lead or fails the visitor-facing request.

The per-IP contact rate limit (5/hour) is shared by /api/send_contacts/ and /form/,
is evaluated before validation/duplicate checks, and therefore also counts
duplicate (409) attempts.
"""

from __future__ import annotations

import json
import logging
from typing import Any
from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import Settings
from app.deps import enforce_contact_rate_limit, get_db
from app.services.deduplication import create_contact_if_not_duplicate
from app.services.notifications import enqueue_contact_email
from app.services.validation import validate_contact_payload

logger = logging.getLogger(__name__)
router = APIRouter(tags=["contact"])

FORM_MEDIA_TYPES = {"application/x-www-form-urlencoded", "multipart/form-data"}
JSON_MEDIA_TYPE = "application/json"
ERROR_BAD_BODY = "Некорректные данные запроса."


def _invalid(errors: dict[str, list[str]], status_code: int = 400) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"success": False, "errors": errors})


def _duplicate_response() -> JSONResponse:
    """HTTP 409 contract for an identical lead submitted inside the window."""
    return JSONResponse(
        status_code=409,
        content={"success": False, "code": "duplicate", "message": "Заявка уже отправлена."},
    )


async def _read_payload(request: Request) -> tuple[dict[str, Any] | None, dict[str, list[str]]]:
    """Parse the body according to Content-Type, with a best-effort fallback."""
    media_type = (request.headers.get("content-type") or "").split(";", 1)[0].strip().lower()

    if media_type == JSON_MEDIA_TYPE:
        try:
            data = await request.json()
        except Exception:
            return None, {"__all__": [ERROR_BAD_BODY]}
        if not isinstance(data, dict):
            return None, {"__all__": ["Ожидается JSON-объект."]}
        return data, {}

    if media_type in FORM_MEDIA_TYPES:
        try:
            form = await request.form()
        except Exception:
            return None, {"__all__": [ERROR_BAD_BODY]}
        # QueryDict.get() in the legacy stack returned the last duplicate value.
        payload: dict[str, Any] = {}
        for key in form.keys():
            values = form.getlist(key)
            payload[key] = values[-1] if values else ""
        return payload, {}

    # No or unknown Content-Type: accept a raw JSON object, then urlencoded text.
    try:
        body = await request.body()
    except Exception:
        return None, {"__all__": [ERROR_BAD_BODY]}
    if not body:
        return {}, {}

    try:
        data = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        data = None
    if isinstance(data, dict):
        return data, {}

    try:
        parsed = parse_qs(body.decode("utf-8"), keep_blank_values=True)
    except UnicodeDecodeError:
        parsed = {}
    if parsed:
        return {key: values[-1] for key, values in parsed.items()}, {}
    return None, {"__all__": [ERROR_BAD_BODY]}


@router.post("/api/send_contacts/", summary="Create a contact request (lead)")
@router.post("/form/", summary="Alias of POST /api/send_contacts/ used by the legacy site")
async def send_contacts(
    request: Request,
    rate_limit_check: None = Depends(enforce_contact_rate_limit),
    session: Session = Depends(get_db),
) -> JSONResponse:
    settings: Settings = request.app.state.settings

    payload, parse_errors = await _read_payload(request)
    if payload is None:
        return _invalid(parse_errors)

    cleaned, errors = validate_contact_payload(payload)
    if errors:
        return _invalid(errors)

    try:
        # Duplicate check + insert are atomic for the fingerprint (advisory lock on
        # PostgreSQL, BEGIN IMMEDIATE on SQLite). created_at uses the injectable clock.
        contact = create_contact_if_not_duplicate(
            session,
            name=cleaned["name"],
            phone=cleaned["phone"],
            email=cleaned["email"],
            comment=cleaned["comment"],
            page_title=cleaned["page_title"],
            window_hours=settings.duplicate_window_hours,
            now=request.app.state.clock(),
        )
    except Exception:
        # The dedup service has already rolled the transaction back.
        session.rollback()
        logger.exception("Could not save contact request")
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "Не удалось сохранить заявку. Попробуйте позже."},
        )

    if contact is None:
        # Identical lead inside the window: no new row, no enqueue, no email.
        logger.info("Duplicate contact request rejected; no new lead saved or enqueued.")
        return _duplicate_response()

    contact_id = contact.id
    try:
        enqueue_contact_email(contact_id, settings)
    except Exception:
        # The lead is already committed. Never fail the visitor-facing request
        # because the broker is unavailable; the worker/CLI can resend later.
        logger.exception(
            "Could not enqueue email task for contact request %s; lead is saved as pending.",
            contact_id,
        )

    return JSONResponse(status_code=200, content={"success": True})
