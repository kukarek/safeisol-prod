# Safeisol backend (FastAPI)

Stage: `parallel-1` deliverable for the Nuxt 3 + FastAPI migration. **Local review only; nothing is deployed.** The legacy Django app stays untouched and is not imported, required at runtime, or read for configuration.

## What this service provides

- `GET /api/products/` — legacy read-only product API served from `content/products.json`.
- `POST /api/send_contacts/` and alias `POST /form/` — lead form; rejects an identical recent lead with HTTP 409, otherwise saves the lead first and then enqueues the Celery email task.
- `POST /api/track/` — tracker event ingest.
- `GET /healthz` — liveness plus a cheap DB check.
- No Django/DRF, no admin, no auth, no sessions, no Django signals, no CORS wildcard. OpenAPI docs remain at the default FastAPI paths (`/docs`, `/redoc`, `/openapi.json`).

## Layout

```
backend/
  app/                 FastAPI app, models, services, Celery worker, CLI
  alembic/             Alembic environment + migrations (0001_initial, 0002_contact_fingerprint)
  tests/               pytest suite (temp SQLite; no Postgres/Redis/SMTP/network)
  requirements.txt     pinned runtime dependencies
  requirements-dev.txt runtime + pytest/httpx
  .env.example         all supported environment variables (copy to backend/.env)
  Dockerfile           image; build with repository-root context (see Docker)
  alembic.ini          Alembic config; DATABASE_URL comes from app settings
  pytest.ini           pytest config (pythonpath = .)
  README.md
```

## Requirements

- Python 3.13 (tested on 3.13.3) and pip.
- PostgreSQL only for production-like runs; the default is SQLite with the psycopg3 driver installed for production.
- Redis only when a real Celery worker/broker is used. Tests need neither Redis nor PostgreSQL.
- Docker only if you want to build the image locally.

## Install, migrate, test (exact commands)

Windows PowerShell (from the repository root):

```powershell
cd C:\Users\mik16\Documents\Projects\safeisol\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -m alembic upgrade head
python -m pytest -q
```

If PowerShell blocks `Activate.ps1`, skip activation and call `.\.venv\Scripts\python.exe` instead of `python` in the commands below.

Linux/macOS:

```bash
cd backend
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
python -m alembic upgrade head
python -m pytest -q
```

The suite uses a fresh temp SQLite database and a fresh FastAPI app per test; it never touches PostgreSQL, Redis, SMTP, the network, or the real `content/products.json`. Enqueue and SMTP are monkeypatched. Expected result of the last run (Python 3.13.3, clean venv from `requirements-dev.txt`):

```text
88 passed, 1 warning in 9.04s
```

The single warning is Starlette's TestClient deprecation warning about an `anyio` alias (third-party, not this code).

`backend/.env` is optional for the safe local defaults; copying `.env.example` makes them explicit. The backend never reads the legacy repository-root `.env`.

## Run the API locally

From `backend/` (with the venv activated):

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8100 --no-proxy-headers
```

- API base: `http://127.0.0.1:8100`
- OpenAPI/Swagger: `http://127.0.0.1:8100/docs` (also `/redoc`, `/openapi.json`)
- Health: `http://127.0.0.1:8100/healthz` → `{"status":"ok"}`
- Default DB: SQLite file `backend/safeisol.local.db` (created by `alembic upgrade head`).
- `--no-proxy-headers` keeps uvicorn from rewriting `request.client` on its own; the app applies `TRUST_PROXY` itself.
- Nginx/Nuxt proxy `/api` and `/form` to this address (same origin, no CORS).
- Host port **8100** is used in this repository's local instructions because port 8000 is occupied by another service on the owner's machine. Inside Docker/Compose the API still listens on its normal container port **8000**; only the host mapping differs (`8100:8000`).

Smoke check (PowerShell):

```powershell
Invoke-RestMethod http://127.0.0.1:8100/api/products/ | Select-Object -First 1
```

## Database and migrations

Default when `DATABASE_URL` is unset: `sqlite:///<backend>/safeisol.local.db`. Production uses the psycopg3 URL from the environment:

```text
DATABASE_URL=postgresql+psycopg://safeisol:CHANGE_ME@postgres:5432/safeisol
```

Commands (from `backend/`):

```powershell
python -m alembic upgrade head       # apply 0001 + 0002 (0002 backfills existing leads)
python -m alembic check              # must print "No new upgrade operations detected."
python -m alembic downgrade base     # drops ONLY the two new tables (local/dev use)
```

Optional PostgreSQL offline schema preview (no DB connection; the emitted SQL includes a warning and **skips the fingerprint backfill**; SQLite batch mode cannot render 0002 offline):

```powershell
$env:DATABASE_URL = 'postgresql+psycopg://user:placeholder@localhost:5432/safeisol'
python -m alembic upgrade head --sql
```

Migration `0001_initial` creates the two tables; migration `0002_contact_fingerprint` adds `contact_requests.fingerprint`, backfills existing rows and adds its index. No legacy Django table is touched and no historical data is migrated:

- `contact_requests`: `id`, `name`(100), `phone`(50), `email`(254), `comment`(text), `page_title`(255), `fingerprint`(64, NOT NULL; added by 0002), `created_at`(timestamptz), `status`(10, default `pending`), `error_message`(text). Indexes: `(status, created_at)`, `(fingerprint, created_at)`.
- `tracker_events`: `id`, `event_type`(50), `url`(1024), `product`(255), `category`(255), `metadata` (JSONB on PostgreSQL / JSON on SQLite), `ip_address`(64, nullable), `user_agent`(text), `visitor_id`(64), `session_id`(64), `created_at`(timestamptz). Indexes: `(event_type, created_at)`, `(visitor_id, created_at)`, `(created_at)`.

`id` is BIGSERIAL/BIGINT on PostgreSQL and INTEGER PRIMARY KEY on SQLite. ORM timestamps are timezone-aware UTC (SQLite values are stored as UTC and re-tagged UTC on read). Legacy field semantics are preserved (e.g. optional `ip_address`, default `pending` status, JSON `metadata` column named `metadata` with ORM attribute `metadata_` because SQLAlchemy reserves `.metadata`).

Verified locally: online `alembic upgrade head` (fresh DB and with pre-existing rows), `alembic check` (no drift) and `alembic downgrade base` succeed against a temp SQLite file; `tests/test_migrations.py` runs 0001, inserts pre-existing rows, upgrades to head and verifies the backfilled SHA-256 fingerprints, NOT NULL and indexes. Offline PostgreSQL DDL still renders (`BIGSERIAL`, `TIMESTAMP WITH TIME ZONE`, `JSONB`, `CURRENT_TIMESTAMP`, tracker indexes and the fingerprint index). Migration 0002's backfill and NOT NULL change need online mode; `--sql` is a schema preview only (and SQLite offline batch mode cannot render 0002).

## Environment variables

All variables are optional for local defaults. Copy `.env.example` to `backend/.env` and edit; real environment variables override the file. The env file is anchored to `backend/.env` regardless of the current directory.

| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME` | `Safeisol API` | OpenAPI title. |
| `ENVIRONMENT` | `local` | Label only (startup log). |
| `DATABASE_URL` | `sqlite:///<backend>/safeisol.local.db` | SQLAlchemy URL; use `postgresql+psycopg://...` in production. |
| `CONTENT_PRODUCTS_PATH` | `<repo>/content/products.json` | Catalog for `/api/products/`. Relative values resolve against `backend/`. Docker default resolves to `/srv/content/products.json`. |
| `TRUST_PROXY` | `false` | When true, use the first `X-Forwarded-For` address for stored IP and rate-limit keys. Set true only behind Nginx. |
| `CONTACT_RATE_LIMIT` | `5` | Contact requests allowed per window per IP per process. |
| `CONTACT_RATE_WINDOW_SECONDS` | `3600` | Contact window. |
| `TRACKER_RATE_LIMIT` | `120` | Tracker events allowed per window per IP per process. |
| `TRACKER_RATE_WINDOW_SECONDS` | `60` | Tracker window. |
| `DUPLICATE_WINDOW_HOURS` | `24` | Duplicate-lead window in hours (must be > 0). An identical lead within it gets HTTP 409; see Duplicate-lead prevention. |
| `CELERY_BROKER_URL` | `memory://` | Real broker URL, e.g. `redis://redis:6379/0`; `memory://`/empty disables enqueue. |
| `CELERY_TASK_ALWAYS_EAGER` | `false` | Local debugging only; do not enable in production. |
| `SMTP_ENABLED` | `false` | Must be `true` (worker env) before any SMTP connection is attempted. |
| `SMTP_HOST` | `smtp.yandex.ru` | SMTP host. |
| `SMTP_PORT` | `587` | SMTP port. |
| `SMTP_USE_STARTTLS` | `true` | STARTTLS (required for the default 587 setup). |
| `SMTP_USERNAME` | empty | SMTP login; skipped when empty (e.g. MailHog). |
| `SMTP_PASSWORD` | empty | SMTP password. |
| `SMTP_FROM` | empty | From address; required when `SMTP_ENABLED=true`. |
| `LEAD_EMAIL_TO` | empty | Recipient(s) of "Новая заявка!"; one or more comma-separated addresses. Required when sending. |
| `SMTP_TIMEOUT_SECONDS` | `15` | SMTP socket timeout. |
| `EMAIL_RETRY_DELAY_SECONDS` | `60` | Celery retry countdown for transient SMTP failures. |

Legacy env names are not read by the backend. When wiring compose, translate: `EMAIL_HOST_USER` → `SMTP_USERNAME`, `EMAIL_HOST_PASSWORD` → `SMTP_PASSWORD`, `DEFAULT_FROM_EMAIL` → `SMTP_FROM`, `DEFAULT_FOR_EMAIL` → `LEAD_EMAIL_TO`; the legacy hard-coded `smtp.yandex.ru:587` is the default for `SMTP_HOST`/`SMTP_PORT`. `CELERY_BROKER_URL` keeps its name. The new backend additionally requires `SMTP_ENABLED=true` in the worker environment.

## API

| Method | Path | Auth | Notes |
|---|---|---|---|
| GET | `/api/products/` | none | JSON array; 503 when the content file is missing/invalid. |
| POST | `/api/send_contacts/` | none | Lead form; 5/hour/IP shared with `/form/`; form, multipart or JSON; HTTP 409 on a duplicate within `DUPLICATE_WINDOW_HOURS`. |
| POST | `/form/` | none | Alias of `/api/send_contacts/`, same handler and limiter. |
| POST | `/api/track/` | none | JSON tracker event; 120/min/IP. |
| GET | `/healthz` | none | `{"status":"ok"}` after `SELECT 1`; 503 `{"status":"error"}` if the DB check fails. |

No admin routes. No auth or sessions. No CORS middleware, so no wildcard `Access-Control-Allow-Origin` is emitted.

### GET /api/products/

Reads `CONTENT_PRODUCTS_PATH` (default `<repo>/content/products.json`) on every request; no cache and no database. Each item is mapped to the legacy `ProductSerializer` fields, in this order:

```json
{"id": 1, "title": "…", "url": "/product/<slug>/", "slug": "…", "content": {}, "category": 1, "keywords": "…", "description": "…"}
```

`url` is always `/product/<slug>/`; extra keys in the file are dropped. The endpoint never invents records: if the file is missing, unreadable, not a JSON array, or an item lacks a valid `id`/`title`/`slug`/`content`, the response is HTTP 503 with a clear `detail` (e.g. `Каталог товаров временно недоступен: файл content/products.json не найден.`). Filesystem paths are logged, not returned.

### POST /api/send_contacts/ and POST /form/

Accepted content types: `application/x-www-form-urlencoded`, `multipart/form-data`, `application/json` (no/unknown Content-Type falls back to a JSON object and then urlencoded parsing). Fields:

| Field | Rules |
|---|---|
| `name` | required, non-blank after trim, max 100 characters. |
| `phone` | required, non-blank after trim, max 50 characters. |
| `email` | required, non-blank, max 254, valid email (`email-validator`, no DNS check). |
| `comment` | optional, trimmed, no length limit (legacy `TextField`). |
| `page_title` | optional, trimmed, max 255 characters. |

Missing `name`/`phone`/`email` → `"Это поле обязательно."`; present but empty/whitespace → `"Это поле не может быть пустым."`; too long → `"Убедитесь, что в этом поле не больше N символов."`; bad email → `"Введите корректный адрес электронной почты."` (the Russian DRF messages used by the legacy serializer). Errors are per-field arrays in declared order:

```json
{"success": false, "errors": {"email": ["Введите корректный адрес электронной почты."]}}
```

Success (HTTP 200): `{"success": true}`. Invalid input: HTTP 400 with the shape above. Malformed bodies use the `__all__` key. Numeric JSON values are coerced to text like DRF `CharField`; booleans/containers are rejected.

Order of operations: shared contact rate limit → validate → acquire the dedup lock and check for a matching fingerprint within `DUPLICATE_WINDOW_HOURS` → on duplicate return HTTP 409 (no insert, no enqueue) → otherwise insert the `contact_requests` row with `status="pending"` and commit → explicitly enqueue the Celery task. If enqueuing fails (for example Redis is down), the error is logged and the request still returns `{"success": true}`; the committed lead stays `pending` and is never lost. Enqueue is attempted only when a real broker is configured (not `memory://`); see Email/Celery below.

Example:

```bash
curl -sS -X POST http://127.0.0.1:8100/api/send_contacts/ \
  --data-urlencode "name=Иван" \
  --data-urlencode "phone=+7 900 000-00-00" \
  --data-urlencode "email=ivan@example.com" \
  --data-urlencode "comment=Хочу КП" \
  --data-urlencode "page_title=Каталог"
# {"success":true}
```

#### Duplicate-lead prevention

- **Fingerprint fields:** `name`, `phone`, `email`, `comment`. `page_title` (metadata), IP and User-Agent are ignored.
- **Normalization:** name/email/comment are trimmed, internal whitespace collapsed and casefolded; phone keeps digits only (a leading `+` and separators are irrelevant; `+7...` and `8...` remain different country-code prefixes). The four normalized values are serialized as a JSON array and hashed with SHA-256 (lowercase hex, 64 characters). Source of truth: `app/services/deduplication.py`; migration 0002 carries an equivalent copy for the backfill.
- **Window:** a prior row with the same fingerprint created at or after `now - DUPLICATE_WINDOW_HOURS` (default **24**, env-configurable, must be > 0) blocks the submission. The boundary is inclusive; rows of any email status (`pending`, `sent`, `failed`) count. After the window the same lead is accepted again. The 24-hour default is the agreed policy; the env knob is the Lead/owner decision point.
- **Order with the rate limit:** the shared 5/hour per-IP contact limit (both `/api/send_contacts/` and `/form/`) runs before validation and duplicate checks, so duplicate (409) attempts still consume quota. Once the limit is exhausted the response is 429 (not 409).
- **Failed/pending email:** a saved lead still blocks an identical resubmission for the window even if its email failed or stayed pending; use the worker retries or `python -m app.cli resend-pending` to deliver it.
- **Race safety:** PostgreSQL serializes check+insert with a transaction-scoped `pg_advisory_xact_lock` derived from the fingerprint, so concurrent identical submissions across API workers cannot both insert; SQLite uses `BEGIN IMMEDIATE` and has the same effect (covered by a threaded test). A plain UNIQUE constraint cannot represent a sliding window. Remaining assumptions: only PostgreSQL/SQLite are supported for this path; direct SQL inserts (or a future database other than these two) bypass serialization. Production uses PostgreSQL.

Duplicate response (HTTP 409):

```json
{"success": false, "code": "duplicate", "message": "Заявка уже отправлена."}
```

No row is inserted, no task is enqueued and no email is sent; the first accepted submission's success path, statuses and email flow are unchanged.

### POST /api/track/

JSON body: `event_type` (required), `url` (required), optional `product`, `category`, `metadata` (any JSON, stored as-is; default `{}`). `visitor_id`/`session_id` come from cookies, `user_agent` from the `User-Agent` header, IP from the peer address (or the first `X-Forwarded-For` address only when `TRUST_PROXY=true`). No geo lookup is performed and no `geo` key is added.

Accepted `event_type` values (exact legacy `TrackerEvent.EVENT_TYPES` values): `lead_submit`, `phone_click`, `doc_download`, `product_view`, `product_tab`, `product_image_view`, `catalog_view`, `category_view`, `breadcrumb_click`, `search_query`, `search_click`, `page_view`, `scroll_depth`, `time_on_page`.

- Missing/blank `event_type` or `url` → HTTP 400 `{"success": false, "message": "event_type и url обязательны"}`.
- Unknown type → HTTP 400 `{"success": false, "message": "Неизвестный event_type: <value>"}`.
- Success → HTTP 200 `{"success": true}`.
- Over-long `url` (>1024), `product`/`category` (>255) → HTTP 400 with a clear `message` (legacy would fail at the DB layer).
- `visitor_id`/`session_id` cookies and the stored IP are truncated to their column lengths (64) so a long cookie cannot break tracking; `metadata` is preserved. `user_agent` is stored in full.

Example:

```bash
curl -sS -X POST http://127.0.0.1:8100/api/track/ \
  -H "Content-Type: application/json" \
  -d '{"event_type":"page_view","url":"/about/","metadata":{"source":"menu"}}'
# {"success":true}
```

### GET /healthz

`{"status": "ok"}` (HTTP 200) when `SELECT 1` succeeds; `{"status": "error"}` (HTTP 503) when the database is unavailable. It verifies connectivity, not migration state.

## Email, Celery and resending leads

Defaults are safe for local work:

- `CELERY_BROKER_URL=memory://` → the API does not enqueue tasks (an in-process memory queue cannot be consumed by a separate worker process). The lead is still saved as `pending` and the form returns success. No Redis is needed.
- `SMTP_ENABLED=false` → no SMTP connection is attempted. If a worker/task is invoked anyway, the row is marked `failed` with a clear configuration error and the task does not retry configuration errors.

With a real broker and mail settings (local compose or production):

```text
CELERY_BROKER_URL=redis://redis:6379/0
SMTP_ENABLED=true
SMTP_HOST=smtp.yandex.ru
SMTP_PORT=587
SMTP_USE_STARTTLS=true
SMTP_USERNAME=...
SMTP_PASSWORD=...
SMTP_FROM=...
LEAD_EMAIL_TO=...
```

Start a worker from `backend/` with the same environment as the API:

```powershell
python -m celery -A app.worker worker --loglevel=INFO
```

`celery -A app.worker worker --loglevel=INFO` works too. Celery finds the instance exported as `app` in `app/worker.py`. The local compose stack (owned by the Lead) is expected to run this worker; it is not configured by this directory.

The task `app.worker.send_notification_email` builds the legacy email and updates the lead:

- Subject: `Новая заявка!`; From: `SMTP_FROM`; To: `LEAD_EMAIL_TO`.
- Body (identical layout to the legacy `NotifyManager`): `Имя: …`, `Телефон: …`, `Email: …`, `Страница: <page_title>` (or `Страница: не определена`), blank line, comment.
- Success → `status="sent"`, `error_message=""`.
- SMTP/transient failure → `status="failed"`, `error_message=<error>`; the Celery task retries up to 3 times (4 attempts total), default 60 s apart (`EMAIL_RETRY_DELAY_SECONDS`). A later successful retry sets `sent`.
- A lead that no longer exists is logged and ignored.

Local compose should run the backend image for both the API and a worker process, with Redis. The worker needs `DATABASE_URL`, `CELERY_BROKER_URL`, and the `SMTP_*`/`LEAD_EMAIL_TO` values above; the API needs `DATABASE_URL`, `CONTENT_PRODUCTS_PATH`, and `CELERY_BROKER_URL` so it can enqueue. The API process does not need SMTP credentials, but it must have a real broker configured or it will not enqueue.

### Resend CLI (no admin)

```powershell
# Send pending leads immediately in this process over configured SMTP (no broker needed):
python -m app.cli resend-pending --sync

# Include leads whose previous attempt failed, at most 50:
python -m app.cli resend-pending --sync --include-failed --limit 50

# Enqueue through the real broker for the running worker (requires CELERY_BROKER_URL):
python -m app.cli resend-pending --include-failed
```

Without `--sync`, the CLI enqueues pending (and, with `--include-failed`, failed) leads; if the broker is `memory://` it explains this and exits 1 without changing rows. `--sync` sends directly over SMTP and updates `sent`/`failed` per lead. Exit code is 0 only if every selected lead was processed successfully.

## Rate limiting

Both limits use an in-memory sliding-window limiter keyed by the client IP (peer address, or the first `X-Forwarded-For` address only with `TRUST_PROXY=true`):

- `POST /api/send_contacts/` and `POST /form/`: one shared bucket, **5 requests per 3600 s** across both paths. Duplicate attempts that return 409 count too.
- `POST /api/track/`: 120 requests per 60 s.

The limit is checked before body validation/duplicate handling and applies per route group. A blocked request gets HTTP 429, a `Retry-After` header (seconds) and `{"detail": "Слишком много заявок. Попробуйте позже."}` for contacts (tracker uses its own message). Limits are configurable via env (see the table above). Tests cover both `TRUST_PROXY` states: with it off, differing `X-Forwarded-For` values share the peer bucket; with it on, distinct forwarded IPs get distinct buckets.

**Multi-worker note:** state is local to one Python process (the legacy Django throttle used LocMemCache, which was also per process). With N uvicorn/gunicorn workers, the effective limit is N × the configured value and is not shared; restarting the process resets counters. For a strict global limit run a single API worker, use sticky routing, or add an external limiter/CDN rate limit. Redis is not required for these limits and tests do not need it.

## Proxy and CORS

- Local: `TRUST_PROXY=false`; the direct peer IP is used even if an `X-Forwarded-For` header is present.
- Behind Nginx/Nuxt proxy: set `TRUST_PROXY=true` and run uvicorn with `--no-proxy-headers`. Only the first `X-Forwarded-For` entry is used for the stored IP and rate-limit keys. Never expose the API directly to the public internet with `TRUST_PROXY=true`.
- The site Nginx in `deploy/nginx/default.conf` overwrites client-supplied `X-Forwarded-For` with `$remote_addr`, so the backend only sees the edge-observed address. If the frontend container is placed behind another trusted L7 proxy, configure `ngx_http_realip_module` on trusted peers and do not pass arbitrary client XFF through as the first entry.
- No CORS headers are emitted and no wildcard is configured; browser calls go to the same origin via the Nuxt dev proxy / production Nginx, which must forward `/api/` and `/form/` to this backend. The optional env-gated CORS hook mentioned in the architecture was not added.

## Docker

The Dockerfile copies `backend/` code and `content/` into the image, so **the build context must be the repository root**:

```bash
# from the repository root
docker build -f backend/Dockerfile -t safeisol-backend .
```

The image layout makes the default `CONTENT_PRODUCTS_PATH` resolve to `/srv/content/products.json`. Add `backend/.venv`, `backend/.env`, `frontend` and test artifacts to the repository-root `.dockerignore` (Lead's file) to keep the build context small. `backend/.env` is never copied by the Dockerfile (only selected paths are copied), but excluding it from the context is still recommended.

```bash
# API (production-like: set DATABASE_URL; SQLite inside the container is ephemeral)
docker run --rm -p 8100:8000 --env-file backend/.env safeisol-backend

# Migrations in the image
docker run --rm --env-file backend/.env safeisol-backend python -m alembic upgrade head

# Worker (needs Redis/DB reachable from the container). The image HEALTHCHECK
# probes the API port, so disable it for the worker container.
docker run --rm --no-healthcheck --env-file backend/.env safeisol-backend python -m celery -A app.worker worker --loglevel=INFO
```

The repository's actual local stack is wired in the root `docker-compose.local.yml`; this smaller compose example is kept as a reference for the backend services and env translation:

```yaml
backend:
  build:
    context: .
    dockerfile: backend/Dockerfile
  command: python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers
  env_file: backend/.env
  environment:
    DATABASE_URL: postgresql+psycopg://safeisol:CHANGE_ME@postgres:5432/safeisol
    CELERY_BROKER_URL: redis://redis:6379/0
    TRUST_PROXY: "true"
  depends_on: [postgres, redis]

worker:
  build:
    context: .
    dockerfile: backend/Dockerfile
  command: python -m celery -A app.worker worker --loglevel=INFO
  env_file: backend/.env
  environment:
    DATABASE_URL: postgresql+psycopg://safeisol:CHANGE_ME@postgres:5432/safeisol
    CELERY_BROKER_URL: redis://redis:6379/0
    SMTP_ENABLED: "true"
  depends_on: [postgres, redis]
```

The image's healthcheck calls `/healthz`. The backend Dockerfile does not create a Postgres service or run migrations on startup; run `python -m alembic upgrade head` explicitly before starting the API.

## Tests

```powershell
cd backend
python -m pytest -q
```

Covered by the suite (88 tests): product endpoint (valid, missing, invalid JSON/structure), contact validation (required, blank, invalid email, field lengths, boundary values), contact success for form/multipart/JSON + row persisted + enqueue called with the lead id, enqueue-failure still returns success with a pending lead, contact 5/hour rate limit, duplicate-lead protection (409 body, no new row/enqueue, ignored page_title/IP/User-Agent, whitespace/case/phone normalization, different data accepted, window expiry via injected clock, `/form/` alias, fingerprint unit tests, threaded SQLite race test, migration 0002 backfill/NOT NULL/index), shared 5/hour limit across `/api/send_contacts/` and `/form/` including duplicate attempts, `TRUST_PROXY`/`X-Forwarded-For` behavior for the contact limit, tracker valid event incl. cookies/IP/UA/metadata, missing/unknown event types, TRUST_PROXY behavior, tracker 120/min rate limit, limiter unit tests, health ok/failure, no-admin/no-CORS route surface, legacy email body/subject/recipients, SMTP STARTTLS/login transport with a fake SMTP, sent/failed status transitions, enqueue no-op vs configured broker, task retry configuration, and CLI resend paths. No test sends email or opens a network connection. Test catalog data is synthetic (`tests/helpers.py`); the suite never reads or modifies the real `content/products.json`.

## Implementation notes / deviations

- **No Django/DRF/admin/auth/sessions/CORS wildcard.** Routing, validation messages, DB access and email are reimplemented with FastAPI, SQLAlchemy and smtplib.
- **Geo enrichment is dropped** (out of scope per architecture). Tracker payloads are stored exactly as received; no `geo` metadata is added and no outbound lookup happens in the request path.
- **New tables only:** `contact_requests` and `tracker_events`; historical Django rows are not migrated.
- **Duplicate-lead protection:** migration 0002 adds the indexed `contact_requests.fingerprint` and backfills existing leads. Identical leads within `DUPLICATE_WINDOW_HOURS` (default 24 h) get HTTP 409 and are neither saved nor emailed; duplicate attempts still consume the shared contact rate limit. Check+insert is serialized by a PostgreSQL advisory lock (SQLite: `BEGIN IMMEDIATE`); a unique constraint cannot model the sliding window, and direct DB inserts bypass the API check.
- **Comment is unbounded** like the legacy `TextField`. Bound request size at the reverse proxy (e.g. Nginx `client_max_body_size`) if that matters publicly.
- **Length overflows:** `url` >1024, `product`/`category` >255 return 400 instead of a legacy DB error; long cookie ids/IPs are truncated to their columns. Over-long contact fields return the legacy-style 400 validation error.
- **Email validation** uses `email-validator` (syntax only, no deliverability/DNS check), matching the intent of the legacy `EmailField`.
- **Enqueue behavior:** a `memory://`/empty broker is treated as "no broker": no task is published and leads stay `pending`. Configure `CELERY_BROKER_URL` and run the worker to deliver mail. Local compose is expected to run the worker.
- **SMTP off by default:** `SMTP_ENABLED=false` prevents accidental mail in local development; production/compose must set it to `true` plus credentials/from/to.
- **ID type:** new IDs are BIGINT on PostgreSQL (legacy used `BigAutoField`) and INTEGER PRIMARY KEY on SQLite.
- **No CORS configuration hook** was added; same-origin proxying is required (as in the architecture).
- **OpenAPI** remains enabled at `/docs`, `/redoc`, `/openapi.json`; there is no admin UI.
- **Offline Alembic SQL:** `alembic upgrade head --sql` renders a PostgreSQL schema preview only; migration 0002 skips the data backfill offline and SQLite batch mode cannot render offline. Real databases must use online `alembic upgrade head`.
- **Docker build/runtime:** verified from the repository root. The full local stack (PostgreSQL, Redis, Celery worker, Mailpit) was built and exercised. That real run exposed a missing `packaging` dependency needed by kombu's Redis transport; it is now pinned in `requirements.txt` and the worker starts correctly.

## Handoff notes for integration

- The integrated local stack is in the repository root: `docker-compose.local.yml`, `deploy/frontend.Dockerfile`, `deploy/nginx/default.conf`. It runs the API migrations before uvicorn, starts the Celery worker with Redis, and proxies `/api/` and `/form/` same-origin.
- Follow-up dedup round: migration 0002 must run (the stack entrypoint runs migrations before uvicorn), which adds and backfills `contact_requests.fingerprint`; no data reset is needed for existing leads. `DUPLICATE_WINDOW_HOURS` defaults to 24 and is the Lead/owner policy knob.
- Content for `/api/products/` is baked into the image at `/srv/content/products.json`; rebuild the images after changing `content/`.
- Do not put production DB/SMTP credentials in `backend/.env` for local review; use placeholders. This deliverable did not connect to any production service.
- Production cut over to this stack on 2026-12-19; see docs/production-deployment.md. The legacy Django stack is stopped and retained for rollback; its lead/tracker rows were not imported into the new tables.
