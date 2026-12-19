# Safeisol — Nuxt 3 + FastAPI migration

**Status: deployed to production at safeisol.ru on 2026-12-19 (Nuxt 3 + FastAPI).** The legacy Django stack is stopped and retained for rollback. Do not run the retired legacy `deploy.py` / `deploy.sh`; see [docs/production-deployment.md](docs/production-deployment.md). The local-development instructions below remain valid.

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
- **`deploy/`**, **`docker-compose.local.yml`**, **`docker-compose.prod.yml`** — local and
  production container configs, Nginx configs and generated redirects.
- **`main/`**, **`safeisol/`**, **`manage.py`**, old `Dockerfile`/`docker-compose.yml` —
  legacy Django files kept as reference/rollback only. The new stack never imports or reads them.

## Production

The production site is the new Nuxt 3 + FastAPI stack; the legacy Django stack is stopped and kept for rollback.
The full rollout, backup, verification, TLS-renewal and rollback procedure is in
[docs/production-deployment.md](docs/production-deployment.md). Legacy Django contact/tracker tables remain in the
database untouched; their rows were not imported into the new tables. The independent production QA verdict is
**PASS** ([qa/qa-production-addendum.md](qa/qa-production-addendum.md)).

## Local development and review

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
- [docs/production-deployment.md](docs/production-deployment.md) — production topology, release, verification, TLS renewal and rollback.
- [docs/local-verification.md](docs/local-verification.md) — exact local review commands and checklist.
- [frontend/README.md](frontend/README.md) — build, CSS, tracker, Metrika and preview details.
- [backend/README.md](backend/README.md) — API, env, database, Celery, email and resend CLI.
- [content/README.md](content/README.md) — content schema, source and live-vs-fixture notes.
- [team-manifest.md](team-manifest.md) — team roles and write scopes.
- [qa/qa-report.md](qa/qa-report.md), [qa/qa-addendum.md](qa/qa-addendum.md), [qa/qa-round2-addendum.md](qa/qa-round2-addendum.md) and [qa/qa-production-addendum.md](qa/qa-production-addendum.md) — independent verification evidence. The round-2 and production addenda have verdict **PASS**.

## Verification commands

```powershell
node content/validate.mjs
Push-Location backend; .\.venv\Scripts\python.exe -m pytest -q; Pop-Location
Push-Location frontend; npm run generate; npm run test:e2e; Pop-Location
docker compose -f docker-compose.local.yml config --quiet
```

Production was cut over on 2026-12-19. Legacy deployment entrypoints are retired; see [docs/production-deployment.md](docs/production-deployment.md).