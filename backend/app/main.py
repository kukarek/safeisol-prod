"""FastAPI application factory.

Routers: /healthz, /api/products/, /api/send_contacts/ (+ /form/), /api/track/.
There is no admin, auth, session handling or Django code. OpenAPI docs stay at
the FastAPI defaults (/docs, /redoc, /openapi.json). No CORS middleware is
installed; the browser talks to the same origin through the Nuxt/Nginx proxy.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.config import Settings, get_settings
from app.database import make_engine, make_session_factory, utcnow
from app.rate_limit import RateLimiter
from app.routers import contacts, health, products, tracker

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build an isolated application (engine, session factory, limiters)."""
    settings = settings or get_settings()
    engine = make_engine(settings)
    session_factory = make_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        logger.info("Safeisol API starting (environment=%s)", settings.environment)
        try:
            yield
        finally:
            engine.dispose()

    application = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Safeisol public API. No admin, auth or sessions.",
        lifespan=lifespan,
    )
    application.state.settings = settings
    application.state.engine = engine
    application.state.session_factory = session_factory
    # Injectable UTC clock used for the duplicate window (and created_at). Tests
    # replace it with a controlled callable; production uses the real clock.
    application.state.clock = utcnow
    application.state.contact_limiter = RateLimiter(
        settings.contact_rate_limit, settings.contact_rate_window_seconds
    )
    application.state.tracker_limiter = RateLimiter(
        settings.tracker_rate_limit, settings.tracker_rate_window_seconds
    )

    application.include_router(health.router)
    application.include_router(products.router)
    application.include_router(contacts.router)
    application.include_router(tracker.router)
    return application


# Uvicorn target: `uvicorn app.main:app` (run from backend/).
app = create_app()
