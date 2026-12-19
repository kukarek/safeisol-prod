"""FastAPI dependencies: database session, client IP, rate limiting."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session


def get_db(request: Request) -> Iterator[Session]:
    """One session per request, always closed. Handlers commit explicitly."""
    session_factory = request.app.state.session_factory
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def get_client_ip(request: Request) -> str:
    """First X-Forwarded-For address only when TRUST_PROXY=true, else the peer IP."""
    settings = request.app.state.settings
    if settings.trust_proxy:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            first = forwarded_for.split(",", 1)[0].strip()
            if first:
                return first
    if request.client is not None and request.client.host:
        return request.client.host
    return "unknown"


def _enforce(request: Request, limiter_name: str, message: str) -> None:
    limiter = getattr(request.app.state, limiter_name)
    decision = limiter.check(get_client_ip(request))
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=message,
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )


def enforce_contact_rate_limit(request: Request) -> None:
    """POST /api/send_contacts/ and POST /form/: 5 requests per hour per IP."""
    _enforce(request, "contact_limiter", "Слишком много заявок. Попробуйте позже.")


def enforce_tracker_rate_limit(request: Request) -> None:
    """POST /api/track/: 120 requests per minute per IP."""
    _enforce(request, "tracker_limiter", "Слишком много событий. Попробуйте позже.")
