"""SMTP delivery for lead notifications (legacy NotifyManager semantics).

Subject, recipient, body layout and "Страница: не определена" fallback mirror
main/services/notify.py. No Django mail code is used; delivery is a plain
smtplib STARTTLS client. Sending stays disabled unless SMTP_ENABLED=true so a
local checkout never talks to a real mail server by accident.
"""

from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from app.config import Settings
from app.models import ContactRequest

logger = logging.getLogger(__name__)

EMAIL_SUBJECT = "Новая заявка!"


class EmailNotConfiguredError(RuntimeError):
    """SMTP delivery is disabled or required settings (from/to) are empty."""


def build_contact_message(contact: ContactRequest) -> str:
    """Plain-text body, identical to the legacy NotifyManager.send_mail body."""
    page_title = (contact.page_title or "").strip()
    if page_title:
        page_line = f"Страница: {page_title}"
    else:
        page_line = "Страница: не определена"

    message = f"""
Имя: {contact.name}
Телефон: {contact.phone}
Email: {contact.email}
{page_line}

{contact.comment}
""".strip()
    return message


def build_contact_email(contact: ContactRequest, settings: Settings) -> tuple[EmailMessage, list[str]]:
    """Build the message (subject + From/To + body); raises if not configured."""
    if not settings.smtp_enabled:
        raise EmailNotConfiguredError("SMTP отключён: установите SMTP_ENABLED=true.")
    recipients = settings.lead_recipients
    if not recipients:
        raise EmailNotConfiguredError("Не задан получатель заявок: LEAD_EMAIL_TO.")
    if not settings.smtp_from:
        raise EmailNotConfiguredError("Не задан отправитель писем: SMTP_FROM.")

    message = EmailMessage()
    message["Subject"] = EMAIL_SUBJECT
    message["From"] = settings.smtp_from
    message["To"] = ", ".join(recipients)
    message["Date"] = formatdate(localtime=True)
    sender_domain = settings.smtp_from.rpartition("@")[2] or "safeisol.local"
    message["Message-ID"] = make_msgid(domain=sender_domain)
    message.set_content(build_contact_message(contact))
    return message, recipients


def send_email_message(message: EmailMessage, settings: Settings, recipients: list[str]) -> None:
    """Deliver through SMTP + STARTTLS (smtp.yandex.ru:587 by default).

    Kept as a separate function so tests can monkeypatch it / smtplib.SMTP
    without a broker or a real mail server.
    """
    context = ssl.create_default_context()
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=settings.smtp_timeout_seconds) as client:
        client.ehlo()
        if settings.smtp_use_starttls:
            client.starttls(context=context)
            client.ehlo()
        if settings.smtp_username:
            client.login(settings.smtp_username, settings.smtp_password)
        client.send_message(message, from_addr=settings.smtp_from, to_addrs=recipients)


def send_contact_notification(contact: ContactRequest, settings: Settings) -> None:
    """Build and deliver one lead notification (raises on any failure)."""
    message, recipients = build_contact_email(contact, settings)
    send_email_message(message, settings, recipients)
