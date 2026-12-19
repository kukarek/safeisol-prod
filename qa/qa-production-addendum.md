# Safeisol production cutover — QA addendum

**Role:** qa-reviewer
**Date/time:** 2026-12-19, ~21:13–21:50 Europe/Moscow (production cutover at 18:10 UTC; post-fix checks after the hydration redeploy)
**Scope:** Public, read-only post-deployment verification of `https://safeisol.ru` (Nuxt 3 + FastAPI). No SSH; no production server, API, or DB writes; no form submissions. HTTP checks use GET/HEAD only. Browser checks use headless system Chrome with fresh profiles under `%TEMP%`; **all non-safeisol.ru requests were intercepted and fulfilled locally** (Metrika/ads never left the browser), and every `/api/track/` request was fulfilled locally with 200. Production HTML was inspected read-only.

**Verdict: PASS** — all requested production checks pass after two production-only issues were found and fixed during verification: the `www` certificate hostname mismatch (certificate expanded) and the Vue hydration mismatch (Metrika `<noscript>` moved outside the Vue root via `useHead` `tagPosition: 'bodyClose'`). Post-fix verification found **zero** hydration errors, zero page/console errors, zero failed requests, and no route/functional regression. No unresolved findings.

---

## 1. Resolved during verification: www certificate

The first check found that the pre-existing certificate SAN covered only `safeisol.ru`, causing verification to fail for `www.safeisol.ru`. The Lead expanded the certificate (including `www.safeisol.ru`) and reloaded the frontend Nginx. Re-check (current probe, after the fix redeploy):

- TLS verification for `www.safeisol.ru` succeeds; SAN is `('DNS', 'safeisol.ru'), ('DNS', 'www.safeisol.ru')`; notAfter `2027-03-19 17:20:03 UTC`; ALPN `h2`.
- `https://www.safeisol.ru/` → **301** `https://safeisol.ru/`; following redirects reaches the apex with **200**.
- `http://safeisol.ru/` → **301** `https://safeisol.ru/`; `http://www.safeisol.ru/` → **301** `https://safeisol.ru/`.
- The current full HTTP/TLS probe is **55/55 PASS**. The earlier mismatch is therefore **not** an unresolved finding.

---

## 2. Original production-only finding (fixed): hydration mismatch console errors

**Status: fixed and re-verified.** Pre-fix context is retained here; post-fix evidence follows.

### Pre-fix failure (historical)

In the initial production browser run, every full page load logged Vue console errors:

```text
Hydration completed but contains mismatches.
```

- The pre-fix browser run recorded **10 such console errors** across 10 full page loads (home, 7 product pages, about, mobile service); `page_errors = 0`. The pre-fix evidence is preserved as `qa/evidence/prod-browser-pre-fix-results.json` and `prod-browser-pre-fix.log`.
- A focused pre-fix home-page probe recorded **1 console error** per load. It persisted in a client-side diagnostic with `metrikaEnabled` false, `window.ym` undefined, no third-party requests, and the Metrika `<noscript>` removed (pre-fix `prod-hydration-pre-fix.log`).
- Pre-fix local host `frontend/.output` control: **0 console errors in 3/3 runs**; pre-fix production: reproducible. This established a production-build-only mismatch.

**Lead's fix:** the Metrika `<noscript>` pixel lived inside the Vue layout root. With scripting enabled, browsers parse `<noscript>` content as text while Vue expected a `div`, causing a hydration mismatch only when Metrika was enabled in production. `frontend/layouts/default.vue` no longer renders the noscript in its template; it registers it via `useHead` with `tagPosition: 'bodyClose'` (verified in the current source), so Unhead renders it at the end of `<body>` outside `#__nuxt`. The Lead reports the new frontend image is `safeisol-frontend:2026-12-19b`; the remote image tag is not independently inspectable without SSH, but the fixed public behavior was verified.

### Post-fix verification

- **Browser checks:** `python qa/evidence/prod_browser_checks.py` → **7/7 functional checks PASS**; **0 console errors**, **0 page errors**, **0 failed requests**; all 7 products/16 tab clicks, About↔Certificates scroll 700 preserved with stable CSS, mobile fixed CTA + phone with inline CTA hidden. Evidence: `qa/evidence/prod-browser-results.json`, `prod-browser.log`.
- **Hydration probe:** `python qa/evidence/prod_hydration_probe.py` → baseline, `noscript_removed` and `both_removed` variants all **0 console errors**; baseline still has `metrikaEnabled: true` and `noscript_count: 1`. Evidence: `qa/evidence/prod-hydration.log`.
- **Noscript placement:** `python qa/evidence/prod_noscript_probe.py` → on all 7 key pages (home, catalog, about, certificates, services, product, service detail): **status 200, exactly one `<noscript>`, parent BODY, zero inside `#__nuxt`, zero console errors, zero page errors**. Evidence: `qa/evidence/prod-noscript-results.json`, `prod-noscript.log`.
- **No manifest error:** no `[nuxt] Error fetching app manifest` (or any other console error) occurred in the post-fix browser run.
- **No regression:** current HTTP/TLS probe **55/55 PASS**; production certificate cold-load CLS **0.0000 in 5/5 runs**; 20/20 sitemap URLs still 200; product tabs, About↔Certificates, mobile CTA, API and 404/redirect checks all pass. Evidence: `qa/evidence/prod-http-results.json`, `prod-cls-loop-results.json`.

No unresolved hydration issue remains.

---

## 3. Passing checks (post-fix)

| Area | Result | Evidence |
|---|---|---|
| Root HTTPS | **PASS** | `https://safeisol.ru/` 200 over HTTP/2; expected Nuxt title; `id="__nuxt"` and `/_nuxt/` present; no legacy Django template markers. |
| All 20 sitemap URLs | **PASS** | 20/20 return 200, new Nuxt build, canonical `https://safeisol.ru` + path, no legacy markers; sitemap contains exactly the 20 expected URLs and excludes admin/404 and the single-product category. |
| Redirects / 404s | **PASS** | `/admin/` and `/admin` 404; unknown URL 404 (new Nuxt 404 page); `/about`, `/catalog`, `/product/<slug>` without slash → 301 to trailing slash; `/category/sistemy-asu-tp/` (and without slash) → 301 to the product with 200 final. |
| Sitemap / robots / llms | **PASS** | `/sitemap.xml` 200 (20 locs), `/robots.txt` 200 and names the production sitemap, `/llms.txt` 200. |
| API via site | **PASS** | `GET /api/products/` 200 JSON over HTTP/2, 7 products, legacy fields present, no wildcard CORS. `/healthz` 404 HTML and `/api/healthz` 404 JSON (not exposed). |
| TLS / HTTP/2 | **PASS** | Apex and www certificates verify; SAN covers both; TLS 1.3 with ALPN `h2`; apex and API served over HTTP/2. No cert warnings in verified requests. |
| Security headers | **PASS** | HSTS `max-age=31536000; includeSubDomains`; `X-Content-Type-Options: nosniff`; `Referrer-Policy: strict-origin-when-cross-origin`; `X-XSS-Protection`; `X-Permitted-Cross-Domain-Policies`; `Server: nginx` (version hidden). |
| Static cache headers | **PASS** | `/_nuxt/` assets: `public, max-age=31536000, immutable`; `/static/` asset: `max-age=2592000`; both include HSTS and nosniff. |
| New build / Metrika 111835805 | **PASS** | Public HTML is new Nuxt markup and contains the Metrika counter id 111835805. In the post-fix browser run, 10 `mc.yandex.ru` requests were fulfilled locally and **no analytics traffic was sent**. |
| Metrika noscript placement | **PASS** | 7/7 key pages: exactly one `<noscript>`, parent `BODY`, zero inside `#__nuxt`; 0 console/page errors. |
| Legacy Django/py not served | **PASS** | All 20 pages are new Nuxt markup with no `csrfmiddlewaretoken`, old `/static/main/js/base.js`, tracker.js, or template markers; `/admin/` 404. |
| No credential exposure | **PASS** | `/.env`, `/backend/.env`, `/docker-compose.prod.yml`, `/content/products.json`, `/.git/config`, `/deploy/nginx/production.conf`, `/docs`, `/openapi.json`, `/api/docs` all return 404; home HTML and 10 referenced JS bundles (295,908 bytes) contain none of the tested backend credential markers. |
| Browser: product tabs | **PASS** | All 7 products; 16 tab clicks; initially exactly one panel visible, selected class correct, one panel after each click, content present, scroll 120 unchanged, no hash. |
| Browser: About ↔ Certificates | **PASS** | Scroll 700 preserved both directions, no jump-to-top samples, CSS href `/css/pages/about.css?v=20261219b` unchanged, no new stylesheet/document request. |
| Browser: mobile service detail | **PASS** | 390×844: fixed `.product-cta.mobile-only-cta` visible (position fixed, viewport bottom), phone `.product-call` visible with `tel:+74994992127`, inline `.service-description > .form-button` computed `display:none`. |
| Browser: no console/page errors | **PASS** | Post-fix: `console_errors: 0`, `page_errors: 0`, `failed_requests: 0` across home, 7 products, about/certificates, and mobile service. |
| Certificate cold-load CLS (optional) | **PASS** | Production `/about/certificates/` cold system Chrome: **CLS 0.0000 in 5/5 runs**; 11 cert images; `h1Top=258`, `mainTop=320`. |
| Analytics protection | **PASS** | 10 `mc.yandex.ru` requests fulfilled locally; 42 `/api/track/` requests fulfilled locally with 200 — no production analytics or lead-track data sent. |

Post-fix browser evidence: `qa/evidence/prod-browser-results.json`, `prod-browser.log`. HTTP evidence: `qa/evidence/prod-http-results.json`, `prod-http.log`. CLS evidence: `prod-cls-loop-results.json`, `prod-cls-loop.log`. Noscript evidence: `prod-noscript-results.json`, `prod-noscript.log`.

---

## 4. Minor observations (non-blocking)

- `/css/pages/home.css?v=20261219b` is served with no explicit `Cache-Control` or `Expires` header; the `_nuxt` and `/static` cache headers are correct. The page CSS bundles are versioned by query string and would benefit from a long-lived cache rule.
- No Content-Security-Policy or X-Frame-Options header is currently emitted; the other production security headers are present.

---

## 5. Method / limitations

- No SSH, no server log inspection, no direct DB access; Lead-side SMTP, worker readiness, migration status and table counts were **not independently verified**.
- No form submissions, invalid-lead requests, or other write-path tests were run on production; the production API was queried only with `GET /api/products/`. All browser `/api/track/` attempts were intercepted, and all analytics/ads requests were fulfilled locally.
- Browser checks used headless system Chrome; no real mobile device, Safari, or Firefox testing.
- The remote production image tag (`safeisol-frontend:2026-12-19b` per the Lead) is not independently inspectable without SSH; the fixed behavior (noscript outside `#__nuxt`, zero hydration warnings) was verified publicly.
- Local control server was started only for the host-output check (port 3217) and stopped; no temporary production-facing servers or API instances were created. Browser profiles were temp directories under `%TEMP%` and removed.

---

## 6. QA files created/updated

- This report: `qa/qa-production-addendum.md`
- Current evidence: `qa/evidence/prod_http_probe.py`, `prod-http.log`, `prod-http-results.json`; `prod_js_secret_scan.py`, `prod-js-secret-scan.log`; `prod_browser_checks.py`, `prod-browser.log`, `prod-browser-results.json`; `prod_hydration_probe.py`, `prod-hydration.log`; `prod_noscript_probe.py`, `prod-noscript.log`, `prod-noscript-results.json`; `prod_cls_loop.py`, `prod-cls-loop.log`, `prod-cls-loop-results.json`; `prod_metrika_html_probe.py`; `local_hydration_control.py`, `local_control_provenance.py`.
- Preserved pre-fix evidence: `prod-browser-pre-fix-results.json`, `prod-browser-pre-fix.log`, `prod-hydration-pre-fix.log`.
- Screenshots: `qa/screenshots/prod-home.png`, `qa/screenshots/prod-service-mobile.png` (regenerated in the post-fix browser run).
- No application code, production data, or files outside `qa/` were modified by QA; no production SSH or server changes were made.

*Prepared by qa-reviewer. Current verdict: **PASS**. The earlier `www` certificate and hydration-mismatch findings were both fixed and independently re-verified; no unresolved findings remain.*
