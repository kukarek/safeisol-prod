from __future__ import annotations


def test_health_ok(client) -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_reports_database_failure(app, client, monkeypatch) -> None:
    class BrokenSessionFactory:
        def __call__(self):
            raise RuntimeError("database down")

    monkeypatch.setattr(app.state, "session_factory", BrokenSessionFactory())
    response = client.get("/healthz")
    assert response.status_code == 503
    assert response.json() == {"status": "error"}
