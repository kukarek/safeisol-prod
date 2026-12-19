# Safeisol migration — Round 2 QA addendum

**Role:** qa-reviewer
**Date/time:** 2026-12-19, ~19:41–19:56 Europe/Moscow; post-fix re-verification ~20:00–20:05.
**Scope:** owner's local-review follow-up fixes (spacing, About↔Certificates scroll/CSS, product tabs, duplicate lead, general rate limit) plus smoke and integration checks.
**Verdict: PASS (post-fix)** — the original round-2 failure (cold-load layout shift on `/about/certificates/`) is fixed and independently re-verified; all owner-listed checks and regression smoke pass. The original pre-fix context is retained in section 3; post-fix evidence is in section 6. No application code was edited by QA.
**Post-fix re-verification (2026-12-19 ~20:00–20:05):** The Lead's CSS fix is live on `:8080`; cold-load CLS is now 0 in 5/5, blocked images keep their full reserved boxes, and layout/nav/routes/e2e smoke all pass. See section 6.

---

## 1. Environment and commands

- Windows/PowerShell; Node `v26.12.1`, npm `12.0.2`, backend venv Python `3.13.3`; system Chrome via Playwright (`channel="chrome"`, headless) plus bundled Chromium where noted. Browser profiles were created under `%TEMP%` only.
- Owner's Docker stack remained running on `127.0.0.1:8080` (site), `8100` (API), `8025` (Mailpit). QA did not stop/restart/reset it. Port `8000` (unrelated CoreERP) was untouched.
- Isolated test stack (started and stopped by QA):
  - API A `:8200` — temp SQLite `dupe.db`, `CONTACT_RATE_LIMIT=100`, `CELERY_BROKER_URL=memory://` (duplicate contract + modal duplicate UI); preview `:3100` → `8200`.
  - API B `:8201` — temp SQLite `rate.db`, `CONTACT_RATE_LIMIT=5` (rate limit + modal 429 UI); preview `:3101` → `8201`.
  - API C `:8202` — temp SQLite `notify.db`, `CELERY_TASK_ALWAYS_EAGER=true`, broker `redis://127.0.0.1:6399/0` (eager local execution), SMTP → temporary Mailpit container on `127.0.0.1:1026`/`8026` (no production SMTP).
  - Each temp DB was created with `alembic upgrade head` from `backend/`. Temporary Mailpit was `axllent/mailpit:v1.35.1` under a `qa-r2-...` name.
- Key commands (all from repo root unless noted):

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -q                 # 88 passed, 1 warning
cd frontend; $env:API_ORIGIN='http://127.0.0.1:9'; npm run test:e2e  # 5/5 (APIs mocked in this suite)
python qa/evidence/r2_dup_contract.py
python qa/evidence/r2_rate_limit.py
python qa/evidence/r2_notify.py
python qa/evidence/r2_modal_browser.py
python qa/evidence/r2_layout_browser.py
python qa/evidence/r2_nav_check.py
python qa/evidence/r2_route_smoke.py
python qa/evidence/r2_cls_loop.py
python qa/evidence/r2_cls_compare.py
python qa/evidence/r2_screencast_probe.py
python qa/evidence/r2_img_block_probe.py
```

---

## 2. Results vs owner's list

| Owner item | Result | Evidence |
|---|---|---|
| Category/catalog title top spacing (34px at 1366, title top 258; 16px ≤990px); home unaffected | **PASS** | Browser on `:8080`: `/catalog/` and `/category/termochehly/` at 1366×900 both `margin-top=34` and `.products-title` top **258px**; at 390×844 both `margin-top=16`; home first `.products-block` `margin-top=0` at both widths and no `.catalog-grid`. `qa/evidence/r2-layout-browser-results.json` / `r2-layout-browser.log`. |
| About → Certificates jerk / scroll-top bug | **PASS** | At 1366×900, scrolled to `700`, sidebar link `a[href="/about/certificates/"]` visible/sticky; after click `window.scrollY=700` throughout the transition and after; back `700`. 14 transition samples never dropped below 700. | 
| Same CSS bundle / no stylesheet swap or flash | **PASS** | Stylesheet href `/css/pages/about.css?v=20261219b` unchanged across both directions; MutationObserver recorded no link swap; no new stylesheet/document request; CSS link DOM identity kept. | 
| Certificate images have width/height | **PASS** | 11/11 certificate `<img>` elements have numeric width/height matching natural dimensions (e.g. `899×1280`, `1390×1920`); all load. |
| No obvious layout shift on certificates | **PASS (post-fix; originally FAIL)** | Pre-fix: system Chrome cold loads had CLS `0.5396` in 4/5 runs, with a painted intermediate frame and collapsed image boxes when images were blocked. Post-fix (section 6): **CLS `0.0000` in 5/5**; with image requests aborted, boxes stay `301×428`, `scrollHeight=2231`, `h1Top=258`, `mainTop=320` (identical to normal). |
| Product tabs DESCRIPTION/CHARACTERISTICS/DOCUMENTS switch | **PASS** | All **7 products** tested; 6 have CHARACTERISTICS, 3 have DOCUMENTS. At `scrollY=120`, programmatic clicks: exactly one of `#content-desc/#content-feature/#content-docs` visible; exactly one `selected` class on the clicked link, others `navbar-link`; `location.hash=''`; `scrollY` stays 120; expected content present (e.g. Ex: 22 table rows, 1 document). All tab checks pass. |
| Preserve scroll when switching tabs | **PASS** | Scroll stayed 120 for every tab click on every product; no hash. |
| Repeated identical lead shows "Заявка уже отправлена." (409), modal stays open | **PASS** | Isolated API A: exact 409 body `{"success":false,"code":"duplicate","message":"Заявка уже отправлена."}`; no second row. Real modal via preview `:3100`: first submit 200 → alert `Заявка принята!` and modal closes; duplicate submit 409 → alert `Заявка уже отправлена.` and modal remains `display:flex`; DB still one row. |
| Duplicate backend contract (normalization, page_title, alias, window, no duplicate notification) | **PASS** | 14/14 checks: case/whitespace/phone-format normalization → 409; different `page_title` and User-Agent still duplicate; `/form/` duplicate → 409; different email/phone/name allowed → 200; aging first row 25h allows identical lead again → 200; exact body raw match. Eager isolated API C + temp Mailpit: first lead → 1 DB row `sent` + 1 email; duplicate → 409, still 1 row + 1 email (no duplicate notification). |
| General per-IP rate limit 5/hour shared by both endpoints; duplicates count; 6th 429 | **PASS** | Isolated API B sequence: valid A `/api/send_contacts/` 200; valid B `/form/` 200; duplicate A 409; valid C `/form/` 200; valid D `/api/send_contacts/` 200; 6th `/form/` **429** `{"detail":"Слишком много заявок. Попробуйте позже."}` with `Retry-After: 3600`; 7th via the other endpoint also 429. Exactly 4 rows created. |
| Modal 429 message + stays open | **PASS** | Real modal on preview `:3101` (exhausted API B): response 429, alert `Слишком много заявок. Попробуйте позже.`, modal remains open, no row added. |
| XFF spoofing cannot bypass (Nginx inspection + probe) | **PASS** | Live `nginx -T` shows `proxy_set_header X-Forwarded-For $remote_addr;` in both API/form locations. Probe through `:8080` with `X-Forwarded-For: 203.0.113.9` stored `ip_address=172.19.0.1` (Docker gateway), not the spoofed value. QA's unique probe row (id 678, `/__qa_r2_xff__/`) was deleted; count restored. |
| Existing routes / stack healthy / no new console-page errors on tested pages | **PASS** | Browser smoke of all 20 sitemap routes in Chrome: all 200, header+footer present, 0 console errors and 0 pageerrors; Docker API `/healthz` 200, `/api/products/` via Nginx 200 ×7, Mailpit 200. `docker compose ps`: api/db/redis/mailpit healthy, frontend/worker up. `r2-route-smoke-results.json`. |
| Backend suite 88 / frontend e2e 5-of-5 | **PASS** | `88 passed, 1 warning in 7.66s`; frontend e2e `5/5` both pre-fix (`r2-frontend-e2e.log`) and post-fix (`r2-frontend-e2e-postfix.log`). Backend tests were not repeated in the post-fix CSS-only round. |

---

## 3. Original round-2 FAIL finding (fixed) — cold-load layout shift on /about/certificates/

This was the one unresolved finding and the reason the original round verdict was **FAIL**. It is now **fixed and re-verified** (section 6); the pre-fix evidence is preserved below for context.

**Pre-fix reproduction (the current image no longer reproduces this; see section 6)**
1. Open the running stack page `http://127.0.0.1:8080/about/certificates/` in system Chrome with a fresh profile (cold cache).
2. Observe the initial paint: the page shows the header/nav/sidebar/title but no certificate images, with the footer sitting at the bottom of the viewport, then jumps to the final full page.
3. Run:
   - `python qa/evidence/r2_cls_loop.py` — 5 cold runs: CLS `0.5396` in 4 runs, 0 in 1; shift sources `.container`, `.footer`, `h1`.
   - `python qa/evidence/r2_cls_compare.py` — `/about/` CLS **0** in 3/3; `/about/certificates/` CLS `0.5396` in 2/2.
   - `python qa/evidence/r2_screencast_probe.py` — CDP screencast frames at 0ms, ~605ms, ~785ms. Frame 001 (605ms) is the painted intermediate state with all certificate images/header art missing and the footer visible; frame 002 (785ms) is final. Frames: `qa/screenshots/r2-screencast/frame-000.png`, `frame-001.png`, `frame-002.png`.
   - `python qa/evidence/r2_img_block_probe.py` — blocking `/static/main/media/certificates/**` leaves image boxes at ~21×30px and `scrollHeight=900` (normal: image boxes 301×428px, `scrollHeight=2231`).
4. Pre-fix evidence preserved: `qa/evidence/r2-cls-loop-pre-fix-results.json`, `r2-cls-loop-pre-fix.log`, `r2-cls-probe.log`, `r2-cls-compare.log`, `r2-screencast.log`, `r2-img-block-pre-fix.log`; screenshot `qa/screenshots/r2-cert-images-blocked-pre-fix.png` (current post-fix artifacts: `r2-cls-loop-results.json`, `r2-cls-loop-postfix.log`, `r2-img-block-postfix.log`, `qa/screenshots/r2-cert-images-blocked.png`).

**What passes vs what fails**
- The images do have correct intrinsic width/height attributes and load with matching natural dimensions.
- The **layout was not reserved** before the images loaded in the pre-fix build: blocked images collapsed the certificate grid, and the normal cold load shifted by a large amount. The fix implemented by the Lead addresses exactly this (section 6).
- The shift is not merely pre-first-paint: the CDP screencast contains an actual painted intermediate frame. The About page has zero CLS, so this is certificates-specific.
- Note: bundled Chromium measured 0 CLS in one probe; system Chrome measured the failure consistently. The frontend e2e uses system Chrome but does not measure CLS; its About↔Certificates test only checks scroll/CSS after SPA navigation. The cold-load direct navigation is the failing case.
- **Original impact (now fixed):** visible flash/jump on direct load / reload of `/about/certificates/`; the owner's explicit "no obvious layout shift" check was not satisfied. The SPA navigation scroll/CSS fixes were already correct and pass.

---

## 4. Data preservation and cleanup

- Owner's Docker stack data at QA start: **2 leads, 565 tracker events**. At QA end: **2 leads, 651 tracker events**. The 86-event growth came from two separate visitor IDs, not from QA's browser runs: visitor `bd35be4023d5fe391dea80526e8ea924` (1 event, 16:47:01 UTC) and visitor `4990f57b318c120e2677130dbfabc80d` (85 events, 16:49:37–16:50:49 UTC), likely the Lead's/owner's concurrent verification. QA did not create or delete those rows.
- Post-fix re-check: the owner's DB was **2 leads / 651 tracker events before and after** the CSS-fix verification; no owner writes were made. No temporary API/preview servers were needed for the post-fix round (only temp Chrome profiles; the e2e preview auto-stopped).
- QA's only direct write to the owner's DB was the XFF probe row (URL `/__qa_r2_xff__/`, stored `ip_address=172.19.0.1`); it was deleted by URL/ID (id 678). Count moved 652 → 651, restoring the pre-probe total. The probe's Cookie header was not captured by `Invoke-WebRequest`, so the row had empty `visitor_id`; it was found by its unique URL.
- All duplicate/rate-limit/modal/notification tests wrote only to temp SQLite (API A/B/C) and the temporary Mailpit; no owner lead or email was added. Browser runs against `:8080` intercepted `**/api/track/**`; an isolated pattern test confirmed zero writes. (I also captured one intermediate single-run CLS failure in the layout script before moving CLS to dedicated loops; no data impact.)
- Temporary services stopped: previews `:3100/:3101`, isolated APIs `:8200/:8201/:8202`, temporary Mailpit container (ports `1026/:8026`). Verified **0 listeners** on all of those ports. Owner's `8080/:8100/:8025` listeners remain; port `8000` (CoreERP) untouched. No leftover QA processes. The owner's Docker stack was not stopped/restarted/reset.
- Files created/updated by QA (only `qa/**`): `qa/qa-round2-addendum.md`; `qa/evidence/r2_*.py`, `r2-*.log`, `r2-*.json`, `r2-xff-probe.txt`, `r2-intercept-check.txt`; `qa/screenshots/r2-*.png` and `qa/screenshots/r2-screencast/*`. No application code/content/deploy/root files were edited. `git diff --cached` is empty; no commit/push/deploy.

---

## 5. Test gaps / limitations

- The original layout-shift failure was measured in **headless system Chrome**; bundled Chromium gave 0 in one probe. Post-fix, 5/5 cold system-Chrome runs gave CLS 0; no headed-browser or real-device check was done. The pre-fix evidence includes CDP screencast frames and the blocked-image collapse.
- No 24h real wait for duplicate window expiry: QA aged the first row's `created_at` in the isolated SQLite DB to 25h ago and retried (allowed); production PostgreSQL behavior was not re-run.
- Duplicate/rate-limit behavior on the owner PostgreSQL stack was not re-tested (owner DB was preserved); isolated SQLite covers the API code path, and the backend suite's PostgreSQL migration tests passed as part of 88.
- The e2e suite uses mocked API routes; QA's isolated backends provide the real-API coverage for duplicate/rate-limit/email, and the modal was exercised against real isolated APIs.
- Product tabs were clicked programmatically (as requested for scroll-stability testing), not via a physical mouse; the code's @click.prevent path was exercised. All 7 products were checked, including the ASUTP product (description only).
- QA made no application-code edits in either round. The Lead supplied the post-fix CSS; QA re-verified it against the rebuilt Docker frontend.

---

---

## 6. Post-fix re-verification (2026-12-19, ~20:00–20:05)

**Updated verdict: PASS.** The Lead's CSS fix is live on `:8080` and the previously failing cold-load layout shift is gone.

- **Fix in source and live artifact:** `frontend/assets/css/nuxt.css` now sets `.content .main { width: 100% }`, `.main > .about-content { min-width: 0 }`, `.about-content .certificates-content { grid-template-columns: repeat(3, minmax(0, 1fr)) }`, and `.about-content .certificates-content img { width: 100%; height: auto; display: block }`; certificate `width`/`height` attributes remain. The live `:8080` certificate HTML contains the same inline rules (including `minmax(0,1fr)`, `.content .main`, `min-width:0`); the frontend container was recreated 2026-12-19 19:59 local (image built 16:59:48 UTC). Host `.output` also contains the fix, so the frontend e2e ran against current assets.
- **Cold-load CLS:** `python qa/evidence/r2_cls_loop.py` (system Chrome, fresh profile per run, cold cache) -> **CLS 0.0000 in 5/5 runs**, no layout-shift entries. Post-fix results: `qa/evidence/r2-cls-loop-results.json`, `r2-cls-loop-postfix.log`.
- **Blocked-image reservation:** `python qa/evidence/r2_img_block_probe.py` -> normal and certificate-images-aborted runs are identical: `scrollHeight=2231`, `h1Top=258`, `mainTop=320`, `footerTop=2182`; image boxes stay `301×428` (first images) even with image requests aborted. Pre-fix they collapsed to ~`21×30` with `scrollHeight=900`. Post-fix log `r2-img-block-postfix.log`; screenshot `qa/screenshots/r2-cert-images-blocked.png`.
- **Regression smoke (rebuilt stack):** layout script **44/44 PASS** (spacing 34px/title 258px and 16px; all 7 product tab sets; About↔Certificates scroll 700 preserved with unchanged `/css/pages/about.css?v=20261219b`; header/breadcrumb scroll to top; certificate dimensions); nav script **3/3 PASS**; all-routes smoke **5/5 PASS** (20/20 routes 200, header/footer, 0 console/page errors; API health/products/Mailpit healthy); frontend e2e **5/5 PASS** (`r2-frontend-e2e-postfix.log`). No new console or page errors.
- **Owner data and cleanup:** owner DB `2 leads / 651 tracker events` before and after; no owner writes. No temporary API/preview servers were started for this post-fix round (only temp Chrome profiles; the e2e preview auto-stopped). Isolated ports `3100/3101/8200–8202/1026/8026` remain 0 listeners; owner's `8080/8100/8025` remain up; `8000` untouched. QA did not edit application code; the CSS fix was supplied by the Lead.
- **Pre-fix evidence preserved:** `r2-cls-loop-pre-fix-results.json`, `r2-cls-loop-pre-fix.log`, `r2-cls-compare.log`, `r2-cls-probe.log`, `r2-screencast.log` and `qa/screenshots/r2-screencast/frame-001.png`/`frame-002.png`, `r2-img-block-pre-fix.log`, `qa/screenshots/r2-cert-images-blocked-pre-fix.png`. The post-fix run overwrote `r2-cls-loop-results.json` (now post-fix) and `r2-cert-images-blocked.png` (now post-fix); `r2-cls-loop.log` remains the pre-fix log, and the post-fix log is `r2-cls-loop-postfix.log`. The pre-fix copies above remain.


*Prepared by qa-reviewer. The original round-2 finding (section 3) is fixed and independently re-verified (section 6); updated verdict **PASS**. All other owner-listed fixes and smoke checks passed. No application code was edited by QA.*
