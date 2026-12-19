/**
 * Sidebar scroll behaviour between /about/ and /about/certificates/.
 *
 *  - A capture-phase document click listener detects a plain click on the
 *    non-selected sidebar link. Before the SPA page swap it floors the
 *    document height at the current scrollHeight, so the browser cannot
 *    clamp the window scroll while the old page is replaced by a shorter
 *    initial layout of the new page (certificate images load a frame later).
 *  - The custom scrollBehavior wrapper recognises that one navigation,
 *    waits for the new page and its images, releases the height floor and
 *    returns false so the current scroll position is left untouched.
 *    Every other navigation delegates to Nuxt's default scroll-to-top /
 *    savedPosition / hash handling.
 *
 * Nuxt installs its own scrollBehavior in the app:created hook, so the
 * wrapper is installed after mount, when the default implementation is final.
 * Vue Router reads router.options.scrollBehavior at navigation time.
 */
export default defineNuxtPlugin((nuxtApp) => {
  let pendingTarget: string | null = null
  let pendingTimer: ReturnType<typeof setTimeout> | null = null
  let heightLocked = false
  let savedHtmlMinHeight = ''

  const normalizePath = (value: string) => value.replace(/\/+$/, '') || '/'

  const clearPendingTimer = () => {
    if (pendingTimer) {
      clearTimeout(pendingTimer)
      pendingTimer = null
    }
  }

  const lockDocumentHeight = () => {
    if (heightLocked) return
    savedHtmlMinHeight = document.documentElement.style.minHeight
    document.documentElement.style.minHeight =
      Math.max(document.documentElement.scrollHeight, window.innerHeight) + 'px'
    heightLocked = true
  }

  const unlockDocumentHeight = () => {
    if (!heightLocked) return
    document.documentElement.style.minHeight = savedHtmlMinHeight
    heightLocked = false
  }

  const installScrollBehavior = () => {
    const router = nuxtApp.$router as any
    if (!router || router.options.__safeisolScrollWrapped) return
    const original = router.options.scrollBehavior
    router.options.__safeisolScrollWrapped = true
    router.options.scrollBehavior = async (to: any, from: any, savedPosition: any) => {
      const target = pendingTarget
      pendingTarget = null
      clearPendingTimer()
      if (target && normalizePath(target) === normalizePath(String(to?.path || '/'))) {
        // Keep the document tall while the page is swapped, then wait until
        // the new page and its images are in place before releasing the floor.
        const started = Date.now()
        await new Promise<void>((resolve) => {
          const check = () => {
            const allImagesComplete = Array.from(document.images).every((image) => image.complete)
            const elapsed = Date.now() - started
            if (elapsed >= 2500 || (elapsed >= 150 && allImagesComplete)) resolve()
            else requestAnimationFrame(check)
          }
          requestAnimationFrame(check)
        })
        unlockDocumentHeight()
        return false
      }
      if (target) {
        // A different navigation happened after the sidebar click.
        unlockDocumentHeight()
      }
      if (typeof original === 'function') return original(to, from, savedPosition)
      if (savedPosition) return savedPosition
      if (to?.hash) return { el: to.hash }
      return { left: 0, top: 0 }
    }
  }

  const installSidebarClickPreservation = () => {
    document.addEventListener(
      'click',
      (event) => {
        if (!(event instanceof MouseEvent)) return
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
        const target = event.target
        if (!(target instanceof Element)) return
        const link = target.closest('.about-side-bar a[href]')
        if (!link) return
        const item = link.closest('.sidebar-item')
        if (item && item.classList.contains('selected')) return
        const href = link.getAttribute('href') || ''
        if (href !== '/about/' && href !== '/about/certificates/') return
        if (href === window.location.pathname) return
        pendingTarget = href
        lockDocumentHeight()
        clearPendingTimer()
        // Safety net: a cancelled navigation must not keep a height floor.
        pendingTimer = setTimeout(() => {
          pendingTimer = null
          pendingTarget = null
          unlockDocumentHeight()
        }, 3000)
      },
      true,
    )
  }

  nuxtApp.hooks.hookOnce('app:mounted', () => {
    installScrollBehavior()
    installSidebarClickPreservation()
  })
})