"""Operator CLI (no admin UI): resend lead notification emails.

Examples (run from backend/):

    python -m app.cli resend-pending --sync
    python -m app.cli resend-pending --include-failed --limit 50
    python -m app.cli resend-pending            # enqueue through Celery

Pending leads are selected by default. ``--sync`` sends directly over SMTP in
this process and needs no broker; without it the task is enqueued (the worker
must be running and CELERY_BROKER_URL must point at the real broker).
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence

from sqlalchemy import select

from app.config import Settings, get_settings
from app.database import make_engine, make_session_factory, session_scope
from app.models import ContactRequest
from app.services.notifications import (
    broker_is_configured,
    deliver_contact_email,
    enqueue_contact_email,
)


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="Safeisol backend operator commands (no admin UI).",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    resend = subparsers.add_parser(
        "resend-pending",
        help="Resend lead notification emails (pending leads by default).",
    )
    resend.add_argument(
        "--limit",
        type=_positive_int,
        default=100,
        help="Maximum number of leads to process (default: 100).",
    )
    resend.add_argument(
        "--include-failed",
        action="store_true",
        help="Also retry leads whose status is failed.",
    )
    resend.add_argument(
        "--sync",
        action="store_true",
        help="Send immediately in this process over SMTP (no Celery broker needed).",
    )
    return parser


def resend_pending(
    settings: Settings,
    *,
    limit: int = 100,
    include_failed: bool = False,
    sync: bool = False,
) -> int:
    """Process matching leads; return the number of leads that could not be processed."""
    statuses = [ContactRequest.STATUS_PENDING]
    if include_failed:
        statuses.append(ContactRequest.STATUS_FAILED)

    engine = make_engine(settings)
    session_factory = make_session_factory(engine)
    try:
        with session_scope(session_factory) as session:
            lead_ids = list(
                session.scalars(
                    select(ContactRequest.id)
                    .where(ContactRequest.status.in_(statuses))
                    .order_by(ContactRequest.created_at, ContactRequest.id)
                    .limit(limit)
                )
            )

        if not lead_ids:
            print("No leads to process.")
            return 0

        if not sync and not broker_is_configured(settings):
            print(
                f"Celery broker is not configured ({settings.celery_broker_url!r}); "
                f"{len(lead_ids)} lead(s) were not processed. "
                "Use --sync to send now or set CELERY_BROKER_URL."
            )
            return 1

        failures = 0
        for lead_id in lead_ids:
            if sync:
                try:
                    sent = deliver_contact_email(lead_id, session_factory, settings)
                except Exception as exc:
                    failures += 1
                    print(f"[{lead_id}] failed: {exc}")
                else:
                    if sent:
                        print(f"[{lead_id}] sent")
                    else:
                        print(f"[{lead_id}] not found (skipped)")
            else:
                try:
                    enqueued = enqueue_contact_email(lead_id, settings)
                except Exception as exc:
                    failures += 1
                    print(f"[{lead_id}] could not enqueue: {exc}")
                else:
                    if enqueued:
                        print(f"[{lead_id}] enqueued")
                    else:
                        print(f"[{lead_id}] not enqueued (no real broker configured)")

        if failures:
            print(f"{failures} of {len(lead_ids)} lead(s) could not be processed.")
        else:
            print(f"Processed {len(lead_ids)} lead(s).")
        return failures
    finally:
        engine.dispose()


def main(argv: Sequence[str] | None = None, settings: Settings | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    resolved_settings = settings or get_settings()

    if args.command == "resend-pending":
        failures = resend_pending(
            resolved_settings,
            limit=args.limit,
            include_failed=args.include_failed,
            sync=args.sync,
        )
        return 1 if failures else 0

    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
