# Safeisol migration — QA addendum (fix-round re-verification)

**Role:** qa-reviewer
**Date/time:** 2026-12-19, ~18:41–18:47 Europe/Moscow
**Parent report:** [qa-report.md](qa-report.md) (verdict at that time: CONCERNS)
**Updated verdict: PASS** — no blockers remain for the owner's local review. The two Major documentation issues and the OG-image issue from the original report are fixed and verified; the Docker stack was built, run and exercised; the Nginx redirect defect found during this re-verification was fixed and retested successfully.

Scope of this addendum: re-verification of the fixes listed by the Lead, the now-running Docker stack (8080 site, 8100 API, 8025 Mailpit), and the related docs. No product code was edited; QA wrote only `qa/**`. The Lead's Docker stack was inspected via loopback only and was **not stopped or restarted** by QA. Port 8000 (unrelated CoreERP) was untouched. No real email was sent.

---

## 1. Fixes confirmed

### 1.1 Backend dependency / worker (packaging)
- `backend/requirements.txt` now contains `packaging==26.4` (with the kombu Redis transport explanation).
- Running worker image: `packaging 26.4` and `kombu 5.7.0` installed. Worker runs `celery -A app.worker worker --loglevel=INFO --concurrency=2`; `docker top` shows the main process plus **2** worker children.
- Worker healthcheck inheritance disabled: `docker inspect` reports `worker health=no-healthcheck` (API is `healthy`).
- Worker logs for the current container contain no `Traceback`/`ERROR`/`ModuleNotFoundError`. The earlier missing-packaging failure is resolved.
- **Email delivery verified:** `contact_requests` contains 3 rows, all `status=sent` with empty `error_message` ("Docker Compose Lead", "Docker Alias", "Docker Final Lead"). Mailpit reports `total=3`, all subject `Новая заявка!`, from `site@safeisol.local` to `owner@safeisol.local`. No further lead was submitted by QA.

### 1.2 Docs fixes inspected
- `backend/README.md`: local run now uses `--port 8100` / `http://127.0.0.1:8100`, with the explicit note that host 8000 is occupied and that 8000 is the container-internal port. The Docker example now maps `-p 8100:8000`. `docker run ... -p 8000:8000` is gone.
- `docs/migration-architecture.md` line 105: local dev proxy is `http://127.0.0.1:8100`; production Nginx upstream remains `api:8000`.
- `docs/local-verification.md`: footer-link instruction corrected ("footer navigation is hidden ... test from the catalog page category link or by opening the URL directly"); Docker Option B now says the stack was built/exercised locally; the harmless `gzut` warning is documented; Mailpit/loopback ports are documented.
- `frontend/README.md`: now references `../deploy/nginx/default.conf` and `../docker-compose.local.yml` as the actual Nginx/compose wiring.
- `README.md`: Docker alternative is marked verified locally with 127.0.0.1 ports; no stale "Docker daemon unavailable / not executed" wording remains in owner docs.
- `nginx` source and live container config now contain `absolute_redirect off;` (`deploy/nginx/default.conf` line 19). `nginx -t` inside the frontend container: `syntax is ok` / `test is successful`.

### 1.3 OG image asset
- `frontend/public/static/logo.webp` exists (28,976 bytes) and is present in the Docker image.
- Through the stack, `/static/logo.webp` returns **200**, same bytes/SHA-256 as `/static/main/media/logo.webp` (both 28,976 B; SHA-256 prefix `40a03aa54a13b12c`).
- `/catalog/` and `/about/` still emit the legacy `og:image` URL `https://safeisol.ru/static/logo.webp`, and its local path now resolves. (The old QA minor is closed.)

### 1.4 Compose / Nginx hardening
- `docker compose -f docker-compose.local.yml ps`: 6 containers up; `api`, `db`, `redis`, `mailpit` healthy; `worker`/`frontend` running. Images built: API/worker `8a11076e1c14` (207 MB), frontend `58899d042ba7` (168 MB, rebuilt with `absolute_redirect off`).
- Published ports are bound to loopback: `127.0.0.1:8080->80/tcp`, `127.0.0.1:8100->8000/tcp`, `127.0.0.1:8025->8025/tcp`. DB/Redis are not published.
- `docker compose config` exit 0.
- Response headers verified: pages, `/static/...` and `/_nuxt/...` return `X-Content-Type-Options: nosniff` and `Referrer-Policy: strict-origin-when-cross-origin`; `/_nuxt/` returns `Cache-Control: public, max-age=31536000, immutable`; `/static/` returns `max-age=2592000`.
- Worker runs as UID 10001 with `--concurrency=2`; inherited API healthcheck disabled as intended.

### 1.5 Redirect defect found and fixed during this re-verification
On the first rebuilt stack, Nginx emitted **absolute** Locations without the published port, e.g. `Location: http://127.0.0.1/about/` and `Location: http://127.0.0.1/product/...`. Port 80 has no listener and the documented direct-URL test failed with `net::ERR_CONNECTION_REFUSED`. The Lead added `absolute_redirect off;`. After the frontend image was rebuilt/recreated (QA's final test against image `58899d042ba7`):

| Request | Status | Location | Follow |
|---|---|---|---|
| `/about` | 301 | `/about/` | 200 at `http://127.0.0.1:8080/about/` |
| `/catalog` | 301 | `/catalog/` | 200 at `http://127.0.0.1:8080/catalog/` |
| `/category/sistemy-asu-tp/` | 301 | `/product/avtomatizirovannye-sistemy-upravleniya-tehnologicheskimi-processami-i-zashity/` | 200 at `http://127.0.0.1:8080/product/.../` |
| `/category/sistemy-asu-tp` | 301 | same relative product Location | 200 at same product URL |

The browser direct navigation now follows the 301 within `:8080` and lands on the ASUTP product. QA's earlier "old container" redirect results are superseded. Client-side catalog-category navigation also still works without a document request.

---

## 2. Runtime re-verification results (Docker stack)

- **All 20 sitemap pages** return 200 with matching canonicals; `/sitemap.xml` has 20 URLs and no single-product category/404.
- Home 200, Yandex verification meta present, **no site counter 111835805** in HTML/scripts; site Metrika off. (The Contacts Yandex-Maps iframe still loads Yandex's own Metrika counters 3 / 44120344 — unchanged legacy third-party behavior, not the site counter.)
- Unknown URL → HTTP **404**, styled `404_mess` page, title `Страница не найдена`. `/404.html` and `/404/` serve 200. `/404` redirects to `/404/` with a relative 301.
- API through Nginx: `GET /api/products/` → 200 with 7 products, no `Access-Control-Allow-Origin`; valid `POST /api/track/` → 200; unknown event type → 400. Direct `8100`: `/healthz` 200, `/api/products/` 200 ×7, `/admin/` 404, no CORS header, `/docs` 200.
- **Browser smoke (Playwright, new frontend image): 11/11 checks PASS** — home title/header/footer/no site Metrika; SPA nav home→catalog without reload (marker + header DOM identity, title, active nav); search returns 5 products and navigates client-side; catalog single-product category link → product client-side; direct `/category/sistemy-asu-tp/` browser follow → product at `:8080`; direct `/about` follow → 200; styled 404. No console/page errors. Screenshots: `qa/screenshots/13-docker-home.png`, `14-docker-catalog.png`, `15-docker-direct-redirect.png` (product after follow), `16-docker-404.png`.
- **Contact endpoint test-state note (not a code defect):** QA's final re-run of the invalid-contact checks returned **429** on both `/api/send_contacts/` and `/form/`. The shared in-memory limiter (5/hour per IP) had already been exhausted by the Lead's 3 valid submissions plus QA's earlier invalid checks (which returned 400 before exhaustion). The 429 itself confirms the limiter works through Nginx; the earlier run verified the 400 JSON shape for invalid payloads through this stack, and the pre-Docker API probe verified it again. **Operational follow-up for the owner's form test:** the running API's limiter is currently exhausted; restart the API container (limiters are in-memory; DB persists) or wait for the hour window before testing a lead submission from 127.0.0.1.
- Lead count/state: still **3 leads, all sent**, **3 Mailpit messages**. QA added no lead. QA added **2 tracker rows** (`visitor_id=qa-docker-reverify`, ids 3 and 4) via its two valid tracker verification POSTs; no other DB changes.
- `docker compose config` still prints the harmless `"gzut" variable is not set` warning (documented in `docs/local-verification.md`).

---

## 3. Remaining non-blocking observations

1. **Third-party map analytics:** the Contacts page embed still loads Yandex Maps' own Metrika counters (3 and 44120344). The site counter 111835805 is not loaded in the local/default build. Legacy behavior; no change in this round.
2. **Generated files not gitignored:** `frontend/public/css/pages/*`, `frontend/public/sitemap.xml`, `robots.txt`, `llms.txt` remain unignored and regenerated on prebuild. Decide whether to commit or ignore. (All true build outputs/caches remain ignored.)
3. **Legacy tracker quirk:** `product_view` still fires on any page with `.section-title` (about/certificates/projects/services), matching legacy `tracker.js`.
4. **404 address bar (additional observation):** the initial HTTP status for an unknown URL is 404 and the styled page renders, but after Nuxt hydration the browser address bar settles on `/404` (the QA smoke recorded final URL `http://127.0.0.1:8080/404`); `/404/` itself returns 200. This is not caused by the redirect fix; note it if address preservation matters for the owner review.
5. **Deployment hardening (not a local-review blocker):** the API trusts the first `X-Forwarded-For` when `TRUST_PROXY=true`, while Nginx uses `proxy_add_x_forwarded_for` (which preserves a client-supplied prefix). Consider sanitizing XFF at the edge before production. Compose now loopback-binds the API locally.
6. **Mailpit is now pinned** to `axllent/mailpit:v1.35.1` in `docker-compose.local.yml` (source/config verified; `docker compose config` resolves the pinned tag). The running Mailpit container was not recreated at QA's last check and still reports `axllent/mailpit:latest` (healthy, 3 messages); the pin takes effect on the next `docker compose up`/recreate. No product behavior change. `/form` without a trailing slash is still not proxied by Nginx (the public contract uses `/form/` and preview accepts both).

---

## 4. Updated verdict

**PASS** for the owner's local review. No blocker or major issue remains from the original QA report or from this fix round:
- Both Major documentation fixes verified.
- OG image alias verified (200, byte-identical to the media file).
- `packaging==26.4` verified in requirements and the live worker; worker starts with Redis and delivered all 3 leads (DB `sent`, Mailpit 3 messages).
- Compose loopback bindings, worker concurrency 2, disabled worker healthcheck, Nginx headers, nginx -t, and images built all verified.
- The Nginx `absolute_redirect` defect discovered in the Docker stack is fixed (relative Locations) and re-tested over HTTP and in a browser.
- The original report's Docker "not executed" limitations are **superseded** by the Lead's build/runtime verification and QA's re-verification above.

Only operational note: reset the exhausted in-memory contact limiter (restart the API container or wait for the one-hour window) before testing the lead form from 127.0.0.1.

---

## 5. Addendum evidence

- `qa/evidence/docker_reverify.py` / `docker-reverify.log` / `docker_reverify_results.json` — 28/30 checks pass; the 2 non-passes are the expected 429 contact responses described above.
- `qa/evidence/docker_browser_smoke.py` / `docker-browser-smoke.log` / `docker_browser_smoke_results.json` — 11/11 checks pass; screenshots 13–16.
- `qa/evidence/docker-stack-state.txt` — final compose ps, images, `nginx -T` (`absolute_redirect off`), `nginx -t`, relative redirect headers, curl follow results, worker/DB/Mailpit state, ports.
- ```text
  compose ps: api healthy, db healthy, redis healthy, mailpit healthy, worker Up (no healthcheck), frontend Up
  images: safeisol-local-api 8a11076e1c14 (207MB), safeisol-local-frontend 58899d042ba7 (168MB)
  worker: packaging 26.4 / kombu 5.7.0; --concurrency=2; worker health=no-healthcheck
  contacts: 3 sent (error_message empty)
  mailpit: total=3, subject "Новая заявка!"
  redirects: /about -> 301 /about/; /catalog -> 301 /catalog/; /category/sistemy-asu-tp/ -> 301 /product/.../; follow -> 200 at :8080
  ports: 8080/8100/8025 = Docker loopback listeners; 8000 = untouched CoreERP; 3000 = none
  ```

Scope: QA wrote only `qa/**` (this addendum, updates to QA scripts/results and Docker screenshots). No product code/content/docs changed by QA. The Lead's Docker stack remains running; QA started no servers and did not touch port 8000.
