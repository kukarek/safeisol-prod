"""Initial clean tables: contact_requests and tracker_events.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-19

No historical Django data is migrated: these are new tables for the FastAPI
runtime. Public URLs and legacy tables are untouched.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "contact_requests",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("phone", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("page_title", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("status", sa.String(length=10), server_default=sa.text("'pending'"), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_contact_requests_status_created_at",
        "contact_requests",
        ["status", "created_at"],
        unique=False,
    )

    op.create_table(
        "tracker_events",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("url", sa.String(length=1024), nullable=False),
        sa.Column("product", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=255), nullable=False),
        sa.Column(
            "metadata",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=False),
        sa.Column("visitor_id", sa.String(length=64), nullable=False),
        sa.Column("session_id", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_tracker_events_event_type_created_at",
        "tracker_events",
        ["event_type", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_tracker_events_visitor_id_created_at",
        "tracker_events",
        ["visitor_id", "created_at"],
        unique=False,
    )
    op.create_index("ix_tracker_events_created_at", "tracker_events", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_tracker_events_created_at", table_name="tracker_events")
    op.drop_index("ix_tracker_events_visitor_id_created_at", table_name="tracker_events")
    op.drop_index("ix_tracker_events_event_type_created_at", table_name="tracker_events")
    op.drop_table("tracker_events")

    op.drop_index("ix_contact_requests_status_created_at", table_name="contact_requests")
    op.drop_table("contact_requests")
