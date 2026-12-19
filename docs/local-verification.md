# Local verification — Safeisol Nuxt 3 + FastAPI

This document is for local development and review. **Production was cut over to the Nuxt 3 +
FastAPI stack on 2026-12-19** (see [production-deployment.md](production-deployment.md)). The legacy
Django stack is stopped for rollback. Do not run the retired `deploy.py` / `deploy.sh`; the
production runbook and rollback commands are in the production-deployment document.

## Option A — fast local review (no Docker)

The new API must use **port 8100**. Port 8000 on this machine belongs to an unrelated running
CoreERP service; never kill it or point this project at it. The Nuxt preview/dev proxy defaults
to 8100.

### 1. API (terminal 1)

```powershell
cd C:\Users\mik16\Documents\Projects\safeisol\backend

# Only if .venv is missing:
# python -m venv .venv
# .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8100 --no-proxy-headers
```

Safe defaults: SQLite at `backend/safeisol.local.db`, no SMTP, no Redis required for the form.
The form is saved to SQLite; email notification is disabled by default. Leave the server running.
Optional checks: http://127.0.0.1:8100/healthz and http://127.0.0.1:8100/docs.

### 2. Frontend (terminal 2)

```powershell
cd C:\Users\mik16\Documents\Projects\safeisol\frontend
# Only if node_modules is missing: npm install
npm run generate
npm run preview -- --port 3000
```

Open **http://127.0.0.1:3000/**. `npm run preview` serves the generated production HTML and
proxies `/api` and `/form` to the API on 8100. For live-reload development use
`npm run dev -- --port 3000` instead (same proxy target).

```text
Ctrl+C in both terminals stops the local servers.
```

Notes:

- Yandex.Metrika is off in this local build. That is intentional.
- Reloading the browser does a full load; internal navigation should leave the header/footer
  mounted and change only the page content.
- Lead submissions are deduplicated for 24 hours by default (normalized name/phone/email/comment;
  `DUPLICATE_WINDOW_HOURS` changes the window). Repeating the same data within that window returns
  HTTP 409 and the UI shows «Заявка уже отправлена.». The general per-IP rate limit is 5 submissions
  per hour across `/api/send_contacts/` and `/form/`; duplicate attempts count toward it, and the
  sixth request gets the rate-limit message. To reset either state, stop the API and delete
  `backend/safeisol.local.db`, then run the migration again.
- To inspect saved leads without an admin:
  `.\.venv\Scripts\python.exe -c "import sqlite3; c=sqlite3.connect('safeisol.local.db'); print(c.execute('select id,name,email,status from contact_requests').fetchall())"`
- The `/category/sistemy-asu-tp/` URL must redirect (301) to the ASUTP product. The footer navigation
  is hidden by the legacy design, so test this from the catalog page's «Системы АСУ ТП» category
  link or by opening the URL directly.

## Option B — full local stack with Docker

Requires Docker Desktop to be running. This stack was built and exercised locally (see the QA
addendum): Nginx static serving + 301/404/proxy behavior, PostgreSQL migrations, the Celery worker
on Redis, and lead email delivery through Mailpit all worked. All published ports are bound to
127.0.0.1 only.

```powershell
cd C:\Users\mik16\Documents\Projects\safeisol
docker compose -f docker-compose.local.yml up --build
```

- Site: http://127.0.0.1:8080/
- API docs: http://127.0.0.1:8100/docs
- Lead email capture UI (Mailpit): http://127.0.0.1:8025/
- Stop: `docker compose -f docker-compose.local.yml down` (add `-v` to wipe the local DB).
- Phone review on the same Wi-Fi: publish the site on all interfaces with
  `$env:SITE_BIND_ADDR='0.0.0.0'; docker compose -f docker-compose.local.yml up -d --no-build frontend`
  and open `http://<PC-LAN-IP>:8080/`. API and Mailpit remain on loopback. Run the same command
  without the environment variable to return to loopback; no DB data is affected.

The compose stack uses local PostgreSQL, Redis, Celery, Mailpit and the production static build.
It does not read production credentials. Compose may print a harmless warning about an unset
`gzut` variable because it automatically reads the legacy root `.env` for interpolation; none of
this stack's values come from that variable. To test email delivery, submit the form and open
Mailpit at http://127.0.0.1:8025/.

## Review checklist

- [ ] Home, catalog, all 7 products, both categories behavior, all 4 services, about, certificates,
      contacts, delivery, projects, services.
- [ ] Header/footer do not flicker on internal navigation; active nav updates; mobile menu and
      search popup open/close and close on navigation.
- [ ] Category/catalog title top spacing matches other page titles at desktop and mobile widths.
- [ ] Product tabs actually switch ОПИСАНИЕ/ХАРАКТЕРИСТИКИ/ДОКУМЕНТЫ (exactly one panel visible),
      keep the page scroll position and do not add a # hash; images, lightbox, document links,
      questionnaire link, lead modal (open, submit success, scroll lock, close).
- [ ] On mobile, service detail pages show the fixed «Оставить заявку» + phone bar, the inline
      duplicate is hidden, and the bar moves away when the footer is visible; desktop keeps the
      inline button.
- [ ] About <-> Certificates via the sticky sidebar keeps the scroll position and does not reload
      the page CSS; header/breadcrumb navigation still scrolls to the top.
- [ ] Certificates zoom lightbox; projects pagination (8 per page, `?page=2`), full-size image.
- [ ] Search returns matching products and navigates.
- [ ] Contacts iframe/map, phone/email links, address.
- [ ] `/category/sistemy-asu-tp/` -> 301 -> product; unknown URL -> styled 404 with HTTP 404.
- [ ] Titles/descriptions/canonical/OG and JSON-LD in page source for every page.
- [ ] `/sitemap.xml` (20 URLs), `/robots.txt`, `/llms.txt`.
- [ ] Form creates a row and the page shows «Заявка принята!»; repeating the same data shows
      «Заявка уже отправлена.» and creates no second row; tracker calls succeed.
- [ ] The per-IP contact limit is shared by both endpoints and returns the rate-limit message after
      five attempts in an hour (use a test IP or reset the local API/DB).
- [ ] No Yandex.Metrika requests in local build; no admin.

## What is intentionally not part of this review

- Production deployment, DNS/TLS, production database cutover.
- Editing content without a rebuild (the new content is versioned JSON; rebuild/redeploy).
- Historical Django contact/tracker data (new tables are created; no legacy data import).
- External geo enrichment for tracker events.
- A content editor/admin.

The owner-approved production cutover was completed on 2026-12-19. The legacy deploy files are kept
for rollback reference and are now guarded from accidental use; see production-deployment.md.