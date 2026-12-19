"""Celery application and the lead notification email task.

Run a worker from backend/:

    celery -A app.worker worker --loglevel=INFO

Celery's ``-A app.worker`` finds the instance exported as ``app`` below. The
broker is CELERY_BROKER_URL (redis://redis:6379/0 in compose). The local
``memory://`` default exists only so the worker/API can start without Redis; the
API does not enqueue tasks to a memory broker (see app.services.notifications).
"""

from __future__ import annotations

import logging

from celery import Celery

from app.config import Settings, get_settings
from app.database import make_engine, make_session_factory
from app.services.mailer import EmailNotConfiguredError
from app.services.notifications import deliver_contact_email

logger = logging.getLogger(__name__)


def create_celery_app(settings: Settings | None = None) -> Celery:
    settings = settings or get_settings()
    celery_app = Celery("safeisol", broker=settings.celery_broker_url)
    celery_app.conf.update(
        task_always_eager=settings.celery_task_always_eager,
        task_ignore_result=True,
        # A dead broker should fail fast; the API catches the publish error and
        # leaves the committed lead pending.
        task_publish_retry=False,
        broker_connection_retry_on_startup=True,
        timezone="UTC",
        enable_utc=True,
        worker_hijack_root_logger=False,
        worker_prefetch_multiplier=1,
    )
    return celery_app


celery_app = create_celery_app()
# Export name expected by `celery -A app.worker worker`.
app = celery_app


@celery_app.task(
    bind=True,
    name="app.worker.send_notification_email",
    max_retries=3,
    default_retry_delay=60,
    ignore_result=True,
)
def send_notification_email(self, contact_id: int) -> None:
    """Send one lead notification; retry transient SMTP errors (up to 3 times).

    ``deliver_contact_email`` persists ``sent`` or ``failed`` + ``error_message``
    before retrying. A missing SMTP configuration is not transient, so it is
    recorded as failed and not retried.
    """
    settings = get_settings()
    engine = make_engine(settings)
    session_factory = make_session_factory(engine)
    try:
        deliver_contact_email(int(contact_id), session_factory, settings)
    except EmailNotConfiguredError as exc:
        logger.error("Email delivery is not configured; contact %s marked failed: %s", contact_id, exc)
    except Exception as exc:
        logger.warning("Email delivery failed for contact %s: %s; retrying", contact_id, exc)
        raise self.retry(exc=exc, countdown=settings.email_retry_delay_seconds)
    finally:
        engine.dispose()
