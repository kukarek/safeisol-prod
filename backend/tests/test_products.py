from __future__ import annotations

import json

import pytest

from app.config import BACKEND_DIR, Settings


def test_default_content_path_points_to_repo_content(monkeypatch) -> None:
    monkeypatch.delenv("CONTENT_PRODUCTS_PATH", raising=False)
    settings = Settings(_env_file=None)
    assert settings.content_products_path == (BACKEND_DIR.parent / "content" / "products.json").resolve()


def test_relative_content_path_resolves_against_backend_dir() -> None:
    settings = Settings(_env_file=None, content_products_path="content/products.json")
    assert settings.content_products_path == (BACKEND_DIR / "content" / "products.json").resolve()


def test_products_endpoint_returns_legacy_fields(client) -> None:
    response = client.get("/api/products/")
    assert response.status_code == 200
    products = response.json()
    assert [product["id"] for product in products] == [1, 2]

    first = products[0]
    assert list(first) == ["id", "title", "url", "slug", "content", "category", "keywords", "description"]
    assert first == {
        "id": 1,
        "title": "Аппарат тестовый",
        "url": "/product/test-apparat/",
        "slug": "test-apparat",
        "content": {"brief_desc": "Кратко", "images": ["a.jpg"], "tables": [], "documents": []},
        "category": 10,
        "keywords": "тест, аппарат",
        "description": "Описание для теста",
    }
    # Extra keys in products.json are not exposed by the legacy API.
    assert "unexpected_extra_key" not in first

    second = products[1]
    assert second["url"] == "/product/second-product/"
    assert second["keywords"] is None
    assert second["description"] is None
    assert second["content"] == {}


def test_products_missing_file_returns_503(client, settings) -> None:
    settings.content_products_path.unlink()
    response = client.get("/api/products/")
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert "Каталог товаров временно недоступен" in detail
    assert "content/products.json" in detail
    assert "не найден" in detail


def test_products_invalid_json_returns_503(client, settings) -> None:
    settings.content_products_path.write_text("{not valid json", encoding="utf-8")
    response = client.get("/api/products/")
    assert response.status_code == 503
    assert "некорректный JSON" in response.json()["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {"not": "a list"},
        ["not-an-object"],
        [{"id": "one", "title": "T", "slug": "s", "content": {}}],
        [{"id": 1, "title": "T", "slug": "s", "content": ["not", "an", "object"]}],
        [{"id": 1, "title": "", "slug": "s", "content": {}}],
        [{"id": 1, "title": "T", "slug": "s", "content": {}, "category": True}],
    ],
)
def test_products_invalid_structure_returns_503(client, settings, payload) -> None:
    settings.content_products_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    response = client.get("/api/products/")
    assert response.status_code == 503
    assert isinstance(response.json()["detail"], str)
    assert response.json()["detail"]
