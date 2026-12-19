"""Add contact_requests.fingerprint, backfill existing leads, index for dedup.

Revision ID: 0002_contact_fingerprint
Revises: 0001_initial
Create Date: 2026-12-19

The fingerprint is a SHA-256 hex digest of the normalized (name, phone, email,
comment) tuple, mirroring app/services/deduplication.py. page_title, IP and
User-Agent are not part of it. Existing rows (including the owner's test leads)
are backfilled before the column becomes NOT NULL.

Works on SQLite (Alembic batch mode recreates the table for the NOT NULL change)
and PostgreSQL (plain ALTER TABLE). No other table is touched.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op

revision: str = "0002_contact_fingerprint"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_WHITESPACE_RE = re.compile(r"\s+")
_NON_DIGIT_RE = re.compile(r"\D")


# --- Fingerprint helpers -------------------------------------------------------
# Kept self-contained so this historical migration does not change if application
# code is refactored. They must stay byte-for-byte equivalent to
# app/services/deduplication.py; tests/test_migrations.py asserts the parity.


def _normalize_text(value: object) -> str:
    text_value = "" if value is None else str(value)
    return _WHITESPACE_RE.sub(" ", text_value).strip().casefold()


def _normalize_phone(value: object) -> str:
    text_value = "" if value is None else str(value)
    return _NON_DIGIT_RE.sub("", text_value)


def _fingerprint(name: object, phone: object, email: object, comment: object) -> str:
    payload = json.dumps(
        [
            _normalize_text(name),
            _normalize_phone(phone),
            _normalize_text(email),
            _normalize_text(comment),
        ],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def upgrade() -> None:
    op.add_column(
        "contact_requests",
        sa.Column("fingerprint", sa.String(length=64), nullable=True),
    )

    if context.is_offline_mode():
        # --sql renders DDL only; a data backfill requires a live connection. The
        # emitted script is a schema preview: the online migration (alembic upgrade
        # head) performs the backfill before fingerprint becomes NOT NULL.
        op.execute(
            sa.text(
                "-- WARNING: offline (--sql) mode skips the contact_requests.fingerprint "
                "backfill; run 'alembic upgrade head' online against the real database."
            )
        )
    else:
        bind = op.get_bind()
        rows = bind.execute(
            sa.text("SELECT id, name, phone, email, comment FROM contact_requests")
        ).mappings().all()
        if rows:
            bind.execute(
                sa.text("UPDATE contact_requests SET fingerprint = :fingerprint WHERE id = :id"),
                [
                    {
                        "id": row["id"],
                        "fingerprint": _fingerprint(
                            row["name"], row["phone"], row["email"], row["comment"]
                        ),
                    }
                    for row in rows
                ],
            )

    # SQLite cannot add a NOT NULL column without a default / alter constraints in
    # place, so batch mode recreates the table there; PostgreSQL gets plain ALTERs.
    with op.batch_alter_table("contact_requests") as batch_op:
        batch_op.alter_column(
            "fingerprint",
            existing_type=sa.String(length=64),
            nullable=False,
        )
        batch_op.create_index(
            "ix_contact_requests_fingerprint_created_at",
            ["fingerprint", "created_at"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("contact_requests") as batch_op:
        batch_op.drop_index("ix_contact_requests_fingerprint_created_at")
        batch_op.drop_column("fingerprint")
