"""SQLAlchemy engine/session helpers and shared column types.

The app is synchronous on purpose. The engine lives on ``app.state`` (created in
``create_app``), so tests get an isolated database by passing Settings.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, Engine, create_engine
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.types import TypeDecorator

from app.config import Settings


class Base(DeclarativeBase):
    """Declarative base for the new tables (contact_requests, tracker_events)."""


class UTCDateTime(TypeDecorator):
    """Timezone-aware UTC datetimes on every supported database.

    PostgreSQL stores TIMESTAMPTZ directly. SQLite has no native timezone type,
    so values are stored as naive UTC text and tagged as UTC when read back.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


def utcnow() -> datetime:
    """Current time as an aware UTC datetime."""
    return datetime.now(timezone.utc)


def make_engine(settings: Settings) -> Engine:
    options: dict[str, Any] = {"pool_pre_ping": True}
    if settings.database_url.startswith("sqlite"):
        # FastAPI/TestClient and worker threads may use the connection from
        # another thread; SQLite needs this opt-in.
        options["connect_args"] = {"check_same_thread": False}
    return create_engine(settings.database_url, **options)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


@contextmanager
def session_scope(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    """Yield a session and always close it. Callers commit explicitly."""
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
