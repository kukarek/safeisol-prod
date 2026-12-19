from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import ContactRequest
from app.services.deduplication import compute_lead_fingerprint

VALID = {
    "name": "Иван",
    "phone": "+7 900 000-00-00",
    "email": "ivan@example.com",
    "comment": "Хочу КП",
    "page_title": "Каталог",
}

DUPLICATE_BODY = {
    "success": False,
    "code": "duplicate",
    "message": "Заявка уже отправлена.",
}


def _contacts(session_factory) -> list[ContactRequest]:
    with session_factory() as session:
        return list(session.scalars(select(ContactRequest).order_by(ContactRequest.id)))


@pytest.fixture
def enqueue_calls(monkeypatch):
    """Monkeypatch the enqueue used by the router; no broker is touched."""
    calls: list[tuple[int, object]] = []

    def fake_enqueue(contact_id, settings=None):
        calls.append((contact_id, settings))
        return True

    monkeypatch.setattr("app.routers.contacts.enqueue_contact_email", fake_enqueue)
    return calls


def test_form_post_saves_lead_and_enqueues_email(client, app, session_factory, enqueue_calls) -> None:
    response = client.post("/api/send_contacts/", data=VALID)
    assert response.status_code == 200
    assert response.json() == {"success": True}

    leads = _contacts(session_factory)
    assert len(leads) == 1
    lead = leads[0]
    assert (lead.name, lead.phone, lead.email, lead.comment, lead.page_title) == (
        VALID["name"],
        VALID["phone"],
        VALID["email"],
        VALID["comment"],
        VALID["page_title"],
    )
    assert lead.status == ContactRequest.STATUS_PENDING
    assert lead.error_message == ""
    assert lead.created_at.tzinfo is not None
    assert lead.created_at.utcoffset() == timedelta(0)
    assert enqueue_calls == [(lead.id, app.state.settings)]


def test_form_alias_accepts_multipart(client, session_factory, enqueue_calls) -> None:
    response = client.post(
        "/form/",
        files={
            "name": (None, "Пётр"),
            "phone": (None, "+7 900 111-11-11"),
            "email": (None, "petr@example.com"),
            "comment": (None, "Звонок"),
            "page_title": (None, "Контакты"),
        },
    )
    assert response.status_code == 200
    assert response.json() == {"success": True}
    lead = _contacts(session_factory)[0]
    assert lead.name == "Пётр"
    assert lead.phone == "+7 900 111-11-11"
    assert lead.email == "petr@example.com"
    assert lead.comment == "Звонок"
    assert lead.page_title == "Контакты"
    assert len(enqueue_calls) == 1


def test_json_body_supported_with_defaults_and_coercion(client, session_factory, enqueue_calls) -> None:
    response = client.post(
        "/api/send_contacts/",
        json={"name": "  Анна  ", "phone": 79001234567, "email": "anna@example.com"},
    )
    assert response.status_code == 200
    lead = _contacts(session_factory)[0]
    assert lead.name == "Анна"  # trimmed like DRF CharField
    assert lead.phone == "79001234567"  # numeric JSON values coerced to text
    assert lead.comment == ""
    assert lead.page_title == ""
    assert len(enqueue_calls) == 1


def test_missing_required_fields_return_400_without_saving(client, session_factory, enqueue_calls) -> None:
    response = client.post("/api/send_contacts/", data={})
    assert response.status_code == 400
    assert response.json() == {
        "success": False,
        "errors": {
            "name": ["Это поле обязательно."],
            "phone": ["Это поле обязательно."],
            "email": ["Это поле обязательно."],
        },
    }
    assert _contacts(session_factory) == []
    assert enqueue_calls == []


def test_blank_required_field_has_drf_blank_message(client, session_factory, enqueue_calls) -> None:
    response = client.post("/api/send_contacts/", data={**VALID, "name": "   "})
    assert response.status_code == 400
    assert response.json()["errors"] == {"name": ["Это поле не может быть пустым."]}
    assert _contacts(session_factory) == []
    assert enqueue_calls == []


@pytest.mark.parametrize("email", ["not-an-email", "missing@", "@example.com"])
def test_invalid_email(client, session_factory, enqueue_calls, email) -> None:
    response = client.post("/api/send_contacts/", data={**VALID, "email": email})
    assert response.status_code == 400
    assert response.json() == {
        "success": False,
        "errors": {"email": ["Введите корректный адрес электронной почты."]},
    }
    assert _contacts(session_factory) == []
    assert enqueue_calls == []


@pytest.mark.parametrize(
    ("field", "value", "max_length"),
    [
        ("name", "я" * 101, 100),
        ("phone", "1" * 51, 50),
        ("email", "a" * 243 + "@example.com", 254),
        ("page_title", "я" * 256, 255),
    ],
)
def test_field_length_limits(client, session_factory, enqueue_calls, field, value, max_length) -> None:
    response = client.post("/api/send_contacts/", data={**VALID, field: value})
    assert response.status_code == 400
    assert response.json()["errors"] == {
        field: [f"Убедитесь, что в этом поле не больше {max_length} символов."]
    }
    assert _contacts(session_factory) == []
    assert enqueue_calls == []


def test_values_at_length_limits_are_accepted(client, session_factory, enqueue_calls) -> None:
    payload = {
        **VALID,
        "name": "я" * 100,
        "phone": "1" * 50,
        "page_title": "я" * 255,
        "comment": "к" * 5000,  # legacy comment is a TextField (unbounded)
    }
    response = client.post("/api/send_contacts/", data=payload)
    assert response.status_code == 200
    lead = _contacts(session_factory)[0]
    assert len(lead.name) == 100
    assert len(lead.phone) == 50
    assert len(lead.page_title) == 255
    assert len(lead.comment) == 5000


def test_optional_fields_may_be_omitted_from_json(client, session_factory, enqueue_calls) -> None:
    response = client.post(
        "/api/send_contacts/",
        json={"name": "Иван", "phone": "123", "email": "tiny@example.com"},
    )
    assert response.status_code == 200
    lead = _contacts(session_factory)[0]
    assert lead.comment == ""
    assert lead.page_title == ""


def test_malformed_json_returns_400(client, session_factory, enqueue_calls) -> None:
    response = client.post(
        "/api/send_contacts/",
        content=b"{broken",
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 400
    assert response.json() == {
        "success": False,
        "errors": {"__all__": ["Некорректные данные запроса."]},
    }
    assert _contacts(session_factory) == []


def test_enqueue_failure_returns_success_and_lead_stays_pending(client, session_factory, monkeypatch, caplog) -> None:
    def boom(contact_id, settings=None):
        raise RuntimeError("redis is down")

    monkeypatch.setattr("app.routers.contacts.enqueue_contact_email", boom)
    with caplog.at_level(logging.ERROR):
        response = client.post("/api/send_contacts/", data=VALID)

    assert response.status_code == 200
    assert response.json() == {"success": True}
    leads = _contacts(session_factory)
    assert len(leads) == 1
    assert leads[0].status == ContactRequest.STATUS_PENDING
    assert leads[0].error_message == ""
    assert "Could not enqueue email task" in caplog.text


def test_contact_rate_limit_is_five_per_hour(client, session_factory, enqueue_calls) -> None:
    for index in range(5):
        response = client.post("/api/send_contacts/", data={**VALID, "email": f"lead{index}@example.com"})
        assert response.status_code == 200, response.text

    blocked = client.post("/api/send_contacts/", data={**VALID, "email": "lead5@example.com"})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    assert blocked.json()["detail"] == "Слишком много заявок. Попробуйте позже."
    assert len(_contacts(session_factory)) == 5

def test_duplicate_within_window_returns_409_without_insert_or_enqueue(client, session_factory, enqueue_calls) -> None:
    first = client.post("/api/send_contacts/", data=VALID)
    assert first.status_code == 200
    assert first.json() == {"success": True}

    duplicate = client.post("/api/send_contacts/", data=VALID)
    assert duplicate.status_code == 409
    assert duplicate.json() == DUPLICATE_BODY

    leads = _contacts(session_factory)
    assert len(leads) == 1
    assert leads[0].status == ContactRequest.STATUS_PENDING
    assert len(enqueue_calls) == 1


def test_duplicate_ignores_page_title_ip_and_user_agent(client, session_factory, enqueue_calls) -> None:
    assert client.post("/api/send_contacts/", data=VALID).status_code == 200

    duplicate = client.post(
        "/api/send_contacts/",
        data={**VALID, "page_title": "Совсем другая страница"},
        headers={"User-Agent": "another-agent/1.0", "X-Forwarded-For": "198.51.100.23"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json() == DUPLICATE_BODY
    assert len(_contacts(session_factory)) == 1
    assert len(enqueue_calls) == 1


def test_duplicate_normalizes_whitespace_case_and_phone_formatting(client, session_factory, enqueue_calls) -> None:
    first = client.post(
        "/api/send_contacts/",
        data={
            "name": "  Иван   Петров ",
            "phone": "+7 (900) 000-00-00",
            "email": "Ivan@Example.COM",
            "comment": "  Хочу   КП\nсрочно ",
            "page_title": "Каталог",
        },
    )
    assert first.status_code == 200, first.text

    duplicate = client.post(
        "/api/send_contacts/",
        data={
            "name": "иван петров",
            "phone": "79000000000",
            "email": "ivan@example.com",
            "comment": "хочу кп срочно",
            "page_title": "Другая страница",
        },
    )
    assert duplicate.status_code == 409
    assert duplicate.json() == DUPLICATE_BODY

    leads = _contacts(session_factory)
    assert len(leads) == 1
    assert leads[0].fingerprint == compute_lead_fingerprint(
        "  Иван   Петров ",
        "+7 (900) 000-00-00",
        "Ivan@Example.COM",
        "  Хочу   КП\nсрочно ",
    )
    assert len(enqueue_calls) == 1


def test_different_lead_data_is_accepted(client, session_factory, enqueue_calls) -> None:
    assert client.post("/api/send_contacts/", data=VALID).status_code == 200
    assert client.post("/api/send_contacts/", data={**VALID, "comment": "Другой комментарий"}).status_code == 200
    assert client.post("/api/send_contacts/", data={**VALID, "phone": "+7 900 000-00-01"}).status_code == 200

    leads = _contacts(session_factory)
    assert len(leads) == 3
    assert len({lead.fingerprint for lead in leads}) == 3
    assert len(enqueue_calls) == 3


def test_duplicate_window_expires_using_injected_clock(app_factory, enqueue_calls) -> None:
    application = app_factory(duplicate_window_hours=2)
    base = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    application.state.clock = lambda: base

    with TestClient(application) as client:
        assert client.post("/api/send_contacts/", data=VALID).status_code == 200

        application.state.clock = lambda: base + timedelta(hours=1)
        within_window = client.post("/form/", data=VALID)
        assert within_window.status_code == 409
        assert within_window.json() == DUPLICATE_BODY

        application.state.clock = lambda: base + timedelta(hours=3)
        after_window = client.post("/api/send_contacts/", data=VALID)
        assert after_window.status_code == 200

        with application.state.session_factory() as session:
            leads = list(session.scalars(select(ContactRequest).order_by(ContactRequest.id)))

    assert len(leads) == 2
    assert [lead.created_at for lead in leads] == [base, base + timedelta(hours=3)]
    assert leads[0].fingerprint == leads[1].fingerprint
    assert len(enqueue_calls) == 2


def test_form_alias_duplicate_returns_409(client, session_factory, enqueue_calls) -> None:
    assert client.post("/form/", data=VALID).status_code == 200

    via_api = client.post("/api/send_contacts/", data=VALID)
    assert via_api.status_code == 409
    assert via_api.json() == DUPLICATE_BODY

    via_alias = client.post("/form/", data=VALID)
    assert via_alias.status_code == 409
    assert via_alias.json() == DUPLICATE_BODY

    assert len(_contacts(session_factory)) == 1
    assert len(enqueue_calls) == 1


def test_contact_rate_limit_is_shared_across_endpoints_and_counts_duplicates(client, session_factory, enqueue_calls) -> None:
    assert client.post("/api/send_contacts/", data=VALID).status_code == 200

    for path in ("/form/", "/api/send_contacts/", "/form/", "/api/send_contacts/"):
        response = client.post(path, data=VALID)
        assert response.status_code == 409, response.text

    blocked = client.post("/form/", data=VALID)
    assert blocked.status_code == 429
    assert blocked.json() == {"detail": "Слишком много заявок. Попробуйте позже."}
    assert int(blocked.headers["Retry-After"]) > 0

    also_blocked = client.post("/api/send_contacts/", data=VALID)
    assert also_blocked.status_code == 429

    assert len(_contacts(session_factory)) == 1
    assert len(enqueue_calls) == 1


def test_contact_rate_limit_uses_forwarded_ip_when_trust_proxy_enabled(app_factory, enqueue_calls) -> None:
    application = app_factory(trust_proxy=True)
    headers = {"X-Forwarded-For": "203.0.113.10, 10.0.0.1"}
    with TestClient(application) as client:
        for index in range(5):
            path = "/api/send_contacts/" if index % 2 == 0 else "/form/"
            response = client.post(
                path,
                data={**VALID, "email": f"xff-a-{index}@example.com"},
                headers=headers,
            )
            assert response.status_code == 200, response.text

        blocked = client.post("/form/", data=VALID, headers=headers)
        assert blocked.status_code == 429
        assert blocked.json() == {"detail": "Слишком много заявок. Попробуйте позже."}
        assert int(blocked.headers["Retry-After"]) > 0

        other_ip = client.post(
            "/api/send_contacts/",
            data=VALID,
            headers={"X-Forwarded-For": "203.0.113.11"},
        )
        assert other_ip.status_code == 200

    assert len(enqueue_calls) == 6


def test_contact_rate_limit_ignores_forwarded_ip_without_trust_proxy(app_factory, enqueue_calls) -> None:
    application = app_factory(trust_proxy=False)
    with TestClient(application) as client:
        for index in range(5):
            path = "/api/send_contacts/" if index % 2 == 0 else "/form/"
            response = client.post(
                path,
                data={**VALID, "email": f"xff-off-{index}@example.com"},
                headers={"X-Forwarded-For": f"198.51.100.{index + 1}"},
            )
            assert response.status_code == 200, response.text

        blocked = client.post(
            "/api/send_contacts/",
            data=VALID,
            headers={"X-Forwarded-For": "198.51.100.99"},
        )
        assert blocked.status_code == 429
        assert blocked.json() == {"detail": "Слишком много заявок. Попробуйте позже."}

    assert len(enqueue_calls) == 5
