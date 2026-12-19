"""GET /api/products/ - legacy read-only product API backed by content/products.json."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request, status

from app.schemas import ProductOut
from app.services.content import ContentUnavailableError, load_products

logger = logging.getLogger(__name__)
router = APIRouter(tags=["products"])


@router.get(
    "/api/products/",
    response_model=list[ProductOut],
    summary="List products from content/products.json (legacy ProductSerializer shape)",
)
def get_products(request: Request) -> list[dict]:
    settings = request.app.state.settings
    path = settings.content_products_path
    try:
        return load_products(path)
    except ContentUnavailableError as exc:
        # Log the configured path; do not leak filesystem paths to visitors.
        logger.error("Product catalog unavailable (%s): %s", path, exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Каталог товаров временно недоступен: {exc}",
        ) from exc
