# Safeisol migration architecture (implementation spec)

Status: implemented, locally verified and **deployed to production on 2026-12-19**. The legacy Django stack is stopped and retained for rollback; see [production-deployment.md](production-deployment.md).

## Target decision

- **Frontend:** Nuxt 3 (Vue 3) in SSR/static-generation mode. Not a client-only SPA (ssr: false is forbidden).
  Production is generated static HTML + hydrated SPA navigation. No Node.js runtime in production.
- **Backend:** FastAPI API only. No Django, DRF, Django Admin, Django auth, sessions, or Django
  templates in the new stack.
- **Content:** Versioned JSON in the repo under /content. No runtime content editor and no content
  database. Content changes ship by rebuild/redeploy. This is intentional: the old admin was never used.
- **Runtime data:** PostgreSQL for contact requests and tracker events. Celery + Redis for email
  delivery, using an explicit task enqueued by FastAPI (no Django signals).
- **Local verification first.** The migration was implemented and verified locally before the owner-approved production cutover on 2026-12-19.
- **URLs:** all public page URLs and public static URLs remain exactly the same.
- **Design:** port the existing markup and CSS 1:1. Do not redesign, restructure sections, or change
  visible copy. Accessibility and semantic fixes are allowed only if they do not alter appearance.

## Public URL contract (must survive unchanged)

| URL | Page / asset |
|---|---|
| / | Home |
| /catalog/ | Catalog grouped by category |
| /category/<slug>/ | Category page |
| /product/<slug>/ | Product page |
| /about/ | About |
| /about/certificates/ | Certificates |
| /contacts/ | Contacts |
| /delivery/ | Delivery |
| /complete_projects/ | Completed projects (page query ?page=N) |
| /services/ | Services list |
| /services/<slug>/ | Service detail |
| /404.html | 404 |
| /static/main/media/... | Images, fonts, downloads, existing media URLs |
| /static/main/documents/... | Product documents |
| /static/main/css/..., /static/main/js/... | Legacy static URLs preserved for compatibility |
| /sitemap.xml, /robots.txt, /llms.txt | SEO files |
| POST /api/send_contacts/ and /form/ | Lead form |
| POST /api/track/ | Tracker |
| GET /api/products/ | Legacy read-only product API used by the old search |
| /admin/ | Deliberately removed |

Trailing-slash behavior stays the same. The single-product category
/category/sistemy-asu-tp/ must issue a real HTTP 301 to the ASUTP product URL at the server level
(Nginx production, Nitro route rule/preview locally). A client-only redirect is not sufficient.

## Content contract

The content curator writes these files. IDs and the JSON structures mirror the old fixture for
products/services; display order follows the live site where it differs.

    content/categories.json      [{ "id", "title", "slug" }]
    content/products.json        [{ "id", "title", "slug", "category", "keywords", "description", "content" }]
    content/services.json        [{ "id", "name", "slug", "content" }]  // content is legacy array of blocks
    content/projects.json        [{ "id", "name", "image_path" }]
    content/certificates.json    [{ "id", "title" }]

- product.content keeps the legacy keys: images, tables, documents, brief_desc,
  description (and any legacy title), with image/document paths unchanged.
- Image URLs are assembled by the frontend exactly as before:
  /static/main/media/<src> and thumbnails /static/main/media/thumbnails/<src>.
- Documents are /static/main/documents/<src>.
- Certificates are rendered from /static/main/media/certificates/<title>.
- Products are grouped by category id. Product order: live site order; services order: live site order.
- Missing optional keys must be handled by the frontend, not invented.
- All files are UTF-8 JSON with unescaped Cyrillic.

## API contract (FastAPI, prefix /api unless noted)

- GET /api/products/ -> array with fields id,title,url,slug,content,category,keywords,description
  where url is relative /product/<slug>/. Read from /content/products.json; no DB requirement.
- POST /api/send_contacts/ (also alias POST /form/): form, multipart or JSON fields
  name, phone, email, comment, page_title; validate required name/phone/email and email format;
  success {"success": true}; validation failure HTTP 400 with {"success": false, "errors": {...}}.
  Duplicate policy: SHA-256 of normalized name/phone/email/comment (page_title, IP and User-Agent
  excluded) within DUPLICATE_WINDOW_HOURS (default 24, >0); a matching recent lead returns HTTP 409
  with {"success": false, "code": "duplicate", "message": "Заявка уже отправлена."} and is neither
  inserted nor emailed. Shared per-IP limit: 5/hour across both endpoints; it runs before validation
  and dedupe, so duplicate attempts consume quota and an exhausted bucket gets 429 with Retry-After.
  Save first with status pending, then enqueue email task; a broker failure must not lose the saved
  lead and must not fail the user-facing request if avoidable.
- POST /api/track/: JSON event_type,url,metadata,product,category; event types come from the old
  TrackerEvent.EVENT_TYPES; read visitor_id/session_id cookies, IP, User-Agent; return
  {"success": true}; 400 for missing event_type/url or unknown event type; IP rate limit 120/min.
- GET /healthz for local/container health.
- Do not add CORS wildcard. The Nuxt dev server proxies /api and /form; production Nginx proxies
  the same paths. Any optional CORS should be env-gated and off by default.
- Do not implement external geo lookup in the request path. Preserve all tracker fields; geo enrichment
  is out of scope for this migration.

## Runtime and environment

- Backend default local mode: SQLite via DATABASE_URL, SMTP console/disabled, no production creds.
- Production-like mode: PostgreSQL via DATABASE_URL, Celery/Redis from env, SMTP from env. Never read
  the legacy root .env implicitly from the new backend.
- Email env names should be clear (SMTP_HOST/SMTP_PORT/SMTP_USERNAME/SMTP_PASSWORD/SMTP_FROM/LEAD_EMAIL_TO
  or equivalent documented set). Lead recipient equivalent of the old DEFAULT_FOR_EMAIL.
- TRUST_PROXY env controls trusting forwarded IP headers. Off in direct local mode; true behind the site Nginx. The Nginx config overwrites any client-supplied X-Forwarded-For with $remote_addr before proxying; if another trusted L7 proxy is placed in front, configure ngx_http_realip_module and do not trust arbitrary client XFF.
- Alembic migrations must create the new tables cleanly. Tests use SQLite and must not require Postgres,
  Redis, or SMTP.

## Frontend build/runtime contract

- frontend/ is a Nuxt 3 project (Vue 3). Use ssr: true; nuxi generate must produce static routes
  for all page URLs, including all product/category/service slugs from content.
- Build must include /sitemap.xml, /robots.txt, /llms.txt (same content/semantics as before).
- Dev mode proxies /api and /form to http://127.0.0.1:8100 locally (no CORS; host 8000 is occupied by an unrelated service on this machine). Production Nginx uses the internal upstream api:8000.
- Existing CSS must be reused. Global page CSS may be imported globally; preserve the old cascade and
  fix only paths that would break after bundling (e.g. legacy ../media/fonts/...).
- Layout persists header/footer across client-side navigation. Trap and fix: close search popup and
  mobile menu on route change; compute active nav item from the route.
- Tracker: preserve cookies/event payloads; replace one-shot page-load tracker with route-aware tracking
  (page_view on navigation, time_on_page before leaving, scroll depth reset, product/category tabs/images,
  phone/doc/breadcrumb/search events). Do not double-count initial page views.
- Yandex Metrika: keep counter id 111835805 and init options; add hit calls for SPA route changes without
  double counting the initial load. Keep the Yandex verification meta.
- The lead modal is global but should close on navigation; product page questionnaire link must still be
  available where it used to be.
- Keep image paths, img dimensions/loading behavior, and the old lightbox/zoom/carousel behaviors.
- 404 page styled and generated as /404.html for static hosting.

## Scopes / ownership

- Lead (this session): integration, root docs, Nginx/runtime config, acceptance gates, final verification.
- content-curator: content/**, frontend/public/static/**.
- api-engineer: backend/**.
- frontend-engineer: frontend/** except frontend/public/static/**; reads content/** and legacy
  files; must not edit content/** or legacy files.
- qa-reviewer (after first integration): qa/** only; reports, does not patch product code.
- During the migration phase no role modified legacy Django files, git branches, production services, or deployed anything. The owner approved the cutover and the Lead performed it on 2026-12-19.

## Non-goals for this pass

- No deployment, DNS/TLS changes or production DB migration during the implementation phase; the owner-approved production cutover on 2026-12-19 is documented in production-deployment.md.
- No new admin/CRM/content editor.
- No redesign or new marketing features.
- No migration of historical Django leads/tracker records (new tables); public content is migrated.
- No content geo enrichment.