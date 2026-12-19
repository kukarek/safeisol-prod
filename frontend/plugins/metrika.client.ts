/**
 * Yandex.Metrika counter 111835805.
 *
 * Loaded/initialised only when runtimeConfig.public.metrikaEnabled is true
 * (NUXT_PUBLIC_METRIKA_ENABLED at build time), so local previews of the
 * generated site can never send hits to the production counter.
 * init sends the first hit; SPA navigations add 'hit' calls without
 * double-counting the initial URL.
 */
export default defineNuxtPlugin(() => {
  const config = useRuntimeConfig()
  if (!config.public.metrikaEnabled) return
  if (typeof window === 'undefined' || typeof document === 'undefined') return

  const COUNTER_ID = 111835805

  // Legacy loader stub (queue until tag.js is ready).
  const w = window as any
  w.ym = w.ym || function (...args: unknown[]) {
    ;(w.ym.a = w.ym.a || []).push(args)
  }
  w.ym.l = 1 * (new Date() as unknown as number)

  if (!document.querySelector('script[src*="mc.yandex.ru/metrika/tag.js"]')) {
    const script = document.createElement('script')
    script.async = true
    script.src = `https://mc.yandex.ru/metrika/tag.js?id=${COUNTER_ID}`
    document.head.appendChild(script)
  }

  // Options copied from the legacy inline init.
  w.ym(COUNTER_ID, 'init', {
    ssr: true,
    webvisor: true,
    clickmap: true,
    ecommerce: 'dataLayer',
    referrer: document.referrer,
    url: location.href,
    accurateTrackBounce: true,
    trackLinks: true,
  })

  const router = useRouter()
  let lastUrl = window.location.href

  router.afterEach((to) => {
    const nextUrl = new URL(to.fullPath, window.location.origin).href
    if (nextUrl === lastUrl) return
    const referer = lastUrl
    lastUrl = nextUrl
    w.ym(COUNTER_ID, 'hit', nextUrl, { referer })
  })
})
