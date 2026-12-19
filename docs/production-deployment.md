# Production deployment — safeisol.ru

**Status: cut over to the Nuxt 3 + FastAPI stack on 2026-12-19 at 18:10 UTC.**
The legacy Django stack is stopped and retained for rollback. Do not run the old
`deploy.py` / `deploy.sh` entrypoints; they are retired and guarded.

This runbook describes the production setup and the procedure used for the cutover.
It is separate from [local-verification.md](local-verification.md), which remains
the guide for local development and review.

## Topology

- Repo on the server: `/root/safeisol-prod` (checked out from `origin/main`).
- New stack: [docker-compose.prod.yml](../docker-compose.prod.yml), Compose project `safeisol`.
- Public edge: the `frontend` container, Nginx 1.27, serving the generated static site and
  proxying `/api/` and `/form/` to `api:8000`.
  - Config: [deploy/nginx/production.conf](../deploy/nginx/production.conf)
  - Ports 80/443; HTTP 301 to HTTPS; `www` 301 to the apex; HTTP/2; TLS 1.2/1.3.
  - Let's Encrypt certificate mounted read-only from `/etc/letsencrypt`.
  - ACME webroot and the Yandex HTML verification file are served from `/var/www/certbot`.
- `api`: FastAPI/Uvicorn, one process, image `safeisol-api:2026-12-19`.
- `worker`: Celery (Redis transport), image `safeisol-api:2026-12-19`, concurrency 2.
- `cache`: Redis 7, service name `cache` inside this project. It is deliberately not
  named `redis` because the legacy stack still exists on the shared network.
- Database: the host PostgreSQL database `safeisol` at `172.18.0.1:5432`; no database
  container is run by the new stack. `DATABASE_URL` is in `.env.production`.
- Network: the external Docker network `safeisol-prod_default` (the bridge gateway
  `172.18.0.1` is where host PostgreSQL listens). The legacy stack created this network;
  keep it while either stack exists.
- Environment: `/root/safeisol-prod/.env.production`, mode 600, gitignored. It was generated
  from the legacy `.env` using the mapping in [deploy/production.env.example](../deploy/production.env.example).
  Never commit it.

## Database and historical data

- Alembic revision **0002_contact_fingerprint** is applied. It creates the new
  `contact_requests` and `tracker_events` tables in the existing `safeisol` database.
- At cutover the legacy Django data remained intact and was **not copied** into the new
  tables: `main_contactrequest` had 5 rows and `main_trackerevent` had 13,986 rows.
  The new tables started empty.
- This follows the migration decision: no content editor/admin and no historical Django
  lead/tracker import. The old tables and the old Django containers/images are retained
  for rollback and possible later data extraction.
- Pre-cutover database and config backup: `/root/safeisol-backups/20261219-175133/`
  (also copied off-server by the Lead).

## Images

The server has 1 vCPU and ~1 GB RAM, so build large images locally (or in CI) and transfer
them; do not run the Nuxt build on the production box while the stack is serving.

Current production tags (`safeisol-api` stayed on the cutover build; the frontend tag was
bumped for the Metrika hydration fix):

```powershell
docker build -f backend/Dockerfile -t safeisol-api:2026-12-19 .
docker build -f deploy/frontend.Dockerfile --build-arg NUXT_PUBLIC_METRIKA_ENABLED=true -t safeisol-frontend:2026-12-19b .
docker save -o safeisol-api-2026-12-19.tar safeisol-api:2026-12-19
docker save -o safeisol-frontend-2026-12-19b.tar safeisol-frontend:2026-12-19b
```

The images were uploaded to the server, loaded with `docker load`, and the tarballs removed.
The production frontend build has `metrikaEnabled=true` and the Yandex counter 111835805.
The local stack builds with Metrika disabled. The `2026-12-19b` frontend rebuild moved the
Metrika `<noscript>` pixel out of the Vue root into Unhead's `bodyClose` position; the original
`2026-12-19` production build logged a Vue hydration-mismatch console error that only appeared
when Metrika was enabled.

If the code changes, rebuild/tag both images, update the tags in `docker-compose.prod.yml`,
pull the repo on the server, and load the images before restarting the relevant service.

## Cutover / routine release

Run all commands on the server from `/root/safeisol-prod`. Use the repo's production env
file for the new project:

```bash
cd /root/safeisol-prod

# 1. Backup the database first (use the legacy .env values or an independent DB dump).
# 2. If a migration is pending, apply it before starting the API:
docker compose --env-file .env.production -f docker-compose.prod.yml \
  run --rm --no-deps api python -m alembic upgrade head

# 3. Switch application containers. With a new release, load its images first.
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --no-build
```

For the initial cutover the legacy stack was stopped first and the new compose project was
started on the same external network:

```bash
docker compose -f docker-compose.yml stop          # legacy compose, project safeisol-prod
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --no-build
```

**Do not run both application stacks for an extended period on this box.** During preparation
the two stacks plus image loading exhausted the 1 GB RAM / single CPU and made the legacy
site unresponsive until the staging containers were stopped. Stop the old stack before
starting the new one; there is no need to run both for a normal release.

The new API image runs Uvicorn as a single process, so the in-memory contact/tracker rate
limits are effective per process. Do not increase Uvicorn workers without moving the rate
limiter to shared storage.

## Verification after a release

```bash
curl -sS -o /dev/null -w '%{http_code}\n' https://safeisol.ru/
curl -sS -o /dev/null -w '%{http_code}\n' https://safeisol.ru/api/products/
curl -sS -o /dev/null -w '%{http_code}\n' https://safeisol.ru/admin/   # must be 404
docker ps --format '{{.Names}}|{{.Status}}|{{.Ports}}'
docker logs --tail 50 safeisol-api-1
docker logs --tail 50 safeisol-worker-1
docker exec safeisol-frontend-1 nginx -t
```

Also check: HTTP -> HTTPS, `www` -> apex, trailing-slash redirects, the single-product
category 301, static 404, all sitemap URLs, HTTP/2 ALPN, security headers, and a browser
smoke of tabs, the About/Certificates scroll switch and the mobile service CTA. Send a test
lead only if you are willing to create a real lead and email; the production worker and
SMTP login were verified at cutover, but no dummy lead was submitted.

## Rollback

The old containers, images, code, Nginx config and `.env` are still present. Their restart
policy was set to `no` so a reboot cannot start them alongside the new frontend.

```bash
cd /root/safeisol-prod
docker compose --env-file .env.production -f docker-compose.prod.yml down
docker compose -f docker-compose.yml up -d
```

That stops the new stack, frees ports 80/443, and starts the legacy Django stack using the
existing old images. The old container restart policy will be set back to `always` by its
compose file. New rows written to the new tables after cutover are not in the legacy tables;
copy them if a rollback must preserve them. Contact requests from the legacy tables were
never copied into the new schema.

After rollback, if you later return to the new stack, stop the legacy compose project again
and set its container restart policies back to `no`:

```bash
docker compose -f docker-compose.yml stop
docker update --restart=no safeisol-prod-nginx-1 safeisol-prod-web-1 safeisol-prod-celery-1 safeisol-prod-redis-1
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --no-build
```

## TLS renewal

The certificate files are the existing Let's Encrypt certificate for `safeisol.ru` and
`www.safeisol.ru` (webroot `/var/www/certbot`). The renewal configuration still uses
webroot and is read by the new Nginx container. After a renewal, reload the new frontend:

```bash
docker exec safeisol-frontend-1 nginx -s reload
```

At cutover the existing certificate covered only `safeisol.ru` (expiring 2027-03-14), so
`/etc/letsencrypt` was expanded through the webroot challenge to add `www.safeisol.ru`.
The certificate now covers both names and expires 2027-03-19. No automatic renewal timer
was found on the host during the cutover; if renewal is manual, run it as before and
reload the new container afterward.

## Notes

- `deploy.py` and `deploy.sh` are retired legacy entrypoints and now refuse to run.
- The local Docker stack is separate (`docker-compose.local.yml`) and was left running for
  local review. Do not use its data or ports as production.
- Content changes ship by rebuilding the frontend image and redeploying it; there is no
  admin/editor.
- Independent post-deployment QA verdict: **PASS** —
  [qa-production-addendum.md](../qa/qa-production-addendum.md) (public read-only checks; no
  production writes).