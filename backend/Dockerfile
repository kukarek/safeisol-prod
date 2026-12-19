# syntax=docker/dockerfile:1
# Safeisol FastAPI backend image.
#
# Build from the REPOSITORY ROOT (the build context must contain backend/ and content/):
#   docker build -f backend/Dockerfile -t safeisol-backend .
#
# Run migrations explicitly before starting a production-like API:
#   docker run --rm --env-file backend/.env safeisol-backend python -m alembic upgrade head
#
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv/backend

# Install runtime dependencies first for better layer caching.
COPY backend/requirements.txt ./requirements.txt
RUN python -m pip install --no-cache-dir -r requirements.txt

# Application code, migrations and Alembic config (backend/.env is never copied).
COPY backend/app ./app
COPY backend/alembic ./alembic
COPY backend/alembic.ini ./alembic.ini

# Read-only catalog input owned by content-curator. The default content path in
# the image is /srv/backend/../content/products.json == /srv/content/products.json.
COPY content /srv/content

# Unprivileged runtime user.
RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /srv
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3)"

# TRUST_PROXY (app-level) is authoritative; --no-proxy-headers stops uvicorn from
# rewriting request.client from X-Forwarded-For on its own.
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]
