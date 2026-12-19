from __future__ import annotations


def test_admin_is_not_part_of_the_api(client) -> None:
    assert client.get("/admin/").status_code == 404
    assert client.get("/admin").status_code == 404


def test_openapi_docs_stay_at_fastapi_defaults(client) -> None:
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert sorted(paths) == [
        "/api/products/",
        "/api/send_contacts/",
        "/api/track/",
        "/form/",
        "/healthz",
    ]
    assert not any("admin" in path for path in paths)


def test_no_cors_wildcard_headers_are_sent(client) -> None:
    response = client.get("/api/products/", headers={"Origin": "https://example.com"})
    assert response.status_code == 200
    assert "access-control-allow-origin" not in {key.lower() for key in response.headers}
