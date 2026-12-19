"""Read-only product catalog loaded from content/products.json.

The file is owned by content-curator and is read on every request (no cache, so
a rebuild of the static frontend and the API always see the same catalog). The
endpoint never invents records: a missing or malformed file is a 503.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class ContentUnavailableError(RuntimeError):
    """The product content file is missing, unreadable or malformed."""


def _require_text(item: dict[str, Any], key: str, index: int) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ContentUnavailableError(f"товар #{index + 1}: поле {key} должно быть непустой строкой.")
    return value


def load_products(path: Path) -> list[dict[str, Any]]:
    """Read products.json and map it to the legacy ProductSerializer shape."""
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise ContentUnavailableError("файл content/products.json не найден.") from exc
    except OSError as exc:
        raise ContentUnavailableError(
            f"файл content/products.json не удалось прочитать ({exc.__class__.__name__})."
        ) from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ContentUnavailableError(
            f"файл content/products.json содержит некорректный JSON (строка {exc.lineno}, столбец {exc.colno})."
        ) from exc

    if not isinstance(data, list):
        raise ContentUnavailableError("файл content/products.json должен содержать JSON-массив товаров.")

    products: list[dict[str, Any]] = []
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise ContentUnavailableError(f"товар #{index + 1}: ожидается JSON-объект.")

        product_id = item.get("id")
        if isinstance(product_id, bool) or not isinstance(product_id, int):
            raise ContentUnavailableError(f"товар #{index + 1}: поле id должно быть целым числом.")

        title = _require_text(item, "title", index)
        slug = _require_text(item, "slug", index)

        content = item.get("content")
        if not isinstance(content, dict):
            raise ContentUnavailableError(f"товар #{index + 1}: поле content должно быть JSON-объектом.")

        category = item.get("category")
        if isinstance(category, bool) or (category is not None and not isinstance(category, (int, str))):
            raise ContentUnavailableError(f"товар #{index + 1}: поле category должно быть числом, строкой или null.")

        keywords = item.get("keywords")
        if keywords is not None and not isinstance(keywords, str):
            raise ContentUnavailableError(f"товар #{index + 1}: поле keywords должно быть строкой или null.")

        description = item.get("description")
        if description is not None and not isinstance(description, str):
            raise ContentUnavailableError(f"товар #{index + 1}: поле description должно быть строкой или null.")

        # Field order matches the legacy ProductSerializer exactly. Extra keys in
        # content/products.json are deliberately dropped.
        products.append(
            {
                "id": product_id,
                "title": title,
                "url": f"/product/{slug}/",
                "slug": slug,
                "content": content,
                "category": category,
                "keywords": keywords,
                "description": description,
            }
        )

    return products
