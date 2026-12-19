from __future__ import annotations

from sqlalchemy import select

from app import cli
from app.models import ContactRequest
from app.services import notifications
from tests.helpers import create_contact


def test_cli_resend_pending_sync_sends_and_marks_sent(app, session_factory, monkeypatch, capsys) -> None:
    first = create_contact(session_factory, email="first@example.com")
    second = create_contact(session_factory, email="second@example.com")
    sent: list[int] = []
    monkeypatch.setattr(
        notifications,
        "send_contact_notification",
        lambda contact, settings: sent.append(contact.id),
    )

    exit_code = cli.main(["resend-pending", "--sync"], settings=app.state.settings)
    output = capsys.readouterr().out

    assert exit_code == 0
    assert sorted(sent) == [first, second]
    assert "Processed 2 lead(s)." in output
    with session_factory() as session:
        statuses = list(session.scalars(select(ContactRequest.status).order_by(ContactRequest.id)))
    assert statuses == [ContactRequest.STATUS_SENT, ContactRequest.STATUS_SENT]


def test_cli_resend_pending_enqueues_when_broker_is_configured(app, session_factory, monkeypatch, capsys) -> None:
    contact_id = create_contact(session_factory)
    settings = app.state.settings.model_copy(update={"celery_broker_url": "redis://redis:6379/0"})
    enqueued: list[int] = []
    monkeypatch.setattr(
        cli,
        "enqueue_contact_email",
        lambda lead_id, settings=None: enqueued.append(lead_id) or True,
    )

    exit_code = cli.main(["resend-pending"], settings=settings)
    output = capsys.readouterr().out

    assert exit_code == 0
    assert enqueued == [contact_id]
    assert f"[{contact_id}] enqueued" in output
    with session_factory() as session:
        lead = session.get(ContactRequest, contact_id)
    assert lead.status == ContactRequest.STATUS_PENDING


def test_cli_resend_pending_without_broker_explains_and_fails(app, session_factory, capsys) -> None:
    create_contact(session_factory)
    exit_code = cli.main(["resend-pending"], settings=app.state.settings)
    output = capsys.readouterr().out
    assert exit_code == 1
    assert "Celery broker is not configured" in output
    assert "--sync" in output


def test_cli_resend_pending_sync_records_smtp_failure(app, session_factory, monkeypatch, capsys) -> None:
    contact_id = create_contact(session_factory)

    def fail(contact, settings):
        raise RuntimeError("SMTP down")

    monkeypatch.setattr(notifications, "send_contact_notification", fail)
    exit_code = cli.main(["resend-pending", "--sync"], settings=app.state.settings)
    output = capsys.readouterr().out

    assert exit_code == 1
    assert f"[{contact_id}] failed: SMTP down" in output
    with session_factory() as session:
        lead = session.get(ContactRequest, contact_id)
    assert lead.status == ContactRequest.STATUS_FAILED
    assert lead.error_message == "SMTP down"
