from __future__ import annotations

import re
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from sqlalchemy import select

from app.models import ContactRequest
from app.services.deduplication import (
    compute_lead_fingerprint,
    create_contact_if_not_duplicate,
    normalize_phone,
    normalize_text,
)

LEAD = {
    "name": "Иван",
    "phone": "+7 900 000-00-00",
    "email": "ivan@example.com",
    "comment": "Хочу КП",
}


def test_fingerprint_is_sha256_hex() -> None:
    fingerprint = compute_lead_fingerprint(**LEAD)
    assert re.fullmatch(r"[0-9a-f]{64}", fingerprint)


def test_normalization_makes_formatting_and_case_irrelevant() -> None:
    formatted = compute_lead_fingerprint(
        "  Иван   Петров ",
        "+7 (900) 000-00-00",
        "Ivan@Example.COM",
        "  Хочу   КП\nсрочно ",
    )
    canonical = compute_lead_fingerprint(
        "иван петров",
        "79000000000",
        "ivan@example.com",
        "хочу кп срочно",
    )
    assert formatted == canonical
    assert normalize_phone("+7 (900) 000-00-00") == "79000000000"
    assert normalize_text("  Иван   Петров ") == "иван петров"
    assert normalize_text("  Хочу   КП\nсрочно ") == "хочу кп срочно"


def test_fingerprint_changes_when_any_identity_field_changes() -> None:
    baseline = compute_lead_fingerprint(**LEAD)
    variants = [
        {**LEAD, "name": "Иван Иванович"},
        {**LEAD, "phone": "79000000001"},
        {**LEAD, "email": "other@example.com"},
        {**LEAD, "comment": "Другой комментарий"},
    ]
    for variant in variants:
        assert compute_lead_fingerprint(**variant) != baseline


def test_sqlite_concurrent_identical_submissions_insert_once(session_factory) -> None:
    now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    barrier = threading.Barrier(2)

    def submit() -> int | None:
        barrier.wait(timeout=5)
        with session_factory() as session:
            contact = create_contact_if_not_duplicate(
                session,
                name=LEAD["name"],
                phone=LEAD["phone"],
                email=LEAD["email"],
                comment=LEAD["comment"],
                page_title="Тест",
                window_hours=24,
                now=now,
            )
            return contact.id if contact is not None else None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _index: submit(), range(2)))

    assert sum(result is not None for result in results) == 1
    with session_factory() as session:
        rows = list(session.scalars(select(ContactRequest)))
    assert len(rows) == 1
    assert rows[0].fingerprint == compute_lead_fingerprint(**LEAD)
    assert rows[0].created_at == now


def test_recent_duplicate_lookup_respects_window_and_ignores_status(session_factory) -> None:
    from datetime import timedelta

    from app.services.deduplication import acquire_lead_lock, find_recent_duplicate_id

    now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    fingerprint = compute_lead_fingerprint(**LEAD)
    with session_factory() as session:
        contact = create_contact_if_not_duplicate(
            session,
            name=LEAD["name"],
            phone=LEAD["phone"],
            email=LEAD["email"],
            comment=LEAD["comment"],
            page_title="",
            window_hours=24,
            now=now,
        )
        assert contact is not None
        contact_id = contact.id

    with session_factory() as session:
        assert find_recent_duplicate_id(session, fingerprint, window_hours=24, now=now + timedelta(hours=1)) == contact_id
        assert find_recent_duplicate_id(session, fingerprint, window_hours=24, now=now + timedelta(hours=24)) == contact_id
        assert find_recent_duplicate_id(session, fingerprint, window_hours=24, now=now + timedelta(hours=24, seconds=1)) is None
        session.rollback()

    # Status does not matter: a failed/sent lead still blocks an identical lead in the window.
    with session_factory() as session:
        lead = session.get(ContactRequest, contact_id)
        lead.status = ContactRequest.STATUS_FAILED
        session.commit()

    with session_factory() as session:
        acquire_lead_lock(session, fingerprint)
        assert find_recent_duplicate_id(session, fingerprint, window_hours=24, now=now + timedelta(hours=1)) == contact_id
        session.rollback()
