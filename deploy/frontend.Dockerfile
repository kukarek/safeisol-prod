# syntax=docker/dockerfile:1
# Static Nuxt site image, built from the repository root (needs /content and /frontend).
FROM node:22-bookworm-slim AS build

WORKDIR /site

COPY content ./content
COPY frontend ./frontend
COPY scripts ./scripts

# Clean install from the lockfile, then static generation. Local builds do not
# enable the production Yandex.Metrika counter.
RUN node scripts/generate-nginx-redirects.mjs
ARG NUXT_PUBLIC_METRIKA_ENABLED=false
ENV NUXT_PUBLIC_METRIKA_ENABLED=${NUXT_PUBLIC_METRIKA_ENABLED}
RUN cd frontend && npm ci && npm run generate

FROM nginx:1.27-alpine AS runtime

COPY deploy/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /site/deploy/nginx/redirects.conf /etc/nginx/snippets/safeisol-redirects.conf
COPY --from=build /site/frontend/.output/public /usr/share/nginx/html

EXPOSE 80
