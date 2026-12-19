"""New clean runtime tables. Legacy Django tables are never read or written.

``contact_requests`` and ``tracker_events`` mirror the legacy field semantics,
but live in their own tables and are created by the Alembic migration.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar

from sqlalchemy import BigInteger, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.database import Base, UTCDateTime, utcnow

# BIGSERIAL/BIGINT on PostgreSQL, INTEGER PRIMARY KEY (rowid alias) on SQLite.
_PK_TYPE = BigInteger().with_variant(Integer(), "sqlite")
# JSONB on PostgreSQL, plain JSON text on SQLite.
_JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")

# Copy of TrackerEvent.EVENT_TYPES from the legacy main/models.py, in the same order.
TRACKER_EVENT_TYPES: tuple[tuple[str, str], ...] = (
    ("lead_submit", "Отправка заявки"),
    ("phone_click", "Клик по телефону"),
    ("doc_download", "Скачивание документа"),
    ("product_view", "Просмотр товара"),
    ("product_tab", "Переключение вкладки товара"),
    ("product_image_view", "Просмотр изображения товара"),
    ("catalog_view", "Просмотр каталога"),
    ("category_view", "Просмотр категории"),
    ("breadcrumb_click", "Клик по хлебным крошкам"),
    ("search_query", "Поиск по сайту"),
    ("search_click", "Клик по результату поиска"),
    ("page_view", "Просмотр страницы"),
    ("scroll_depth", "Глубина скролла"),
    ("time_on_page", "Время на странице"),
)
TRACKER_EVENT_TYPE_VALUES: tuple[str, ...] = tuple(value for value, _label in TRACKER_EVENT_TYPES)


class ContactRequest(Base):
    """A lead form submission. Saved as pending before the email is enqueued."""

    __tablename__ = "contact_requests"

    STATUS_PENDING: ClassVar[str] = "pending"
    STATUS_SENT: ClassVar[str] = "sent"
    STATUS_FAILED: ClassVar[str] = "failed"
    STATUSES: ClassVar[tuple[str, ...]] = (STATUS_PENDING, STATUS_SENT, STATUS_FAILED)

    id: Mapped[int] = mapped_column(_PK_TYPE, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False, default="")
    page_title: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    # SHA-256 hex of the normalized (name, phone, email, comment) tuple; see
    # app/services/deduplication.py and migration 0002. page_title is metadata.
    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utcnow,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    status: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default=STATUS_PENDING,
        server_default=text("'pending'"),
    )
    error_message: Mapped[str] = mapped_column(Text, nullable=False, default="")

    __table_args__ = (
        Index("ix_contact_requests_status_created_at", "status", "created_at"),
        Index("ix_contact_requests_fingerprint_created_at", "fingerprint", "created_at"),
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging convenience
        return f"ContactRequest(id={self.id!r}, status={self.status!r})"


class TrackerEvent(Base):
    """A single tracker event (page views, clicks, leads, ...)."""

    __tablename__ = "tracker_events"

    # Exposed for parity with the legacy model; validation uses module constants.
    EVENT_TYPES: ClassVar[tuple[tuple[str, str], ...]] = TRACKER_EVENT_TYPES

    id: Mapped[int] = mapped_column(_PK_TYPE, primary_key=True, autoincrement=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    product: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    # ORM attribute is metadata_; the database column is named "metadata".
    metadata_: Mapped[Any] = mapped_column("metadata", _JSON_TYPE, nullable=False, default=dict)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str] = mapped_column(Text, nullable=False, default="")
    visitor_id: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    session_id: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utcnow,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    __table_args__ = (
        Index("ix_tracker_events_event_type_created_at", "event_type", "created_at"),
        Index("ix_tracker_events_visitor_id_created_at", "visitor_id", "created_at"),
        Index("ix_tracker_events_created_at", "created_at"),
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging convenience
        return f"TrackerEvent(id={self.id!r}, event_type={self.event_type!r})"
