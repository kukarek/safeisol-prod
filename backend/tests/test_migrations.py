"""Migration test: 0002 must backfill fingerprints for pre-existing leads.

Runs the real Alembic environment in subprocesses against a temporary SQLite file.
No production database or container is touched.
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from app.config import BACKEND_DIR
from app.services.deduplication import compute_lead_fingerprint

# Columns: name, phone, email, comment, page_title, status, error_message
PREEXISTING_ROWS = [
    (
        "  Иван   Петров ",
        "+7 (900) 000-00-00",
        "Ivan@Example.COM",
        "  Хочу   КП\nсрочно ",
        "Каталог",
        "pending",
        "",
    ),
    (
        "иван петров",
        "79000000000",
        "ivan@example.com",
        "хочу кп срочно",
        "Другая страница",
        "failed",
        "smtp down",
    ),
    (
        "Мария",
        "+7 900 111-22-33",
        "maria@example.com",
        "",
        "",
        "sent",
        "",
    ),
]


def _run_alembic(database_url: str, *args: str) -> None:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    completed = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert completed.returncode == 0, (
        f"alembic {' '.join(args)} failed:\n"
        f"STDOUT:\n{completed.stdout}\n"
        f"STDERR:\n{completed.stderr}"
    )


def test_migration_0002_backfills_existing_contact_rows(tmp_path: Path) -> None:
    db_path = tmp_path / "migration.sqlite3"
    database_url = f"sqlite:///{db_path.as_posix()}"

    _run_alembic(database_url, "upgrade", "0001_initial")

    connection = sqlite3.connect(db_path)
    try:
        connection.executemany(
            "INSERT INTO contact_requests "
            "(name, phone, email, comment, page_title, status, error_message) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            PREEXISTING_ROWS,
        )
        connection.commit()
    finally:
        connection.close()

    _run_alembic(database_url, "upgrade", "head")

    connection = sqlite3.connect(db_path)
    try:
        columns = {row[1]: row for row in connection.execute("PRAGMA table_info(contact_requests)")}
        assert columns["fingerprint"][3] == 1  # NOT NULL

        indexes = {row[1] for row in connection.execute("PRAGMA index_list(contact_requests)")}
        assert "ix_contact_requests_fingerprint_created_at" in indexes
        assert "ix_contact_requests_status_created_at" in indexes

        rows = connection.execute(
            "SELECT name, phone, email, comment, fingerprint "
            "FROM contact_requests ORDER BY id"
        ).fetchall()
        assert len(rows) == len(PREEXISTING_ROWS)
        for name, phone, email, comment, fingerprint in rows:
            assert fingerprint == compute_lead_fingerprint(name, phone, email, comment)

        # Formatting/case/page_title differences collapse to one fingerprint.
        assert rows[0][4] == rows[1][4]
        assert rows[2][4] != rows[0][4]

        revision = connection.execute("SELECT version_num FROM alembic_version").fetchone()[0]
        assert revision == "0002_contact_fingerprint"
    finally:
        connection.close()
