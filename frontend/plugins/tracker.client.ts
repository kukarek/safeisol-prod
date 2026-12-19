import { nextTick } from 'vue'

/**
 * Port of main/static/main/js/tracker.js made route-aware for the SPA.
 *
 * - one page_view per URL (the initial load is tracked once from app:mounted)
 * - time_on_page for the previous page is sent before a route change
 *   (fetch keepalive) and on beforeunload/pagehide (sendBeacon)
 * - scroll-depth thresholds reset on every route
 * - click/search/tab/image/phone/breadcrumb/doc events use delegated listeners,
 *   so they keep working for content rendered after a client-side navigation
 * - header-nav clicks are folded into the next page_view's metadata
 *   (navigation_click) so a navigation never produces a duplicate page_view
 * - cookies/payload fields/event names follow the legacy tracker
 */
export default defineNuxtPlugin((nuxtApp) => {
  if (typeof window === 'undefined' || typeof document === 'undefined') return

  const router = useRouter()

  // ─── cookies ─────────────────────────────────────────────
  function getCookie(name: string): string | null {
    const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
    return match ? match[2]! : null
  }

  function setCookie(name: string, value: string, days = 0) {
    let expires = ''
    if (days) {
      const date = new Date()
      date.setTime(date.getTime() + days * 86400000)
      expires = '; expires=' + date.toUTCString()
    }
    document.cookie = name + '=' + value + expires + '; path=/; SameSite=Lax'
  }

  function generateId(): string {
    return 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'.replace(/x/g, () =>
      ((Math.random() * 16) | 0).toString(16),
    )
  }

  function getVisitorId(): string {
    let id = getCookie('visitor_id')
    if (!id) {
      id = generateId()
      setCookie('visitor_id', id, 365)
    }
    return id
  }

  function getSessionId(): string {
    let id = getCookie('session_id')
    if (!id) {
      id = generateId()
      setCookie('session_id', id, 0) // session cookie
    }
    return id
  }

  getVisitorId()
  getSessionId()

  // ─── page data helpers ───────────────────────────────────
  function getParam(name: string): string {
    return new URLSearchParams(window.location.search).get(name) || ''
  }

  function getProduct(): string {
    const el = document.querySelector('.section-title')
    return el ? (el.textContent || '').trim() : ''
  }

  function getCategory(): string {
    const el = document.querySelector('.breadcrumbs a:nth-child(2)')
    if (el) return (el.textContent || '').trim()
    const match = window.location.pathname.match(/\/category\/([^/]+)/)
    return match ? decodeURIComponent(match[1]!) : ''
  }

  function detectDeviceType(): 'mobile' | 'tablet' | 'desktop' {
    const w = window.innerWidth || document.documentElement.clientWidth
    if (w <= 576) return 'mobile'
    if (w <= 1024) return 'tablet'
    return 'desktop'
  }

  function browserMetadata(): Record<string, any> {
    const metadata: Record<string, any> = {
      screen: window.screen.width + 'x' + window.screen.height,
      viewport: window.innerWidth + 'x' + window.innerHeight,
      device_type: detectDeviceType(),
      language: navigator.language || '',
      timezone: '',
    }
    try {
      metadata.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone
    } catch {
      // keep empty string
    }
    for (const key of ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term']) {
      const value = getParam(key)
      if (value) metadata[key] = value
    }
    if (document.referrer) metadata.referrer = document.referrer
    const nav = navigator as any
    if (nav.connection) metadata.connection = nav.connection.effectiveType || ''
    if (navigator.platform) metadata.platform = navigator.platform
    return metadata
  }

  function buildPayload(eventType: string, data: Record<string, any> = {}): Record<string, any> {
    const payload: Record<string, any> = Object.assign(
      {
        event_type: eventType,
        url: window.location.href,
        product: getProduct(),
        category: getCategory(),
        metadata: {},
      },
      data,
    )
    // Legacy: browser/UTM fields are added after the event-specific metadata.
    payload.metadata = Object.assign({}, payload.metadata || {}, browserMetadata())
    return payload
  }

  function sendTrack(payload: Record<string, any>, keepalive = false) {
    try {
      void fetch('/api/track/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        keepalive,
      }).catch(() => {
        // The tracker must never break the UI.
      })
    } catch {
      // ignore
    }
  }

  function trackEvent(eventType: string, data: Record<string, any> = {}) {
    try {
      sendTrack(buildPayload(eventType, data))
    } catch {
      // ignore
    }
  }

  function sendTrackBeacon(payload: Record<string, any>) {
    try {
      const blob = new Blob([JSON.stringify(payload)], { type: 'application/json' })
      if (navigator.sendBeacon && navigator.sendBeacon('/api/track/', blob)) return
      sendTrack(payload, true)
    } catch {
      try {
        sendTrack(payload, true)
      } catch {
        // ignore
      }
    }
  }

  // ─── per-page state ──────────────────────────────────────
  let started = false
  let currentKey = ''
  let pageStartTime = Date.now()
  let maxScrollPercent = 0
  let scrollTracked: Record<number, boolean> = { 25: false, 50: false, 75: false, 100: false }
  let timeTracked = false
  let scrollDebounce: ReturnType<typeof setTimeout> | null = null
  let pendingNavMeta: Record<string, any> | null = null
  let pendingNavTimer: ReturnType<typeof setTimeout> | null = null

  function startNewPage(key: string) {
    currentKey = key
    pageStartTime = Date.now()
    maxScrollPercent = 0
    scrollTracked = { 25: false, 50: false, 75: false, 100: false }
    timeTracked = false
    if (scrollDebounce) {
      clearTimeout(scrollDebounce)
      scrollDebounce = null
    }
  }

  function emitPageEvents() {
    // Legacy 404.html did not include tracker.js at all.
    if (document.querySelector('[class~="404_mess"]')) {
      pendingNavMeta = null
      if (pendingNavTimer) {
        clearTimeout(pendingNavTimer)
        pendingNavTimer = null
      }
      return
    }
    const navigation = pendingNavMeta
    pendingNavMeta = null
    if (pendingNavTimer) {
      clearTimeout(pendingNavTimer)
      pendingNavTimer = null
    }
    if (navigation) trackEvent('page_view', { metadata: { ...navigation } })
    else trackEvent('page_view')

    if (getProduct()) trackEvent('product_view')

    const path = (window.location.pathname.replace(/\/+$/, '') || '/')
    if (path === '/catalog') trackEvent('catalog_view')
    if (path.indexOf('/category/') === 0) trackEvent('category_view')
  }

  // ─── time on page ────────────────────────────────────────
  function timeOnPagePayload(): Record<string, any> | null {
    if (timeTracked) return null
    timeTracked = true
    if (document.querySelector('[class~="404_mess"]')) return null
    const seconds = Math.round((Date.now() - pageStartTime) / 1000)
    if (seconds < 2) return null
    return buildPayload('time_on_page', { metadata: { seconds, max_scroll: maxScrollPercent } })
  }

  function sendTimeOnPage() {
    const payload = timeOnPagePayload()
    if (payload) sendTrack(payload, true)
  }

  function sendTimeOnPageBeacon() {
    const payload = timeOnPagePayload()
    if (payload) sendTrackBeacon(payload)
  }

  // ─── scroll depth ────────────────────────────────────────
  function updateScrollDepth() {
    const scrollTop = window.pageYOffset || document.documentElement.scrollTop
    const docHeight = document.documentElement.scrollHeight - document.documentElement.clientHeight
    if (docHeight <= 0) return
    const percent = Math.round((scrollTop / docHeight) * 100)
    if (percent > maxScrollPercent) maxScrollPercent = percent
    for (const threshold of [25, 50, 75, 100]) {
      if (maxScrollPercent >= threshold && !scrollTracked[threshold]) {
        scrollTracked[threshold] = true
        trackEvent('scroll_depth', { metadata: { depth: threshold, page_height: docHeight } })
      }
    }
  }

  window.addEventListener('scroll', () => {
    if (scrollDebounce) clearTimeout(scrollDebounce)
    scrollDebounce = setTimeout(updateScrollDepth, 200)
  })

  // ─── SPA route lifecycle ─────────────────────────────────
  router.beforeEach((to) => {
    if (!started) return
    if (to.fullPath !== currentKey) sendTimeOnPage()
  })

  router.afterEach((to) => {
    if (!started) return
    const nextKey = to.fullPath
    if (nextKey === currentKey) return
    startNewPage(nextKey)
    nextTick(() => {
      setTimeout(() => {
        if (currentKey === nextKey) emitPageEvents()
      }, 0)
    })
  })

  nuxtApp.hook('app:mounted', () => {
    started = true
    startNewPage(router.currentRoute.value.fullPath)
    emitPageEvents()
  })

  // ─── clicks (delegated) ──────────────────────────────────
  document.addEventListener('click', (event) => {
    try {
      const target = event.target
      if (!(target instanceof Element)) return

      const phoneLink = target.closest('a[href^="tel:"]')
      if (phoneLink) {
        trackEvent('phone_click', {
          metadata: { phone: (phoneLink.getAttribute('href') || '').replace('tel:', '') },
        })
      }

      const crumb = target.closest('.breadcrumbs a')
      if (crumb) {
        trackEvent('breadcrumb_click', {
          metadata: {
            crumb_text: (crumb.textContent || '').trim(),
            crumb_href: crumb.getAttribute('href'),
          },
        })
      }

      const doc = target.closest('.document')
      if (doc) {
        const nameEl = doc.querySelector('.name')
        trackEvent('doc_download', {
          metadata: { doc_name: nameEl ? (nameEl.textContent || '').trim() : '' },
        })
      }

      const questionnaire = target.closest('.questionnaire')
      if (questionnaire) {
        trackEvent('doc_download', {
          metadata: {
            doc_name: 'Опросный лист',
            doc_href: questionnaire.getAttribute('href'),
          },
        })
      }

      const tab = target.closest('.product-navbar-li a')
      if (tab) {
        const parent = tab.parentElement
        if (parent && parent.id) {
          trackEvent('product_tab', { metadata: { tab: parent.id.replace('navbar-', '') } })
        }
      }

      const miniImg = target.closest('.mini-img')
      if (miniImg) {
        const img = miniImg.querySelector('img')
        trackEvent('product_image_view', {
          metadata: { image: img ? img.getAttribute('src') : '' },
        })
      }

      const mainImg = target.closest('#main-image')
      if (mainImg) {
        trackEvent('product_image_view', {
          metadata: { image: mainImg.getAttribute('src'), action: 'open_modal' },
        })
      }

      const navLink = target.closest('.navbar-a, .navbar-a-selected, .lnav__link')
      if (navLink) {
        const navMeta = {
          navigation_click: true,
          nav_text: (navLink.textContent || '').trim(),
          nav_href: navLink.getAttribute('href'),
        }
        const plainLeftClick =
          event instanceof MouseEvent &&
          event.button === 0 &&
          !event.metaKey &&
          !event.ctrlKey &&
          !event.shiftKey &&
          !event.altKey
        if (plainLeftClick) {
          // Folded into the page_view of the page we are navigating to.
          pendingNavMeta = navMeta
          if (pendingNavTimer) clearTimeout(pendingNavTimer)
          pendingNavTimer = setTimeout(() => {
            pendingNavMeta = null
            pendingNavTimer = null
          }, 2000)
        } else {
          // Middle/ctrl click does not trigger the SPA route hook.
          trackEvent('page_view', { metadata: navMeta })
        }
      }

      const searchResult = target.closest('#searchResults a')
      if (searchResult) {
        const searchInput = document.getElementById('searchInput') as HTMLInputElement | null
        trackEvent('search_click', {
          metadata: {
            query: searchInput ? searchInput.value.trim() : '',
            result_text: (searchResult.textContent || '').trim(),
            result_href: searchResult.getAttribute('href'),
          },
        })
      }
    } catch {
      // ignore
    }
  })

  // ─── lead form submit (legacy form_id) ───────────────────
  document.addEventListener('submit', (event) => {
    try {
      const form = event.target
      if (form instanceof HTMLFormElement && form.id === 'contactForm') {
        trackEvent('lead_submit', { metadata: { form_id: 'contactForm' } })
      }
    } catch {
      // ignore
    }
  })

  // ─── search queries (delegated input, 1s debounce) ──────
  let searchDebounce: ReturnType<typeof setTimeout> | null = null
  let mobileSearchDebounce: ReturnType<typeof setTimeout> | null = null
  document.addEventListener('input', (event) => {
    try {
      const target = event.target
      if (!(target instanceof HTMLInputElement)) return
      if (target.id === 'searchInput') {
        const query = target.value.trim()
        if (searchDebounce) clearTimeout(searchDebounce)
        if (query.length > 1) {
          searchDebounce = setTimeout(() => {
            trackEvent('search_query', { metadata: { query } })
          }, 1000)
        }
      } else if (target.matches('.mob-search .find')) {
        const query = target.value.trim()
        if (mobileSearchDebounce) clearTimeout(mobileSearchDebounce)
        if (query.length > 1) {
          mobileSearchDebounce = setTimeout(() => {
            trackEvent('search_query', { metadata: { query, mobile: true } })
          }, 1000)
        }
      }
    } catch {
      // ignore
    }
  })

  // ─── page time on unload ─────────────────────────────────
  window.addEventListener('beforeunload', sendTimeOnPageBeacon)
  window.addEventListener('pagehide', sendTimeOnPageBeacon)
})