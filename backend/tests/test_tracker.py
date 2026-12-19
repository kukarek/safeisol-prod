from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import TRACKER_EVENT_TYPE_VALUES, TrackerEvent

EVENT = {
    "event_type": "product_view",
    "url": "/product/test-apparat/",
    "product": "test-apparat",
    "category": "apparaty",
    "metadata": {"tab": "description", "nested": {"a": 1}},
}


def _events(session_factory) -> list[TrackerEvent]:
    with session_factory() as session:
        return list(session.scalars(select(TrackerEvent).order_by(TrackerEvent.id)))


def test_event_type_list_matches_legacy() -> None:
    assert TRACKER_EVENT_TYPE_VALUES == (
        "lead_submit",
        "phone_click",
        "doc_download",
        "product_view",
        "product_tab",
        "product_image_view",
        "catalog_view",
        "category_view",
        "breadcrumb_click",
        "search_query",
        "search_click",
        "page_view",
        "scroll_depth",
        "time_on_page",
    )


def test_valid_event_persists_cookies_ip_user_agent_and_metadata(client, session_factory) -> None:
    response = client.post(
        "/api/track/",
        json=EVENT,
        headers={
            "User-Agent": "pytest-agent/1.0",
            "X-Forwarded-For": "203.0.113.9",
            "Cookie": "visitor_id=visitor-123; session_id=session-456",
        },
    )
    assert response.status_code == 200
    assert response.json() == {"success": True}

    events = _events(session_factory)
    assert len(events) == 1
    event = events[0]
    assert event.event_type == EVENT["event_type"]
    assert event.url == EVENT["url"]
    assert event.product == EVENT["product"]
    assert event.category == EVENT["category"]
    assert event.metadata_ == EVENT["metadata"]
    # No geo data is added in the request path.
    assert "geo" not in event.metadata_
    assert event.visitor_id == "visitor-123"
    assert event.session_id == "session-456"
    assert event.user_agent == "pytest-agent/1.0"
    # TRUST_PROXY defaults to false, so the header is ignored and the peer IP is stored.
    assert event.ip_address == "testclient"
    assert event.created_at.tzinfo is not None
    assert event.created_at.utcoffset() == timedelta(0)


def test_forwarded_for_is_used_only_with_trust_proxy(app_factory) -> None:
    application = app_factory(trust_proxy=True)
    with TestClient(application) as client:
        response = client.post(
            "/api/track/",
            json=EVENT,
            headers={"X-Forwarded-For": "203.0.113.9, 10.0.0.1"},
        )
        assert response.status_code == 200
        with application.state.session_factory() as session:
            event = session.scalars(select(TrackerEvent)).one()
    assert event.ip_address == "203.0.113.9"


def test_optional_fields_default_to_empty(client, session_factory) -> None:
    response = client.post("/api/track/", json={"event_type": "page_view", "url": "/about/"})
    assert response.status_code == 200
    event = _events(session_factory)[0]
    assert event.event_type == "page_view"
    assert event.product == ""
    assert event.category == ""
    assert event.metadata_ == {}
    assert event.visitor_id == ""
    assert event.session_id == ""


@pytest.mark.parametrize(
    "payload",
    [
        {"url": "/product/x/"},
        {"event_type": "page_view"},
        {"event_type": "", "url": "/"},
        {"event_type": "page_view", "url": "   "},
        {"event_type": "page_view", "url": None},
        {"event_type": "page_view", "url": 123},
    ],
)
def test_missing_event_type_or_url(client, session_factory, payload) -> None:
    response = client.post("/api/track/", json=payload)
    assert response.status_code == 400
    assert response.json() == {"success": False, "message": "event_type и url обязательны"}
    assert _events(session_factory) == []


@pytest.mark.parametrize("event_type", ["unknown_event", "PAGE_VIEW", 123])
def test_unknown_event_type(client, session_factory, event_type) -> None:
    response = client.post("/api/track/", json={"event_type": event_type, "url": "/"})
    assert response.status_code == 400
    assert response.json() == {"success": False, "message": f"Неизвестный event_type: {event_type}"}
    assert _events(session_factory) == []


def test_non_object_json_returns_400(client, session_factory) -> None:
    response = client.post("/api/track/", json=["not", "an", "object"])
    assert response.status_code == 400
    assert response.json()["success"] is False
    assert _events(session_factory) == []


def test_overlong_fields_return_400(client, session_factory) -> None:
    too_long_url = client.post("/api/track/", json={"event_type": "page_view", "url": "/" + "a" * 1024})
    assert too_long_url.status_code == 400
    assert too_long_url.json()["success"] is False

    too_long_product = client.post(
        "/api/track/",
        json={"event_type": "product_view", "url": "/p/", "product": "p" * 256},
    )
    assert too_long_product.status_code == 400
    assert _events(session_factory) == []


def test_long_cookie_ids_are_truncated_to_column_length(client, session_factory) -> None:
    response = client.post(
        "/api/track/",
        json={"event_type": "page_view", "url": "/"},
        headers={"Cookie": "visitor_id=" + "v" * 100 + "; session_id=" + "s" * 100},
    )
    assert response.status_code == 200
    event = _events(session_factory)[0]
    assert event.visitor_id == "v" * 64
    assert event.session_id == "s" * 64


def test_tracker_rate_limit_is_120_per_minute(client, session_factory) -> None:
    payload = {"event_type": "page_view", "url": "/"}
    for _ in range(120):
        response = client.post("/api/track/", json=payload)
        assert response.status_code == 200, response.text

    blocked = client.post("/api/track/", json=payload)
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    assert blocked.json()["detail"] == "Слишком много событий. Попробуйте позже."
    assert len(_events(session_factory)) == 120
