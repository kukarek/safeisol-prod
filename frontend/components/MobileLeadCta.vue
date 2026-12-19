<script setup lang="ts">
const root = ref<HTMLElement | null>(null)
let footerObserver: IntersectionObserver | null = null

/*
 * Same footer-aware behaviour as the product CTA: on mobile the bar is fixed
 * above the safe area and moves out of the way when the footer is visible.
 */
function setupFooterObserver() {
  if (!import.meta.client || !('IntersectionObserver' in window)) return
  const footer = document.querySelector('.footer')
  if (!root.value || !footer) return
  footerObserver?.disconnect()
  footerObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      document.body.classList.toggle('is-at-footer', entry.isIntersecting)
    })
  })
  footerObserver.observe(footer)
}

onMounted(() => {
  nextTick(setupFooterObserver)
})

onBeforeUnmount(() => {
  footerObserver?.disconnect()
  footerObserver = null
  if (import.meta.client) document.body.classList.remove('is-at-footer')
})
</script>

<template>
  <div ref="root" class="product-cta mobile-only-cta">
    <div class="form-button openModalForm"><p>Оставить заявку</p></div>
    <a class="product-call" href="tel:+74994992127" aria-label="Позвонить: +7 (499) 499-21-27">
      <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 14 14" aria-hidden="true">
        <path d="M14,11.052a0.5,0.5,0,0,0-.03-0.209,1.758,1.758,0,0,0-.756-0.527C12.65,10,12.073,9.69,11.515,9.363a2.047,2.047,0,0,0-.886-0.457c-0.607,0-1.493,1.8-2.031,1.8a2.138,2.138,0,0,1-.856-0.388A9.894,9.894,0,0,1,3.672,6.253,2.134,2.134,0,0,1,3.283,5.4c0-.536,1.8-1.421,1.8-2.027a2.045,2.045,0,0,0-.458-0.885C4.3,1.932,3.99,1.355,3.672.789A1.755,1.755,0,0,0,3.144.034,0.5,0.5,0,0,0,2.935,0,4.427,4.427,0,0,0,1.551.312,2.62,2.62,0,0,0,.5,1.524,3.789,3.789,0,0,0-.011,3.372a7.644,7.644,0,0,0,.687,2.6A9.291,9.291,0,0,0,1.5,7.714a16.783,16.783,0,0,0,4.778,4.769,9.283,9.283,0,0,0,1.742.825,7.673,7.673,0,0,0,2.608.686,3.805,3.805,0,0,0,1.851-.507,2.62,2.62,0,0,0,1.214-1.052A4.418,4.418,0,0,0,14,11.052Z"></path>
      </svg>
      +7 (499) 499-21-27
    </a>
  </div>
</template>
