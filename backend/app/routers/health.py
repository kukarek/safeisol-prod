"""GET /healthz: liveness plus a cheap database round-trip."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/healthz", summary="Health check (SELECT 1 against the database)")
def healthz(request: Request) -> JSONResponse:
    session_factory = request.app.state.session_factory
    try:
        with session_factory() as session:
            session.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Health check failed: database is unavailable")
        return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"status": "error"})
    return JSONResponse(status_code=status.HTTP_200_OK, content={"status": "ok"})
