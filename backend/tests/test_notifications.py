from __future__ import annotations

import pytest

from app.config import Settings
from app.models import ContactRequest
from app.services import notifications
from app.services.mailer import (
    EmailNotConfiguredError,
    build_contact_email,
    build_contact_message,
)
from tests.helpers import create_contact


def email_settings(**overrides) -> Settings:
    values = {
        "smtp_enabled": True,
        "smtp_host": "smtp.yandex.ru",
        "smtp_port": 587,
        "smtp_use_starttls": True,
        "smtp_username": "user",
        "smtp_password": "secret",
        "smtp_from": "from@example.com",
        "lead_email_to": "to@example.com",
        "celery_broker_url": "memory://",
        "database_url": "sqlite://",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def make_contact(**overrides) -> ContactRequest:
    values = {
        "name": "Иван",
        "phone": "+7 900 000-00-00",
        "email": "ivan@example.com",
        "comment": "Хочу КП",
        "page_title": "Каталог",
    }
    values.update(overrides)
    return ContactRequest(**values)


def test_message_matches_legacy_body_with_page_title() -> None:
    assert build_contact_message(make_contact()) == (
        "Имя: Иван\n"
        "Телефон: +7 900 000-00-00\n"
        "Email: ivan@example.com\n"
        "Страница: Каталог\n"
        "\n"
        "Хочу КП"
    )


def test_message_uses_legacy_missing_page_title_fallback() -> None:
    assert build_contact_message(make_contact(page_title="", comment="")) == (
        "Имя: Иван\n"
        "Телефон: +7 900 000-00-00\n"
        "Email: ivan@example.com\n"
        "Страница: не определена"
    )


def test_email_subject_from_and_recipients() -> None:
    message, recipients = build_contact_email(
        make_contact(),
        email_settings(lead_email_to="one@example.com, two@example.com"),
    )
    assert recipients == ["one@example.com", "two@example.com"]
    assert message["Subject"] == "Новая заявка!"
    assert message["From"] == "from@example.com"
    assert message["To"] == "one@example.com, two@example.com"
    assert message["Message-ID"]
    body = message.get_content()
    assert "Имя: Иван" in body
    assert "Страница: Каталог" in body


def test_sending_is_disabled_by_default() -> None:
    settings = email_settings(smtp_enabled=False)
    with pytest.raises(EmailNotConfiguredError):
        build_contact_email(make_contact(), settings)


def test_missing_recipient_or_sender_is_a_configuration_error() -> None:
    with pytest.raises(EmailNotConfiguredError):
        build_contact_email(make_contact(), email_settings(lead_email_to=""))
    with pytest.raises(EmailNotConfiguredError):
        build_contact_email(make_contact(), email_settings(smtp_from=""))


def test_smtp_transport_uses_starttls_login_and_send(monkeypatch) -> None:
    from app.services import mailer

    events: list[tuple] = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=None):
            events.append(("connect", host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, *exc_info):
            events.append(("quit",))
            return False

        def ehlo(self):
            events.append(("ehlo",))

        def starttls(self, context=None):
            events.append(("starttls", context is not None))

        def login(self, username, password):
            events.append(("login", username, password))

        def send_message(self, message, from_addr=None, to_addrs=None):
            events.append(("send", from_addr, list(to_addrs or [])))

    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    settings = email_settings()
    message, recipients = build_contact_email(make_contact(), settings)
    mailer.send_email_message(message, settings, recipients)

    assert ("connect", "smtp.yandex.ru", 587, 15) in events
    assert ("starttls", True) in events
    assert ("login", "user", "secret") in events
    assert ("send", "from@example.com", ["to@example.com"]) in events
    assert events[-1] == ("quit",)


def test_deliver_marks_lead_sent(session_factory, monkeypatch) -> None:
    contact_id = create_contact(session_factory)
    delivered: list[int] = []
    monkeypatch.setattr(
        notifications,
        "send_contact_notification",
        lambda contact, settings: delivered.append(contact.id),
    )

    assert notifications.deliver_contact_email(contact_id, session_factory, email_settings()) is True
    assert delivered == [contact_id]
    with session_factory() as session:
        lead = session.get(ContactRequest, contact_id)
        assert lead.status == ContactRequest.STATUS_SENT
        assert lead.error_message == ""


def test_deliver_marks_lead_failed_saves_error_and_reraises(session_factory, monkeypatch) -> None:
    contact_id = create_contact(session_factory)

    def fail(contact, settings):
        raise RuntimeError("SMTP down")

    monkeypatch.setattr(notifications, "send_contact_notification", fail)
    with pytest.raises(RuntimeError, match="SMTP down"):
        notifications.deliver_contact_email(contact_id, session_factory, email_settings())
    with session_factory() as session:
        lead = session.get(ContactRequest, contact_id)
        assert lead.status == ContactRequest.STATUS_FAILED
        assert lead.error_message == "SMTP down"


def test_deliver_unknown_contact_returns_false_without_sending(session_factory, monkeypatch) -> None:
    called: list[int] = []
    monkeypatch.setattr(
        notifications,
        "send_contact_notification",
        lambda contact, settings: called.append(contact.id),
    )
    assert notifications.deliver_contact_email(987654, session_factory, email_settings()) is False
    assert called == []


def test_enqueue_is_a_noop_without_a_real_broker(monkeypatch) -> None:
    from app.worker import send_notification_email

    calls: list[int] = []
    monkeypatch.setattr(send_notification_email, "delay", calls.append)
    settings = email_settings(celery_broker_url="memory://")
    assert notifications.enqueue_contact_email(42, settings) is False
    assert calls == []


def test_enqueue_publishes_celery_task_when_broker_is_configured(monkeypatch) -> None:
    from app.worker import send_notification_email

    calls: list[int] = []
    monkeypatch.setattr(send_notification_email, "delay", calls.append)
    settings = email_settings(celery_broker_url="redis://redis:6379/0")
    assert notifications.enqueue_contact_email(42, settings) is True
    assert calls == [42]


def test_worker_task_name_and_retry_configuration() -> None:
    from app.worker import app as celery_app
    from app.worker import send_notification_email

    assert send_notification_email.name == "app.worker.send_notification_email"
    assert send_notification_email.max_retries == 3
    assert "app.worker.send_notification_email" in celery_app.tasks
