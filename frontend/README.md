# Safeisol frontend (Nuxt 3)

Static-generated Nuxt 3 (Vue 3) frontend for safeisol.ru, ported 1:1 from the legacy
Django templates and CSS. The legacy Django app stays untouched and remains production
until the owner reviews this build. **Nothing here is deployed.**

## Commands

| Command | What it does |
|---|---|
| `npm install` | install dependencies (runs `nuxt prepare`) |
| `npm run dev` | Nuxt dev server (SSR + hydration) on http://localhost:3000 |
| `npm run generate` | builds `.output/public` with static HTML for every route |
| `npm run generate:production` | same, with `NUXT_PUBLIC_METRIKA_ENABLED=true` baked in |
| `npm run preview` | dependency-free static preview of `.output/public` (see below) |
| `npm run preview:nuxt` | stock `nuxt preview` (static preset: `npx serve`) |
| `npm run test:e2e` | Playwright regression suite against the generated static preview (run `npm run generate` first; uses installed Chrome via `playwright-core`) |
| `npm run build` | Node server build (not used in production; useful for route-rule checks) |

`predev`, `prebuild` and `pregenerate` regenerate the per-page CSS bundles from
`assets/css/legacy` (see "CSS" below).

## Content and routes

- Content is read at build time from `../content/*.json` (repo root). `lib/content.ts`
  loads it; `modules/content.ts` exposes it to the app as `virtual:content`. Missing
  files degrade to empty lists with a build warning — the app never invents content.
- Every product/category/service URL is prerendered from content. The route list is
  generated in `lib/routes.ts`; `npm run generate` also writes `/404.html`.
- Public URLs keep the legacy trailing slash. Nuxt 3 has no top-level `trailingSlash`
  switch, so all links carry the slash explicitly and `experimental.defaults.nuxtLink`
  has `trailingSlash: 'append'`. Vue Router (`strict: false`) matches both forms, while
  generated files live in `<path>/index.html`.
- A category with exactly one product (currently `/category/sistemy-asu-tp/`) is a real
  301 to the product URL:
  - dev / Nitro: `routeRules` 301 in `nuxt.config.ts` (generated from content);
  - generated-site preview: `scripts/preview.mjs` issues the same 301;
  - client-side navigation: `pages/category/[slug].vue` redirects via `navigateTo`
    (a defence for SPA navigation, not the primary mechanism);
  - **production Nginx must mirror the 301** (Lead-owned). The URL is not generated as a
    page and is excluded from the sitemap.
- The styled 404 page is prerendered at `/404` and copied to `/404.html` by a Nuxt
  build hook (Nuxt's built-in `/404.html` is otherwise an empty SPA shell).

## CSS

The legacy CSS files are copied verbatim into `assets/css/legacy` (only the two
`@font-face` URLs in `ui.css` are rebased to `/fonts/`; the fonts themselves are in
`public/fonts`). `scripts/build-css.mjs` concatenates them in the exact legacy `<link>`
order per page and writes one stylesheet per page to `public/css/pages/`. The app loads
exactly one of them (same Unhead key, replaced on navigation). This keeps the legacy
cascade and prevents rules such as `carousel.css` vs `tile_goods.css` from accumulating
across client-side navigations. The stylesheets are served from `/css/pages/`, not from
`/static/main/css`, so they do not depend on content-curator's static mirror; the legacy
CSS/JS remain available under `/static/main/` unchanged.

`assets/css/nuxt.css` contains only the Nuxt mount shim (`#__nuxt` as the legacy body
flex column, and the fixed-navbar `.content` offset).

## Yandex.Metrika

Counter `111835805`, the legacy init options and the noscript pixel are preserved, but
only when `runtimeConfig.public.metrikaEnabled` is true. It is **false by default**, so
local builds, dev and previews never send hits to the production counter. Production
builds must set the flag:

```bash
NUXT_PUBLIC_METRIKA_ENABLED=true npm run generate
# or
npm run generate:production
```

The client plugin calls `init` once (initial hit) and `ym(..., 'hit', url, { referer })`
on later SPA route changes — the initial URL is not counted twice. The Yandex
verification meta stays in the global head. The Metrika `<noscript>` pixel is added by the
layout through `useHead` with `tagPosition: 'bodyClose'`, outside `#__nuxt`; do not put it
back into the Vue template, because browsers parse noscript content as text and Vue would
report a hydration mismatch in Metrika-enabled production builds.

## Tracker

`plugins/tracker.client.ts` ports `tracker.js` payloads/cookies to the SPA:

- one `page_view` per URL, emitted once on `app:mounted` and once per subsequent route;
- `time_on_page` for the previous page on route leave (fetch keepalive) and on
  `beforeunload`/`pagehide` (sendBeacon); `scroll_depth` thresholds reset per route;
- delegated click handling for phone, breadcrumbs, documents, questionnaire, product
  tabs/images, search results and the lead form submit; header-nav clicks are folded
  into the next `page_view` as `navigation_click` metadata so they do not create a
  second `page_view`;
- `visitor_id` (365 days) and `session_id` (session) cookies and the same metadata
  fields (screen, viewport, device_type, language, timezone, UTM, referrer, connection,
  platform). Network failures are swallowed.

Events are sent as JSON to the relative `/api/track/`. No CSRF header, no CORS.

## Local preview with the API

`npm run preview` serves `.output/public` and:

- serves `<dir>/index.html` for trailing-slash URLs, 301s `/about` -> `/about/`;
- 301s single-product categories to their product (computed from `content/`);
- returns the styled `404.html` with HTTP 404 for anything else;
- reverse-proxies `/api` and `/form` to `http://127.0.0.1:8100`
  (`API_ORIGIN`, or `API_HOST`/`API_PORT`, override the target).

`npm run dev` proxies the same prefixes to `http://127.0.0.1:8100` via Nitro
`devProxy` (no CORS).

**Nginx in the deployed image** mirrors these behaviours: the single-product
category 301s (generated by `scripts/generate-nginx-redirects.mjs`), `error_page 404 /404.html`,
the `/api/` + `/form/` proxy (to `api:8000` inside Compose), and static serving. The actual
configuration is [../deploy/nginx/default.conf](../deploy/nginx/default.conf);
[../docker-compose.local.yml](../docker-compose.local.yml) wires the local stack.

Local ports: the new FastAPI is proxied on host port **8100** by default
(`NUXT_API_ORIGIN` for dev, `API_ORIGIN`/`API_HOST`/`API_PORT` for preview). Host port
8000 is occupied by an unrelated local service and is not used by this frontend.

## Regression tests

`npm run generate && npm run test:e2e` starts `scripts/preview.mjs` on a free port and runs
`tests/e2e.mjs` in headless Chrome through Playwright Core (set `CHROME_PATH` or rely on an
installed Chrome/Edge). It checks:

- catalog/category top spacing (34px at 1366x900, 16px at 390px) while the home page is untouched;
- product tabs (one visible panel, selected class, scroll position and hash unchanged);
- service detail pages on mobile: fixed lead CTA with phone link, inline CTA hidden, footer-aware
  hide; desktop keeps the inline CTA;
- about <-> certificates sidebar switches preserve scroll, keep the `about.css` link stable,
  while header and breadcrumb navigation still scroll to the top;
- lead modal responses (success, 409 duplicate, 429 rate limit, validation, other errors) and
  the in-flight duplicate-submit guard, with `fetch` mocked at the Playwright route level.

The form contract is: `200 {"success":true}` -> "Заявка принята!" and close;
`409` duplicate -> "Заявка уже отправлена." (modal stays open, no "Ошибка:" prefix);
`429` -> the server's `detail` message (fallback "Слишком много заявок. Попробуйте позже.");
other errors keep the existing "Ошибка: ..." handling. The submit button is disabled while
a request is in flight.

## Sidebar scroll behaviour

Switching "О компании" <-> "Сертификаты" via the sidebar keeps the window scroll position and
uses the same `about.css` bundle on both routes. During that one page swap the document height
is briefly floored so the browser cannot clamp the scroll while certificate images load; the
floor is released once the new page's images are complete. Header, breadcrumb and all other
navigation use Nuxt's normal scroll-to-top behaviour.

Certificate `<img>` tags carry build-derived `width`/`height` attributes (the files are WebP
images under legacy `.jpg` names) so their space is reserved and the layout does not shift
while images load. This does not change their rendered appearance.
## Handoff notes / known deviations

- `/sitemap.xml`, `/robots.txt`, `/llms.txt` are generated from content at every
  dev/build/generate start into `public/` (legacy semantics, `https://safeisol.ru`,
  legacy changefreq/priority; single-product categories and `/404` are excluded).
- Product cards and service cards are `<NuxtLink>` anchors (legacy used `div onclick` /
  redirecting links). Visual classes and structure are unchanged apart from the anchor
  element; drag-vs-click on the home carousel is preserved.
- Breadcrumb links use the canonical trailing-slash URL (`/category/<slug>/` instead of
  the legacy un-slashed `/category/<slug>`), matching the public URL contract.
- The catalogue/about `og:image` keeps the legacy absolute URL
  `https://safeisol.ru/static/logo.webp`. The legacy tag relied on a file that was missing from
  the old static tree; this migration provides `public/static/logo.webp` (copied from
  `media/logo.webp`) so the URL now resolves without changing the HTML/SEO value.
- Nuxt's SPA fallback `/200.html` is still emitted alongside the real `404.html`.
- Legacy 404 pages had no tracker; the SPA guards `page_view`/`time_on_page` when the
  404 markup is on screen, but delegated click tracking can still fire on the 404 page.