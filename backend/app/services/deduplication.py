"""Lead deduplication: stable fingerprint, recent-duplicate lookup, race-safe insert.

Fingerprint inputs and normalization (page_title, IP and User-Agent are ignored):

- name: trim, collapse whitespace, casefold
- phone: keep digits only (leading "+" and all separators are dropped; country-code
  prefixes are not rewritten, so "+7..." and "8..." remain different)
- email: trim, collapse whitespace, casefold
- comment: trim, collapse whitespace, casefold (empty string when omitted)

The four normalized values are serialized as a JSON array and hashed with SHA-256
(lowercase hex, 64 characters).

Concurrency:

- PostgreSQL: a transaction-scoped advisory lock (`pg_advisory_xact_lock`) keyed by
  the fingerprint is taken before the recent-duplicate SELECT; the SELECT and INSERT
  run in that same transaction, so a concurrent identical submission waits and then
  sees the committed row.
- SQLite (local/tests): `BEGIN IMMEDIATE` acquires the database write lock before the
  SELECT, serializing identical submissions across connections/processes.
- A sliding window cannot be expressed with a plain UNIQUE constraint (the same lead
  is allowed again after the window), hence the lock. See README for the assumptions.

The service must be the first statement on a fresh session (the router's
`get_db` dependency provides one).
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import utcnow
from app.models import ContactRequest

_WHITESPACE_RE = re.compile(r"\s+")
_NON_DIGIT_RE = re.compile(r"\D")


def normalize_text(value: str | None) -> str:
    """Trim, collapse internal whitespace and casefold; None becomes ""."""
    text_value = "" if value is None else str(value)
    return _WHITESPACE_RE.sub(" ", text_value).strip().casefold()


def normalize_phone(value: str | None) -> str:
    """Keep only digits (the leading "+" and separators are irrelevant)."""
    text_value = "" if value is None else str(value)
    return _NON_DIGIT_RE.sub("", text_value)


def fingerprint_payload(name: str | None, phone: str | None, email: str | None, comment: str | None) -> list[str]:
    """The four normalized fields that identify a lead."""
    return [normalize_text(name), normalize_phone(phone), normalize_text(email), normalize_text(comment)]


def compute_lead_fingerprint(
    name: str | None,
    phone: str | None,
    email: str | None,
    comment: str | None,
) -> str:
    """SHA-256 hex digest of the normalized lead (page_title/IP/User-Agent excluded)."""
    serialized = json.dumps(
        fingerprint_payload(name, phone, email, comment),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _advisory_lock_key(fingerprint: str) -> int:
    """Use the first 64 bits of the SHA-256 digest as a signed bigint lock key."""
    key = int(fingerprint[:16], 16)
    if key >= (1 << 63):
        key -= 1 << 64
    return key


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def acquire_lead_lock(session: Session, fingerprint: str) -> None:
    """Serialize the duplicate check and insert for one fingerprint."""
    dialect_name = session.get_bind().dialect.name
    if dialect_name == "postgresql":
        session.execute(
            text("SELECT pg_advisory_xact_lock(:key)"),
            {"key": _advisory_lock_key(fingerprint)},
        )
    elif dialect_name == "sqlite":
        # pysqlite defers BEGIN until the first DML; make this first statement a
        # write transaction so the following SELECT cannot race another writer.
        session.execute(text("BEGIN IMMEDIATE"))


def find_recent_duplicate_id(
    session: Session,
    fingerprint: str,
    *,
    window_hours: float,
    now: datetime | None = None,
) -> int | None:
    """Return the id of a matching lead created at/after (now - window), if any."""
    current = _ensure_utc(now or utcnow())
    cutoff = current - timedelta(hours=window_hours)
    statement = (
        select(ContactRequest.id)
        .where(
            ContactRequest.fingerprint == fingerprint,
            ContactRequest.created_at >= cutoff,
        )
        .limit(1)
    )
    return session.scalar(statement)


def create_contact_if_not_duplicate(
    session: Session,
    *,
    name: str,
    phone: str,
    email: str,
    comment: str,
    page_title: str,
    window_hours: float,
    now: datetime | None = None,
) -> ContactRequest | None:
    """Atomically save a lead unless a recent identical one exists.

    Returns the committed ContactRequest on insert, or None when a matching lead
    exists within the window (nothing is inserted and the transaction is rolled
    back). Any exception is rolled back and re-raised. The caller must enqueue the
    notification only when a contact is returned.
    """
    current = _ensure_utc(now or utcnow())
    fingerprint = compute_lead_fingerprint(name, phone, email, comment)
    try:
        acquire_lead_lock(session, fingerprint)
        if (
            find_recent_duplicate_id(
                session, fingerprint, window_hours=window_hours, now=current
            )
            is not None
        ):
            session.rollback()
            return None

        contact = ContactRequest(
            name=name,
            phone=phone,
            email=email,
            comment=comment,
            page_title=page_title,
            fingerprint=fingerprint,
            created_at=current,
            status=ContactRequest.STATUS_PENDING,
        )
        session.add(contact)
        session.commit()
        return contact
    except Exception:
        session.rollback()
        raise
