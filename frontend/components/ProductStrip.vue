<script setup lang="ts">
import type { Category, Product } from '~/types/content'
import { categoryUrl, productUrl } from '~/lib/routes'

const props = defineProps<{
  groups: Array<{ category: Category; products: Product[] }>
  variant: 'carousel' | 'tile'
}>()

const root = ref<HTMLElement | null>(null)

function firstImage(product: Product) {
  return product.content?.images?.[0] || null
}

/**
 * Port of main/static/main/js/carousel.js: wheel scrolling, pointer drag
 * and a click guard so dragging the strip does not open a product.
 * Only the home-page strips carry data-scroll-track.
 */
function initTrack(track: HTMLElement) {
  if (track.dataset.scrollReady === '1') return
  track.dataset.scrollReady = '1'

  track.addEventListener(
    'wheel',
    (event: WheelEvent) => {
      if (event.ctrlKey) return
      if (Math.abs(event.deltaY) < Math.abs(event.deltaX)) return
      const maxScroll = track.scrollWidth - track.clientWidth
      if (maxScroll <= 1) return
      const atStart = track.scrollLeft <= 0
      const atEnd = track.scrollLeft >= maxScroll - 1
      if ((event.deltaY > 0 && atEnd) || (event.deltaY < 0 && atStart)) return
      event.preventDefault()
      track.scrollLeft += event.deltaY
    },
    { passive: false },
  )

  let pressing = false
  let startX = 0
  let startScroll = 0
  let dragged = false

  track.addEventListener('pointerdown', (event: PointerEvent) => {
    if (event.pointerType === 'touch') return
    pressing = true
    dragged = false
    startX = event.clientX
    startScroll = track.scrollLeft
    track.classList.add('is-dragging')
  })

  track.addEventListener('pointermove', (event: PointerEvent) => {
    if (!pressing) return
    const dx = event.clientX - startX
    if (Math.abs(dx) > 4) dragged = true
    if (dragged) {
      event.preventDefault()
      track.scrollLeft = startScroll - dx
    }
  })

  function stopPressing() {
    if (!pressing) return
    pressing = false
    track.classList.remove('is-dragging')
  }
  track.addEventListener('pointerup', stopPressing)
  track.addEventListener('pointerleave', stopPressing)
  track.addEventListener('pointercancel', stopPressing)

  track.addEventListener(
    'click',
    (event: MouseEvent) => {
      if (dragged) {
        event.preventDefault()
        event.stopPropagation()
        dragged = false
      }
    },
    true,
  )
}

function initAll() {
  if (!root.value) return
  root.value.querySelectorAll<HTMLElement>('[data-scroll-track]').forEach(initTrack)
}

onMounted(() => {
  if (props.variant === 'carousel') nextTick(initAll)
})
</script>

<template>
  <div ref="root">
    <div v-for="group in groups" :key="group.category.id" class="products-block">
      <div class="container">
        <div class="products-title">
          <NuxtLink class="blurlink" :to="categoryUrl(group.category.slug)">{{ group.category.title }}</NuxtLink>
        </div>
        <div class="products">
          <div class="product-cards" :data-scroll-track="variant === 'carousel' ? '' : undefined">
            <div class="product-cards-inner">
              <NuxtLink
                v-for="product in group.products"
                :key="product.id"
                class="product"
                :to="productUrl(product.slug)"
              >
                <div class="product-img-block">
                  <img
                    v-if="firstImage(product)"
                    class="product-img"
                    :src="thumbnailUrl(firstImage(product)!.src)"
                    :alt="firstImage(product)!.alt || ''"
                    :loading="variant === 'carousel' ? 'lazy' : undefined"
                    :decoding="variant === 'carousel' ? 'async' : undefined"
                  >
                </div>
                <div class="product-name-block">
                  <p class="product-name">{{ product.title }}</p>
                </div>
              </NuxtLink>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
