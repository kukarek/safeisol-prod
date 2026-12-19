<script setup lang="ts">
const route = useRoute()
const runtimeConfig = useRuntimeConfig()
const metrikaEnabled = computed(() => Boolean(runtimeConfig.public.metrikaEnabled))

/*
 * The Metrika no-JS pixel must not live inside the Vue root: with scripting
 * enabled browsers parse <noscript> content as text, which makes Vue see a
 * hydration mismatch. Unhead renders it at the end of <body> instead, outside
 * the hydrated tree.
 */
useHead(() => ({
  noscript: metrikaEnabled.value
    ? [
        {
          innerHTML:
            '<div><img src="https://mc.yandex.ru/watch/111835805" style="position:absolute; left:-9999px;" alt="" /></div>',
          tagPosition: 'bodyClose' as const,
        },
      ]
    : [],
}))

/* Sticky navbar, ported from base.js (desktop only, > 1080px). */
let navbarEl: HTMLElement | null = null
let threshold = 0
let onScroll: (() => void) | null = null

function updateNavbar() {
  if (!navbarEl) return
  const fixed = window.scrollY > threshold
  navbarEl.classList.toggle('fixed', fixed)
  document.body.classList.toggle('navbar-fixed', fixed)
}

onMounted(() => {
  if (window.innerWidth <= 1080) return
  navbarEl = document.querySelector<HTMLElement>('.navbar')
  if (!navbarEl) return
  threshold = navbarEl.offsetTop
  onScroll = () => updateNavbar()
  window.addEventListener('scroll', onScroll, { passive: true })
  updateNavbar()
})

onBeforeUnmount(() => {
  if (onScroll) window.removeEventListener('scroll', onScroll)
  navbarEl?.classList.remove('fixed')
  document.body.classList.remove('navbar-fixed')
})

watch(
  () => route.fullPath,
  async () => {
    await nextTick()
    if (onScroll) updateNavbar()
  },
)
</script>

<template>
  <SiteHeader />
  <slot />
  <SiteFooter />
  <LeadModal />
</template>