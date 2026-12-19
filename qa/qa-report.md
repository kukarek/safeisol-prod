# Safeisol migration — independent QA report

> **Addendum (2026-12-19, ~18:47):** A fix-round re-verification is in [qa-addendum.md](qa-addendum.md). **Updated verdict: PASS.** The two Major documentation items and the OG-image item are fixed; the Docker stack was built/run and re-verified. The Docker 'not executed' limitations later in this report are superseded by the addendum.

**Role:** qa-reviewer (independent verification)
**Date:** 2026-12-19 (Europe/Moscow), verification window ~18:20–18:35
**Repo:** `C:\Users\mik16\Documents\Projects\safeisol`
**Stage:** review — final independent check before the owner's local review
**Verdict at the time of this original report: CONCERNS** — no functional/technical blocker was found and all required runtime checks passed, but two owner-facing documentation inconsistencies (and a few minor caveats) should be addressed before/at the owner review.

Scope: content/static, backend (pytest + HTTP on host port 8100 with a throwaway SQLite DB), frontend static build + preview server on 3000 + real API, Playwright browser flows, SEO parity against legacy templates, hygiene, Docker/Nginx config by inspection, and falsification of the frontend-engineer's claims. **Nothing was deployed, committed, pushed, or sent by real email. Production https://safeisol.ru was not visited.** QA wrote only under `qa/`.

---

## 1. Environment and exact commands

Environment observed:

- Windows, PowerShell; Node `v26.12.1`, npm `12.0.2`, Python `3.13.3`.
- Backend venv `backend/.venv` already present; backend test suite: **72 passed, 1 warning**.
- System Python 3.13 had Playwright **1.59.0**; Chromium HeadlessChrome `147.0.7727.15`. Browser profile was created in OS temp (`%TEMP%/safeisol-qa-profile-*`) and removed; never inside `frontend/`.
- Project FastAPI ran on **127.0.0.1:8100**; static preview on **127.0.0.1:3000**. Port 8000 was observed occupied by the unrelated CoreERP process (PID 20812) and was **never touched**.
- Docker CLI present, **daemon not running**: `docker info` failed (`open //./pipe/dockerDesktopLinuxEngine`); only `docker compose ... config` was executed. **No image was built or run.**
- Throwaway DB: `%TEMP%/safeisol-qa-20261219-182009/qa-throwaway.db` (SQLite), created by Alembic `upgrade head`; no repo-local `backend/safeisol.local.db` was created. No `backend/.env` / `frontend/.env` was created. The legacy root `.env` was never read into this report.
- No production DB/SMTP/Metrika calls were made. Backend process used `SMTP_ENABLED=false`, `CELERY_BROKER_URL=memory://`, `TRUST_PROXY=false`.

Commands run (from repo root unless noted):

```powershell
node content/validate.mjs
# backend
cd backend
.\.venv\Scripts\python.exe -m pytest -q                              # 72 passed
$env:DATABASE_URL='sqlite:///<...>/qa-throwaway.db'
.\.venv\Scripts\python.exe -m alembic upgrade head                   # exit 0
.\.venv\Scripts\python.exe -m alembic check                          # No new upgrade operations detected.
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8100 --no-proxy-headers
.\.venv\Scripts\python.exe qa/evidence/api_probe.py                  # HTTP/API + rate limit + DB checks
# frontend
cd frontend
npm run generate                                                    # exit 0
node scripts/preview.mjs --port 3000
# QA probes (system Python / backend venv; scripts under qa/evidence)
python qa/evidence/browser_checks.py                                # Playwright, 67 checks
python qa/evidence/preview_probe.py
python qa/evidence/seo_parity.py
python qa/evidence/asset_head_check.py
python qa/evidence/meta_dump.py ; python qa/evidence/jsonld_types.py
python qa/evidence/sitemap_canonical_check.py
# integration config inspection
docker compose -f docker-compose.local.yml config
```

Working-tree note: while QA ran, another agent updated root `README.md` and created `docs/local-verification.md` (both were re-read; `docs/local-verification.md` exists at report time and is linked from `README.md`). QA did not modify them. Root `README.md` now has correct local 8100 commands. A concurrent headless client also caused 2 extra tracker rows in one intermediate browser run (`/about/`, different visitor/session IDs); the final browser run was clean (56 browser events, 0 foreign rows).

---

## 2. Checks and evidence

Legend: PASS unless explicitly marked CONCERN/FAIL.

### 2.1 Content / static

| Check | Result | Evidence |
|---|---|---|
| `node content/validate.mjs` | **PASS** | `RESULT: PASS (2025 checks, 0 errors)`; `categories=2, products=7, services=4, projects=37, certificates=11`; `asset references checked: 148 (missing 0)`; `static SHA-256 comparisons: 347/347`; `sensitive source values checked: 21`. Exact output is quoted in section 9. |
| Counts 7/2/4/37/11 | **PASS** | validator output above; matches `content/README.md` and `data.json`. |
| All content/static references resolve | **PASS** | validator 148 explicit refs, 0 missing; QA additionally HEADed all generated assets (see 2.6). |
| Static mirror parity | **PASS** | validator 347/347 SHA-256 identical to legacy `main/static/main`. |

### 2.2 Backend

| Check | Result | Evidence |
|---|---|---|
| Pytest suite | **PASS** | `72 passed, 1 warning in 5.34s` (warning is Starlette/anyio TestClient deprecation; third-party). |
| `GET /healthz` | **PASS** | HTTP 200 `{"status":"ok"}`. |
| `GET /api/products/` | **PASS** | 200; 7 items; keys `id,title,url,slug,content,category,keywords,description`; every `url` is `/product/<slug>/`. |
| Contact valid / invalid | **PASS** | valid form → 200 `{"success":true}`; invalid email → 400 `{"success":false,"errors":{"email":["Введите корректный адрес электронной почты."]}}`. |
| `/form/` alias + JSON body | **PASS** | `POST /form/` → 200 `{"success":true}`; `POST /api/send_contacts/` with JSON → 200. Alias shares the contact limiter. |
| Contact rate limit 5/hour | **PASS** | 5 allowed across `/api/send_contacts/` + `/form/`; 6th → 429, `Retry-After: 3600`, Russian message. |
| Tracker valid/invalid + cookies | **PASS** | valid `page_view` with `visitor_id=qa-visitor-123`, `session_id=qa-session-456` → 200; DB row stored both cookies, `metadata={"source":"qa","n":7}`, `product`/`category`, IP `127.0.0.1`, `User-Agent`. Missing url/event_type → 400 `event_type и url обязательны`; unknown type → 400 `Неизвестный event_type: ...`; malformed JSON → 400. |
| Tracker rate limit 120/min | **PASS** | 120 requests allowed total (5 earlier calls + 115 more), 121st → 429, `Retry-After: 59`. |
| Lead persists in the new DB | **PASS** | SQLite tables `alembic_version, contact_requests, tracker_events`. 4 probe leads + browser lead all `status=pending`, `error_message=""`, name/phone/email/comment/page_title intact. Browser lead id 8: `QA Browser Lead / qa-browser@example.com / pending / "Термочехлы взрывозащищенные SAFEISOL Ex"`. No `sent` rows: SMTP disabled, no email attempt. |
| No admin/auth/CORS wildcard | **PASS** | `/admin/, /admin, /api/admin/, /django-admin/, /api/auth/login/` → 404. OpenAPI paths only `/api/products/, /api/send_contacts/, /api/track/, /form/, /healthz`; no `securitySchemes`. With `Origin: https://evil.example`: no `Access-Control-Allow-Origin` on GET; OPTIONS preflight → 405 without CORS headers. |
| No production credentials needed | **PASS** | API ran with no `backend/.env`, `SMTP_ENABLED=false`, `CELERY_BROKER_URL=memory://`, throwaway SQLite URL; leads saved `pending`. Config anchors env file to `backend/.env` and never reads the legacy root `.env` (code inspection; root `.env` ignored by git). |
| Alembic drift | **PASS** | `alembic check` → "No new upgrade operations detected.", exit 0 (`qa/evidence/alembic-check.txt`). |

### 2.3 Frontend build / static preview HTTP

| Check | Result | Evidence |
|---|---|---|
| `npm run generate` | **PASS** | exit 0; Nitro "Prerendered 44 routes"; see `qa/evidence/frontend-generate.log`. |
| Route/file counts | **PASS** | Output: **44** prerender artefacts = **23 HTML** + **21 `_payload.json`**. 23 HTML = 20 public page `index.html` + `404/index.html` + root `404.html` + `200.html` (SPA fallback). Full list: `qa/evidence/generated-html.txt`. |
| All 20 public URLs | **PASS** | All 20 return 200 via `npm run preview -- --port 3000` (not dev); titles/canonicals recorded in `qa/evidence/preview_probe_results.json`. |
| Trailing-slash behavior | **PASS** | `/about`, `/catalog`, `/product/termochehly-ognestojkie-safeisol` → 301 to slash variants. |
| Single-product category 301 | **PASS** | `/category/sistemy-asu-tp/` and `/category/sistemy-asu-tp` → 301 `Location: /product/avtomatizirovannye-sistemy-upravleniya-tehnologicheskimi-processami-i-zashity/`. Same rule exists in Nitro routeRules and `deploy/nginx/redirects.conf`. |
| Styled 404 | **PASS** | Unknown URL → HTTP **404**, styled page with title `Страница не найдена`, header/footer, `noindex, follow`; direct `/404.html` and `/404/` serve 200. Browser screenshot `qa/screenshots/11-404.png`. |
| Proxy `/api` and `/form/` | **PASS** | Through preview: `GET /api/products/` → 200, 7 items; `POST /form/` → 200 `{"success":true}`; `POST /api/track/` → 200. |
| SEO files served | **PASS** | `/sitemap.xml` 200 (20 `<loc>`), `/robots.txt` 200, `/llms.txt` 200; served bytes match generated files (except multibyte display length); `Host: https://safeisol.ru` and `Sitemap: ...` present. |
| Sitemap set equals public routes | **PASS** | 20 = 7 products + 1 non-single-product category + 4 services + 8 static pages; 404 and `/category/sistemy-asu-tp/` absent; every sitemap URL has a generated page (`qa/evidence/sitemap_canonical_check.py` output). |
| `/admin/` absent | **PASS** | HTTP 404 through preview; no frontend admin page/route; backend has no admin route. |

### 2.4 Browser checks (real API, Playwright)

Final run: **67/67 checks PASS** (`qa/evidence/browser_results.json`, `qa/evidence/browser-run.log`). Screenshots in `qa/screenshots/` (01-home-desktop … 12-home-final).

| Check | Result | Evidence |
|---|---|---|
| Header/footer persist on client nav, no full reload | **PASS** | JS marker survived, `.header` DOM node identity preserved, **0 same-origin document requests** on nav; header/footer counts preserved; title, description and canonical updated per route. All navbar transitions (home→catalog→about→services→projects→delivery→contacts→home) passed. |
| Active nav | **PASS** | Catalog → "Каталог товаров"; About/certificates → "О компании"; Services/service → "Услуги"; Projects/Delivery/Contacts as expected; home and category pages have no highlight (matches legacy header template). |
| Mobile menu | **PASS** | 390×844: `#mobile-menu-button` visible; `#mob-panel-nav` gets `active` (left 0px); link to `/contacts/` navigates without reload and closes menu. Screenshots 09/10. |
| Search popup and results | **PASS** | Popup opens; query `термочехлы` gives 5 matching products; result click navigates to product page, popup closes, no reload; `search_query` and `search_click` stored. Screenshot 03. |
| Lead modal submit + row saved | **PASS** | Alert `Заявка принята!`, modal closes; DB row id 8 `pending`; `lead_submit` event stored. Modal also closes on client navigation and scroll lock is released. |
| Tracker events + cookies | **PASS** | Cookies `visitor_id` / `session_id` set. Final run: **56/56 events** carry this browser's cookie IDs (`0` foreign rows). Event counts: 23 `page_view`, 15 `product_view`, 3 `catalog_view`, 1 `category_view`, 3 `product_tab`, 2 `product_image_view`, 1 `search_query`, 1 `search_click`, 1 `doc_download`, 1 `lead_submit`, 5 `time_on_page`. Initial home `page_view` count = **1** (no double count). Metadata has screen/viewport/device_type/language/timezone etc. |
| Product tabs/images/lightbox/questionnaire | **PASS** | 4 mini images; selecting image 2 changes main image (`1111.webp → 2222.webp`); lightbox opens with naturalWidth > 0 and closes; characteristics table (22 rows) and documents tab (1 doc) work; questionnaire link in lead modal resolves 200; screenshot 04/05. |
| Certificates lightbox | **PASS** | 11 certificate images; lightbox opens with naturalWidth 899 and closes; screenshot 07. |
| Projects pagination | **PASS** | 8 items page 1; `?page=2` → 8 items, different images, client nav no reload; `?page=5` → 5 items (8+8+8+8+5=37); direct `/complete_projects/?page=2` → 8 items. Screenshot 08. |
| Single-product category client navigation | **PASS** | Visible catalog category-title link `/category/sistemy-asu-tp/` → product URL with 0 document requests (catalog page is the working path; see docs concern about the hidden footer link). Normal category `/category/termochehly/` → 6 cards, no reload. |
| 404 | **PASS** | HTTP 404, styled `.404_mess` visible, header/footer; title `Страница не найдена`, robots noindex. No `page_view` sent for the 404 URL. |
| Site Yandex.Metrika off in local/default build | **PASS with caveat** | No `script[src*="mc.yandex.ru"]`, `window.ym` undefined, 0 requests containing counter **111835805**, 0 site Metrika requests. Caveat: the Contacts page's Yandex Maps iframe (legacy embed) itself requests `mc.yandex.ru` counters **3** and **44120344** (8 requests in final run). That is third-party map analytics, not the site counter. |
| Console/page errors | **PASS** | No uncaught page errors. Only console error is the intentional 404 document's "Failed to load resource... 404". No unexpected HTTP ≥400 in page session. |

### 2.5 SEO parity (legacy templates = source of truth)

| Check | Result | Evidence |
|---|---|---|
| title/description/keywords/canonical/robots/OG/Twitter on 12 representative pages | **PASS** | **185 fields compared across home, catalog, category, product, services, service, about, certificates, contacts, delivery, projects, 404 → 0 mismatches; 0 unexpected legacy-absent fields.** Automated diff: `qa/evidence/seo_parity_results.json`; raw meta dump: `qa/evidence/generated-meta-dump.json`. |
| JSON-LD blocks | **PASS** | Every legacy JSON-LD type is present and values match the legacy blocks (home Organization/WebSite/FAQPage, CollectionPage on catalog/category/projects, Product, AboutPage, LocalBusiness, Service on services/service). `BreadcrumbList` is added on most pages (additive; valid). `qa/evidence/jsonld_types_results.json`; `qa/evidence/generated-meta-dump.json`. 404 has no JSON-LD (legacy parity). |
| 404 SEO | **PASS** | Exact legacy title/description/robots/OG values; no canonical/twitter/og:locale (legacy parity). |
| Yandex verification meta | **PASS** | `<meta name="yandex-verification" content="7c0358a3a0d6bcfb">` present in all generated pages (legacy only home; additive). |
| sitemap/robots/llms | **PASS** | 20-URL sitemap matches routes; robots/llms mirror legacy semantics with `https://safeisol.ru` host. |

### 2.6 Static/API/build hygiene

| Check | Result | Evidence |
|---|---|---|
| No `/admin` route | **PASS** | Preview 404; no admin page; OpenAPI no admin paths. |
| No Django/DRF runtime in new stack | **PASS** | backend app/tests/alembic only mention "Django" in comments/docstrings; no imports; requirements contain no Django/DRF. Frontend only has `/admin` in robots directives and a comment about Django's paginator; no Django runtime. |
| Packages/docs consistency | **CONCERN** | Local 8100 is consistent in root README, docs/local-verification.md, frontend README, nuxt.config, preview script, .env.example, compose mapping, Nginx upstream `api:8000`. **But `backend/README.md` still tells you to run locally on 8000 (`--port 8000`, API/docs/health/curl URLs, `docker run -p 8000:8000`) and `docs/migration-architecture.md` line 105 says dev proxy → 8000.** See Major. |
| Content path | **PASS** | Backend default `<repo>/content/products.json`; Docker copies content to `/srv/content/products.json` and compose does not override; frontend reads `../content/*.json`; Docker build copies `content` and `frontend` to `/site`. |
| Env names | **PASS** | All 21 backend Settings fields match `backend/.env.example` (database URL/content path present as documented examples/comments); compose env keys all map to Settings; legacy env names only documented as translations. |
| `.gitignore` coverage | **PASS with note** | `backend/.venv`, `frontend/node_modules`, `frontend/.output`, `frontend/.nuxt`, `backend/safeisol.local.db`, `.env`, `backend/.env` all ignored. No tracked node_modules/.venv/.env/.db/.output/.nuxt. Note: generated `frontend/public/css/pages/*.css` and `frontend/public/{sitemap.xml,robots.txt,llms.txt}` are **not** ignored (regenerated on prebuild; intentionally in public? decide whether to commit/ignore). |
| Secrets / large tracked blobs | **PASS** | Pattern scan of new code/content found no private keys/cloud keys; no tracked secrets/large node_modules/.venv; largest tracked files are legacy media (≤2.6 MB). Root `.env` remains untracked/ignored. |
| Media 404s | **PASS** | HEAD of all **434** files in `frontend/.output/public` through preview → all 200 (0 non-200). 129 content-derived media/doc/cert/project URLs → 0 missing; 2 font URLs in CSS → 0 missing. Browser session had no unexpected HTTP ≥400. Caveat: catalog/about `og:image` points to legacy `/static/logo.webp` which is 404 locally (see minor). |
| Generated HTML machine-specific paths | **PASS** | Scan of all HTML for `mik16`, `C:\`, `AppData`, `safeisol-qa`, `127.0.0.1:8100`, `localhost:8100`, `file:///`, `.venv`, `node_modules` → 0 hits. |
| No admin/old Django URLs in generated HTML | **PASS** | 0 generated HTML files contain `/admin/`; no `/django-admin/`. |

### 2.7 Integration configs — by inspection (not executable here)

| Check | Result | Evidence / reasoning |
|---|---|---|
| Compose YAML | **PASS (config only)** | `docker compose -f docker-compose.local.yml config` exit 0; services: db, redis, api, worker, frontend, mailpit. API published port `8100:8000`; frontend `8080:80`; Mailpit `8025`. Compose emits `"gzut" variable is not set` warning from automatic `.env` interpolation; config still valid and local compose does not depend on it. |
| Backend Dockerfile / context | **PASS by inspection** | Compose build context is repo root, Dockerfile `backend/Dockerfile`; Dockerfile copies `backend/requirements.txt`, `backend/app`, `backend/alembic`, `backend/alembic.ini`, `content`; WORKDIR `/srv/backend`; content default resolves to `/srv/content/products.json`; runs as non-root; runtime deps include fastapi/uvicorn/SQLAlchemy/alembic/psycopg/celery/redis; compose command runs migrations then uvicorn on container 8000. No obvious build-context mismatch. |
| Frontend Dockerfile | **PASS by inspection** | Context root; copies `content`, `frontend`, `scripts`; runs `scripts/generate-nginx-redirects.mjs`; `npm ci && npm run generate`; build arg `NUXT_PUBLIC_METRIKA_ENABLED` default `false`; runtime nginx copies `deploy/nginx/default.conf`, generated redirects to `/etc/nginx/snippets/safeisol-redirects.conf`, and `.output/public` to `/usr/share/nginx/html`. Redirects snippet is generated from content (single-product category). Node 22 image; local Node 26, both satisfy Nuxt 3.21. |
| Nginx rules | **PASS by inspection** | `api:8000` upstream; include generated 301 locations (both slash variants); `/api/` proxy with forwarded headers; exact `/form/` proxy; static/fonts/`_nuxt` via root; `try_files $uri $uri/ =404` (no SPA catch-all, so unknown URLs 404); `error_page 404 /404.html`; `index index.html`. By inspection no required 301/404/proxy/static rule is missing. Note: `/form` without trailing slash is not proxied by Nginx (preview accepts it), but the public contract uses `/form/`. Nginx itself was **not executed** (no daemon; no nginx binary test). |
| Compose↔Nginx port story | **PASS** | Container-internal API `8000` matches `api:8000`; host `8100` is in compose; frontend preview locally defaults to 8100. |
| Potential real-build/runtime issues | **No blocker identified** | Could not build/run images. Items to watch: `docker compose` "gzut" warning (env contamination); unpinned `mailpit:latest`; Mailpit / Postgres / Redis are local-only; frontend build depends on `npm ci` lockfile validity (not run in Docker). Nginx image's `/etc/nginx/snippets` directory creation via COPY of a file should work; not runtime-verified. |

---

## 3. Claim falsification (frontend-engineer summary)

| Claim | Verdict | Actual evidence |
|---|---|---|
| "43+ prerender routes" | **True as output count, not page count** | Nitro reported **44 prerendered routes**; filesystem shows **23 HTML + 21 `_payload.json` = 44** artefacts. Pages are 20 public + `/404` + `404.html` + `200.html`. |
| "23 HTML" | **True** | 23 `.html` files (including `200.html`, `404.html`, `404/index.html`). `qa/evidence/generated-html.txt`. |
| "20 required pages" | **True** | 20 public pages (`/` + 7 products + 1 category + 4 services + 7 static pages) all return 200; sitemap has exactly those 20. |
| "Tracker count" | **True for the event-type set; not every type was browser-exercised** | New event-type tuple has **14** values and is **identical (same order/names) to legacy `TrackerEvent.EVENT_TYPES`**. Browser run stored 11 types (23 `page_view`, 15 `product_view`, etc.); API accepts the full 14-type set (validation constant) and probe exercised `page_view`/`scroll_depth` + rejected unknown/missing. Not browser-exercised: `phone_click`, `breadcrumb_click`, `scroll_depth` in the SPA. |
| "Redirect" | **True** | 301 for `/category/sistemy-asu-tp/` and no-slash, server-level in preview; same rule in Nitro routeRules/script-generated Nginx snippet; client-side navigation reaches product with no reload. |
| "Metrika gating" | **True for the site counter, with a qualification** | Default/local build: 0 site Metrika requests, no `mc.yandex.ru` site script, `window.ym` undefined; code returns early unless `NUXT_PUBLIC_METRIKA_ENABLED=true`. Not built with `generate:production` here (test gap). Qualification: Yandex Maps iframe on `/contacts/` loads Yandex's own Metrika counters (3, 44120344) even in local build. |

---

## 4. Blockers / Major / Minor

### Blockers (must fix)
**None** — no failed functional/security check, no data loss, and the owner's primary local-review instructions (`docs/local-verification.md` + root README) work as written.

### Major
1. **Local port documentation inconsistency.** The requirement is host API port **8100** (host 8000 is occupied by CoreERP), and root README / `docs/local-verification.md` / frontend README / nuxt.config / preview script / compose mapping / .env.example all use 8100 locally. But:
   - `backend/README.md` "Run the API locally" uses `--port 8000` and `http://127.0.0.1:8000` for API/docs/health/curl (`lines ~79-92, 198, 222`), plus `docker run ... -p 8000:8000` (`~316`).
   - `docs/migration-architecture.md` line 105 says dev mode proxies to `http://127.0.0.1:8000`.
   An owner who opens `backend/README.md` instead of `docs/local-verification.md` will bind/collide with 8000. Fix these two docs to state host 8100 locally and 8000 only as the container-internal port (or label the 8000 commands as non-local/host-unavailable). Reproduction: `Select-String -Path backend/README.md,docs/migration-architecture.md -Pattern 8000`.
2. **`docs/local-verification.md` tells the owner to use the footer link to check the single-product category redirect.** That link is hidden on both desktop and mobile by the legacy UI CSS: `main/static/main/css/ui.css:1685` (`.footer .footer-nav { display: none; }`) and `adaptive.css:429` (`.footer-nav { display: none; }`). In the preview, `.footer a[href='/category/sistemy-asu-tp/']` has zero bounding box and Playwright reports "element is not visible"; footer nav is intended legacy behavior. The redirect itself works (direct URL 301; visible catalog category-title link `/category/sistemy-asu-tp/` performs the client-side redirect without reload). Fix the doc wording to point at the catalog category link or the direct URL.

### Minor / caveats
1. **Broken legacy OG image for catalog and about.** Generated `/catalog/` and `/about/` keep the legacy `og:image` value `https://safeisol.ru/static/logo.webp`; local preview returns **404** for `/static/logo.webp` (only `/static/main/media/logo.webp` exists). This is exact legacy-template parity and `frontend/README.md` acknowledges it, but social previews for those pages will be broken. Consider `logo-ico.png` or restoring the file (not a migration regression).
2. **Third-party Yandex Metrika via the map iframe.** Site counter 111835805 is correctly off, but `/contacts/` embeds `https://yandex.ru/map-widget/...` and that iframe loads `mc.yandex.ru` counters 3 / 44120344. This is legacy behavior, but the claim "no Yandex Metrika loaded in local build" should be read as "no site Metrika counter". If strict no-Metrika local review is required, the map needs an alternative/placeholder.
3. **Generated files under `frontend/public` are not gitignored.** `public/css/pages/*.css` (12 files) and `public/sitemap.xml`, `robots.txt`, `llms.txt` are regenerated by prebuild/config start but are not in any .gitignore. They will be committed unless the Lead decides otherwise. All true build caches/output (`.output`, `.nuxt`, `node_modules`, `.venv`, `.db`) are ignored.
4. **Compose warnings/config edge cases (inspection only).** `docker compose -f docker-compose.local.yml config` prints `"gzut" variable is not set` (root `.env` interpolation). Config is valid; local compose doesn't use that variable. The compose also publishes API host port 8100 while setting `TRUST_PROXY=true` (intended to trust Nginx); direct local access could spoof `X-Forwarded-For` to evade in-memory rate limits — low risk locally, but worth hardening (bind internally or document). Nginx exposes only exact `/form/`, while preview accepts both `/form` and `/form/`; legacy/public contract uses `/form/`.
5. **Legacy tracker quirk preserved:** `product_view` fires on any page with a `.section-title` (about, certificates, projects, services), not just products, because legacy `tracker.js` did the same `getProduct()` check. Observed 15 `product_view` events in the browser run across non-product pages. Not a regression, but it may pollute analytics; flagging for owner awareness.
6. **Root `README.md` / `docs/local-verification.md` were modified/created by another agent during QA.** They were re-read at the end; QA's findings reflect the final text. QA did not edit them.

---

## 5. Legacy-behavior deviations / notes

- All 20 public URLs and trailing-slash behavior were preserved; `/category/sistemy-asu-tp/` is a real server-level 301 (same rule in Nitro routeRules, generated Nginx snippet, and preview).
- Extra generated artefacts: `/404` route, `/404.html`, `/200.html` SPA fallback; `/200.html` and `/404` are not in the sitemap. Not public-URL changes.
- SEO: 185 fields matched legacy exactly across the 12 representative pages; JSON-LD legacy types/values preserved, `BreadcrumbList` added on most pages; Yandex verification meta now global (legacy home only). Legacy `og:image` `/static/logo.webp` preserved (404 locally — see minor).
- 404: styled, HTTP 404, no `page_view` tracker event (the 404 template's tracker guard works); delegated click events could still fire on the 404 page (frontend README note). No `page_view` for the 404 URL was stored.
- Tracker is route-aware: initial `page_view` exactly once; one per navigation; `time_on_page` on route leave; `scroll_depth` reset; SPA search/tabs/images/questionnaire/lead events stored. `product_view` semantics match legacy quirk above. All 14 event names match legacy.
- Product/service cards are `<NuxtLink>` anchors instead of legacy `div onclick`; breadcrumbs use canonical trailing slashes (documented). Visual parity was checked with screenshots only, not a pixel diff.
- Backend API and tracker field semantics preserved (products 8-field JSON; Russian validation messages; tracker event set; contact 5/hour; tracker 120/min). Rate limiting is in-memory per process, as documented (legacy used LocMemCache too), so multi-worker behaviour differs from a shared limiter.
- `/admin/` intentionally removed; robots still disallows `/admin/` (legacy semantics).
- No historical leads/tracker data migrated (new tables only; architecture non-goal).
- No CORS wildcard. Backend OpenAPI defaults (`/docs` etc.) exist locally; Nginx only proxies `/api/` and `/form/`, so production Nginx does not expose them.
- Docker/PostgreSQL/Celery/Redis/Mailpit integration was **not executed**; only YAML/config inspection. No production credentials used.

---

## 6. Test gaps / what was not executed

> **Addendum note:** Docker/Nginx/SMTP-via-Mailpit/Celery/Redis runtime was later built and verified, and the Nginx redirect defect was fixed and re-tested; see [qa-addendum.md](qa-addendum.md). The Docker/SMTP/Postgres/Redis gaps in this historical section are superseded.

- **Docker**: daemon not running → no image build, no container start, no Nginx `nginx -t`, no compose up, no Postgres/Redis/Celery/Mailpit runtime. `docker compose config` and inspection only. README itself says builds were not executed.
- **Real SMTP/Celery/Redis/PostgreSQL**: not exercised; pytest mocks enqueue/SMTP; leads stayed `pending`; no real email. Worker CLI (`app.cli`) not run.
- **Production Metrika-enabled build**: `npm run generate:production` not executed (to avoid disturbing the local output); gating verified by code path + default build absence. Production site was not visited.
- **`npm run dev`**: not run; checks used `npm run generate` + `npm run preview`.
- **Browsers/devices**: Chromium headless only (Playwright 1.59); no Firefox/WebKit, no real phones/tablets; mobile tested with 390×844 viewport emulation. No accessibility audit / Lighthouse / performance budget.
- **Tracker coverage**: browser exercised 11 of 14 event types; `phone_click`, `breadcrumb_click`, `scroll_depth` were not triggered in the browser (API probe sent `scroll_depth`; event-type set equality was verified). Anti-double-count for revisits was verified for initial home only.
- **Routes**: all 20 URLs checked over HTTP; browser flows covered representative pages, not every product/service page. No deep crawl for every link (asset HEAD check covered all generated files).
- **Content**: validator and counts verified; did not independently re-verify content against the live production site (prohibited; snapshot 2026-12-19 is the source).
- **Docker build failure modes**: e.g. `npm ci` lock sync in Node 22 image, psycopg wheel availability, Nginx `/etc/nginx/snippets` creation — not run.
- **Visual pixel diff**: screenshots saved, but no automated visual regression comparison to legacy templates.
- **Rate limits in browser**: browser flow produced one submission; API probe covered the 5/hour and 120/min boundaries.
- **Throwaway DB**: the DB remains outside the repo at `%TEMP%/safeisol-qa-20261219-182009/qa-throwaway.db` as evidence; browser profile was removed. No repo-local DB/env files were created.

---

## 7. File-scope check / cleanup

- **Wrote only `qa/**`: `qa/qa-report.md`, `qa/evidence/**` (probe scripts/results/logs), `qa/screenshots/*.png`. No edits to `backend/**, frontend/**, content/**, deploy/**, root configs, legacy Django files, or git index. No `git add`/`commit`/`push`; `git diff --cached --name-only` is empty.
- **Working-tree changes by others**: root `README.md` modified and `docs/local-verification.md` created by another agent during this review (not QA). QA re-read them; findings reference final state. No QA modification there.
- **Allowed generated artefacts from commands**: `frontend/.output/public`, `frontend/.nuxt`, `frontend/public/css/pages/*.css`, `frontend/public/{sitemap.xml,robots.txt,llms.txt}`, backend/`.pytest_cache`, and `__pycache__` (some pre-existing). These come from `npm run generate`/`pytest`; no product source changed. The `.output`/`.nuxt` caches are gitignored; the generated CSS/SEO files are not (see minor).
- **Processes**: preview (Node `scripts/preview.mjs`) and FastAPI (`uvicorn app.main:app`) started by QA were stopped and verified: **ports 3000 and 8100 have 0 listeners**; no `nuxt`/preview/uvicorn process remains. Port 8000 still has the unrelated CoreERP listener (PID 20812) — untouched. No unrelated processes were killed.
- **No `backend/safeisol.local.db`, `backend/.env`, `frontend/.env`, or `frontend/.env.local`** exists in the repo after QA.
- **No deployment/commit/push**.

---

## 8. Evidence index (all under `qa/`)

- `qa/qa-report.md` — this report.
- `qa/evidence/api_probe.py` / `api_probe_results.json` — HTTP/status/rate-limit/DB evidence.
- `qa/evidence/preview_probe.py` / `preview_probe_results.json` — 20 URL, redirects, 404, proxy, sitemap/robots/llms checks.
- `qa/evidence/browser_checks.py` / `browser_results.json` / `browser-run.log` — Playwright 67-check run, event counts, cookies, console/page errors.
- `qa/evidence/seo_parity.py` / `seo_parity_results.json` — 185-field legacy-vs-generated SEO diff.
- `qa/evidence/meta_dump.py` / `generated-meta-dump.json` — all meta/links/JSON-LD per representative page.
- `qa/evidence/jsonld_types.py` / `jsonld_types_results.json`; `jsonld_dump.py` — JSON-LD types/values.
- `qa/evidence/asset_head_check.py` / `asset_head_results.json` — 434/434 HEAD 200, 129 content refs, fonts.
- `qa/evidence/sitemap_canonical_check.py`; `generated-sitemap.txt`, `generated-html.txt`.
- `qa/evidence/frontend-generate.log` — exit-0 generation and 44-route output.
- `qa/evidence/alembic-upgrade.txt`, `alembic-check.txt`.
- `qa/screenshots/` — 01-home-desktop, 02-catalog-desktop, 03-search-popup, 04-product-lightbox, 05-lead-modal-questionnaire, 06-lead-modal-filled, 07-certificates-lightbox, 08-projects-page2, 09-home-mobile, 10-mobile-menu, 11-404, 12-home-final (+ probe-about-or-footer.png from an intermediate debug probe).
- Additional debug scripts retained for transparency: `footer_probe.py`, `dbtest.py`, `cookie_mismatch_check.py` (not part of the pass/fail results).

---

*Prepared by qa-reviewer. All QA-started servers are stopped; no deployment or repository history changes were made.*

---

## 9. Key raw outputs

Content validation (exit 0):

```text
Safeisol content validation
content files: categories=2, products=7, services=4, projects=37, certificates=11
asset references checked: 148 (missing 0)
sensitive source values checked: 21
note: static mirror files: 347 | {"css":20,"documents":3,"js":10,"media":313,"ОПРОСНЫЙ ЛИСТ ДЛЯ ТЕРМОЧЕХЛОВ SAFEISOL ГИБКАЯ ВСТАВКА.docx":1}
note: static SHA-256 comparisons: 347/347
RESULT: PASS (2025 checks, 0 errors)
```

Backend tests (exit 0):

```text
72 passed, 1 warning in 5.34s
```

API probe (`qa/evidence/api_probe_results.json`), selected lines:

```text
[200] GET /healthz: {"status":"ok"}
[200] GET /api/products/: count=7 keys=['category', 'content', 'description', 'id', 'keywords', 'slug', 'title', 'url'] first_url=/product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/ all_urls_ok=True
[404] GET /admin/ (must not exist)
[200] OpenAPI paths: ["/api/products/", "/api/send_contacts/", "/api/track/", "/form/", "/healthz"]
[200] OpenAPI securitySchemes (expect none): {}
[200] CORS: GET with Origin: ACAO=None (expect None)
[200] POST /api/send_contacts/ valid (A): {"success":true}
[400] POST /api/send_contacts/ invalid email: {"success":false,"errors":{"email":["Введите корректный адрес электронной почты."]}}
[200] POST /form/ alias valid (B): {"success":true}
[429] POST /api/send_contacts/ over limit (E): Retry-After=3600
[200] POST /api/track/ valid with cookies: {"success":true}
[400] POST /api/track/ unknown event_type: {"success":false,"message":"Неизвестный event_type: definitely_not_real"}
[200] Tracker rate limit ... total_allowed=120, first_rejected status=429
[200] SQLite contact_requests: count=4 names=['QA Probe A', 'QA Probe B', 'QA Probe C', 'QA Probe D'] statuses=['pending', 'pending', 'pending', 'pending']
[200] SQLite tracker_events: count=116 first={event_type:page_view,url:/catalog/,visitor_id:qa-visitor-123,session_id:qa-session-456,metadata:{"source": "qa", "n": 7},ip:127.0.0.1,ua:QA-Probe/1.0,product:qa-product,category:1}
```

Static generation (exit 0): `Prerendered 44 routes`, `html=23 payload=21 sum=44`.

Preview HTTP probe (`qa/evidence/preview_probe_results.json`): all 20 pages 200; `/about` etc. 301; `/category/sistemy-asu-tp/` 301 to product; unknown URL 404 styled; `/sitemap.xml` 20 locs; `/robots.txt` and `/llms.txt` 200; `/api/products/` 7 items through proxy; `/form/` 200.

Browser suite (`qa/evidence/browser_results.json`, `qa/evidence/browser-run.log`): `RESULT: PASS checks=67 failed=0`.

Asset HEAD check (`qa/evidence/asset_head_results.json`): `files_checked=434`, `non_200_count=0`, `content_refs_checked=129 missing=0`, `font_missing=0`.

SEO parity (`qa/evidence/seo_parity_results.json`): `SEO fields compared: 185 across 12 representative pages`; `mismatches: 0`; `unexpected legacy-absent fields: 0`.

JSON-LD type check (`qa/evidence/jsonld_types_results.json`): `all_legacy_jsonld_types_present=True`; extra `BreadcrumbList` on 10 pages.

Sitemap/canonical check: `sitemap_urls=20 expected=20 missing=[] extra=[]`; `canonical_mismatch=[]`; `html_with_admin_path=[]`.

Alembic: `alembic_check_exit=0` / `No new upgrade operations detected.`

Compose: `config_exit=0`, services `redis, db, api, worker, frontend, mailpit`; `docker info` failed (daemon unavailable).
