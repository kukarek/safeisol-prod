"""Pydantic response models (OpenAPI documentation and response validation)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ProductOut(BaseModel):
    """Legacy GET /api/products/ item: id,title,url,slug,content,category,keywords,description."""

    id: int
    title: str
    url: str
    slug: str
    content: dict[str, Any]
    category: int | str | None = None
    keywords: str | None = None
    description: str | None = None
