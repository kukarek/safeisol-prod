import fs from 'node:fs'
import path from 'node:path'
import { loadContent } from './lib/content'
import { pageRoutes, redirectRules } from './lib/routes'
import { writeSeoFiles } from './lib/seo-files'

// Local FastAPI for devProxy. Host port 8100 belongs to the new API locally
// (8000 is occupied by an unrelated local service). Production Nginx proxies
// /api and /form to api:8000 inside compose; Lead-owned.
const apiOrigin = (process.env.NUXT_API_ORIGIN || 'http://127.0.0.1:8100').replace(/\/+$/, '')

// Build-time content (see lib/content.ts). Missing files degrade to empty
// lists; the app itself never invents content.
const content = loadContent()

// /sitemap.xml, /robots.txt and /llms.txt are generated from content and
// written to public/ so they exist in dev, preview and the static output.
writeSeoFiles(content)

// 301 for single-product categories at the server level (Nitro preview/dev
// route rules). Production Nginx must mirror the same redirects.
const routeRules: Record<string, { redirect: { to: string; statusCode: number } }> = {}
for (const rule of redirectRules(content)) {
  routeRules[rule.from] = { redirect: { to: rule.to, statusCode: 301 } }
}

// Nuxt 3 SSR/static generation. Metrika is opt-in at build time so local
// previews never send hits to the production counter; production builds set
// NUXT_PUBLIC_METRIKA_ENABLED=true (see `npm run generate:production`).
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  ssr: true,
  devtools: { enabled: false },
  telemetry: false,

  modules: ['./modules/content'],

  css: ['~/assets/css/nuxt.css'],

  app: {
    head: {
      htmlAttrs: { lang: 'ru' },
      meta: [
        { name: 'yandex-verification', content: '7c0358a3a0d6bcfb' },
      ],
      link: [
        { rel: 'icon', href: '/static/main/media/logo-ico.png', type: 'image/x-icon' },
      ],
    },
  },

  router: {
    options: {
      // Legacy anchors only carried the navbar-a / navbar-a-selected classes.
      linkActiveClass: '',
      linkExactActiveClass: '',
    },
  },

  runtimeConfig: {
    public: {
      // Only a truthy value enables the production Yandex.Metrika counter.
      metrikaEnabled: process.env.NUXT_PUBLIC_METRIKA_ENABLED === 'true',
    },
  },

  hooks: {
    /*
     * Nuxt renders the special /404.html route as an empty SPA fallback
     * (PRERENDER_NO_SSR_ROUTES). A styled SSR 404 page is prerendered at
     * /404 and copied over the fallback here so static hosting gets a real
     * 404.html with the legacy header/footer/content.
     */
    'nitro:build:public-assets': async (nitro: any) => {
      const publicDir = nitro?.options?.output?.publicDir
      if (!publicDir) return
      const source = path.join(publicDir, '404', 'index.html')
      const target = path.join(publicDir, '404.html')
      if (fs.existsSync(source)) fs.copyFileSync(source, target)
    },
  },

  nitro: {
    routeRules,
    prerender: {
      crawlLinks: false,
      failOnError: true,
      routes: pageRoutes(content),
    },
    // Same-origin dev proxy (no CORS): /api and /form go to the local FastAPI.
    // Override the origin with NUXT_API_ORIGIN (default http://127.0.0.1:8100).
    devProxy: {
      // Nitro strips the matched prefix, so the target carries it back.
      '/api': {
        target: `${apiOrigin}/api`,
        changeOrigin: true,
        prependPath: true,
      },
      '/form': {
        target: `${apiOrigin}/form/`,
        changeOrigin: true,
        prependPath: true,
      },
    },
  },

  experimental: {
    // Nuxt 3 has no top-level trailingSlash switch; this makes every
    // NuxtLink keep the trailing slash used by the legacy URL contract
    // (all internal links are written with the slash explicitly as well).
    defaults: {
      nuxtLink: { trailingSlash: 'append' },
    },
  },

  typescript: {
    strict: true,
  },
})