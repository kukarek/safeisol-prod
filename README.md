# Safeisol — Nuxt 3 + FastAPI migration

**Status: implemented, owner-review bug fixes applied, local QA PASS; NOT DEPLOYED.** Production still serves the legacy
Django site. Do not run `deploy.py`, `deploy.sh`, the legacy `Dockerfile`, or the legacy
`docker-compose.yml` for this migration until the owner approves the local review and the
production cutover is explicitly prepared.

## What changed

- **`frontend/`** — Nuxt 3 (Vue 3) frontend, ported from the legacy Django templates.
  Nuxt renders HTML at build time (`npx generate`) and behaves as an SPA after hydration.
  All public URLs, markup, CSS and visible content are preserved. No Node.js runtime is needed
  in production.
- **`backend/`** — FastAPI service for the lead form, tracker and legacy product read API.
  PostgreSQL is used for runtime data, with Celery + Redis for lead email delivery.
  No Django, DRF, admin, auth or sessions remain in the new stack.
- **`content/`** — versioned JSON content (the old admin was never used). Changes ship by
  rebuild/redeploy.
- **`deploy/`**, **`docker-compose.local.yml`** — local preview image/config and generated
  Nginx redirects.
- **`main/`**, **`safeisol/`**, **`manage.py`**, old `Dockerfile`/`docker-compose.yml` —
  legacy Django files kept as reference/rollback only. The new stack never imports or reads them.

## Local review

Start here: [docs/local-verification.md](docs/local-verification.md).

Quick path (no Docker needed, after dependencies are installed):

```powershell
# terminal 1 — API on 8100 (8000 is occupied by an unrelated local service)
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8100 --no-proxy-headers

# terminal 2 — static production build + API proxy on 3000
cd frontend
npm run generate
npm run preview -- --port 3000
```

Open http://127.0.0.1:3000/. Full Docker alternative with PostgreSQL, Redis, Celery and Mailpit
(verified locally): `docker compose -f docker-compose.local.yml up --build` (start Docker Desktop
first). Site: http://127.0.0.1:8080/, API docs: http://127.0.0.1:8100/docs, Mailpit:
http://127.0.0.1:8025/. By default all local ports bind to loopback only. For phone review on the
same Wi-Fi, start the frontend with `SITE_BIND_ADDR=0.0.0.0` (e.g. `$env:SITE_BIND_ADDR='0.0.0.0';
docker compose -f docker-compose.local.yml up -d frontend`) and open `http://<LAN-IP>:8080/`.
Only the site is published; API and Mailpit stay loopback.

Yandex.Metrika is intentionally **off** in local/dev builds so review does not pollute the
production counter. Production builds use `npm run generate:production` or
`NUXT_PUBLIC_METRIKA_ENABLED=true`.

## Preserved URLs

- `/`, `/catalog/`, `/category/<slug>/`, `/product/<slug>/`
- `/about/`, `/about/certificates/`, `/contacts/`, `/delivery/`
- `/complete_projects/` (including `?page=N`), `/services/`, `/services/<slug>/`
- `/sitemap.xml`, `/robots.txt`, `/llms.txt`, `/static/main/...`
- `POST /api/send_contacts/`, `POST /form/`, `POST /api/track/`, `GET /api/products/`
- `/category/sistemy-asu-tp/` remains a real 301 to the ASUTP product.
- `/admin/` is intentionally removed along with the admin.

## Docs and evidence

- [docs/migration-architecture.md](docs/migration-architecture.md) — architecture, URL/API/content contracts.
- [docs/local-verification.md](docs/local-verification.md) — exact local review commands and checklist.
- [frontend/README.md](frontend/README.md) — build, CSS, tracker, Metrika and preview details.
- [backend/README.md](backend/README.md) — API, env, database, Celery, email and resend CLI.
- [content/README.md](content/README.md) — content schema, source and live-vs-fixture notes.
- [team-manifest.md](team-manifest.md) — team roles and write scopes.
- [qa/qa-report.md](qa/qa-report.md), [qa/qa-addendum.md](qa/qa-addendum.md) and [qa/qa-round2-addendum.md](qa/qa-round2-addendum.md) — independent verification evidence. The round-2 owner-review addendum has verdict **PASS** after the certificate cold-load layout-shift fix was re-verified.

## Verification commands

```powershell
node content/validate.mjs
Push-Location backend; .\.venv\Scripts\python.exe -m pytest -q; Pop-Location
Push-Location frontend; npm run generate; npm run test:e2e; Pop-Location
docker compose -f docker-compose.local.yml config --quiet
```

Deployment: **blocked pending owner review**.
