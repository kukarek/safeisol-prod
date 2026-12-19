"""Lead notification lifecycle: explicit enqueue, delivery, persisted status.

Flow: the API saves the lead as ``pending`` and commits before calling
``enqueue_contact_email``. The Celery worker calls ``deliver_contact_email``,
which sends via SMTP and records ``sent`` or ``failed`` + ``error_message`` on the
row. If no real broker is configured the lead simply stays pending.
"""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.database import session_scope
from app.models import ContactRequest
from app.services.mailer import send_contact_notification

logger = logging.getLogger(__name__)


def broker_is_configured(settings: Settings) -> bool:
    """False for the local no-op broker (memory:// or empty), True otherwise."""
    broker = (settings.celery_broker_url or "").strip()
    return bool(broker) and not broker.startswith("memory://")


def enqueue_contact_email(contact_id: int, settings: Settings | None = None) -> bool:
    """Explicitly enqueue the Celery email task; return False when skipped.

    With ``CELERY_BROKER_URL`` unset / ``memory://`` nothing is enqueued: an
    in-process memory queue cannot be consumed by a separate worker process, so
    enqueuing would only leak messages. The saved lead stays pending and the
    situation is documented in README. Broker failures (for example Redis down)
    propagate to the caller, which must still return success to the visitor.
    """
    settings = settings or get_settings()
    if not broker_is_configured(settings):
        logger.info("Celery broker is not configured; contact %s stays pending (no task enqueued).", contact_id)
        return False

    from app.worker import send_notification_email

    send_notification_email.delay(contact_id)
    return True


def deliver_contact_email(
    contact_id: int,
    session_factory: sessionmaker[Session],
    settings: Settings | None = None,
) -> bool:
    """Send one lead notification and persist sent/failed status.

    Returns True when the message was sent and the row is ``sent``. Returns False
    when the lead no longer exists. On SMTP failure the row is marked ``failed``
    with ``error_message`` and the original exception is re-raised so the Celery
    task can retry.
    """
    settings = settings or get_settings()
    with session_scope(session_factory) as session:
        contact = session.get(ContactRequest, contact_id)
        if contact is None:
            logger.error("ContactRequest id=%s was not found; no email sent.", contact_id)
            return False

        try:
            send_contact_notification(contact, settings)
        except Exception as exc:
            logger.error("Failed to send notification email for contact %s: %s", contact_id, exc)
            contact.status = ContactRequest.STATUS_FAILED
            contact.error_message = str(exc)
            session.commit()
            raise

        contact.status = ContactRequest.STATUS_SENT
        contact.error_message = ""
        session.commit()
        logger.info("Notification email sent for contact %s.", contact_id)
        return True
