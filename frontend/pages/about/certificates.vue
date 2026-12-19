<script setup lang="ts">
import type { Certificate } from '~/types/content'
import { LOGO_ICON_URL, SITE_URL } from '~/utils/seo'

const content = useContent()

useSeoMeta({
  title: 'Сертификаты качества термочехлов | SAFEISOL',
  description:
    'Сертификаты качества термочехлов SAFEISOL. Соответствие ГОСТ, ТУ 5760-001-44498679-2015, ТУ 5760-002-44498679-2017. Сертифицированное взрывозащищённое оборудование.',
  keywords:
    'сертификаты термочехлы, ГОСТ теплоизоляция, сертификат SAFEISOL, ТУ термочехлы, сертификат взрывозащита, качество теплоизоляции',
  robots: 'index, follow',
  ogType: 'website',
  ogTitle: 'Сертификаты качества термочехлов | SAFEISOL',
  ogDescription: 'Сертификаты соответствия ГОСТ, ТУ для термочехлов SAFEISOL.',
  ogUrl: SITE_URL + '/about/certificates/',
  ogSiteName: 'SAFEISOL',
  ogLocale: 'ru_RU',
  ogImage: LOGO_ICON_URL,
  twitterCard: 'summary',
  twitterTitle: 'Сертификаты качества термочехлов | SAFEISOL',
  twitterDescription: 'Сертификаты ГОСТ, ТУ для термочехлов SAFEISOL.',
  twitterImage: LOGO_ICON_URL,
})
useCanonicalUrl('/about/certificates/')

/* Lightbox + hold-to-zoom/pan, ported from certificates.js */
const modalVisible = ref(false)
const modalOpened = ref(false)
const modalSrc = ref('')
const modalImageEl = ref<HTMLImageElement | null>(null)
const imageStyle = ref<Record<string, string>>({})
let isZooming = false
let initialMouseY = 0
let initialTop = 0
let closeTimer: ReturnType<typeof setTimeout> | null = null

function setImageStyleForViewport() {
  if (typeof window !== 'undefined' && window.matchMedia('(max-width: 990px)').matches) {
    imageStyle.value = {}
  } else {
    imageStyle.value = {
      transform: 'scale(1) translate(-50%, -50%)',
      position: 'absolute',
      top: '50%',
      left: '50%',
      transformOrigin: 'center center',
    }
  }
}

function openModal(cert: Certificate) {
  if (closeTimer) {
    clearTimeout(closeTimer)
    closeTimer = null
  }
  modalSrc.value = certificateUrl(cert.title)
  setImageStyleForViewport()
  isZooming = false
  modalVisible.value = true
  document.body.classList.add('no-scroll')
  nextTick(() => requestAnimationFrame(() => { modalOpened.value = true }))
}

function closeModal(event?: MouseEvent) {
  if (event) {
    const target = event.target as Element | null
    if (event.target !== event.currentTarget && !target?.classList.contains('close')) return
  }
  modalOpened.value = false
  isZooming = false
  document.body.classList.remove('no-scroll')
  if (closeTimer) clearTimeout(closeTimer)
  closeTimer = setTimeout(() => {
    modalVisible.value = false
    closeTimer = null
  }, 300)
}

function onMouseDown(event: MouseEvent) {
  if (!modalVisible.value || isZooming) return
  if (window.matchMedia('(max-width: 990px)').matches) return
  const img = modalImageEl.value
  const target = event.target as Element | null
  if (!img || !target) return
  isZooming = true
  event.preventDefault()
  initialMouseY = event.clientY
  const rect = target.getBoundingClientRect()
  initialTop = img.getBoundingClientRect().top
  const xPercent = ((event.clientX - rect.left) / rect.width) * 100
  const yPercent = ((event.clientY - rect.top) / rect.height) * 100
  imageStyle.value = {
    ...imageStyle.value,
    transformOrigin: `${xPercent}% ${yPercent}%`,
    transform: 'scale(2) translate(-25%, -25%)',
  }
}

function onMouseMove(event: MouseEvent) {
  if (!isZooming) return
  const offsetY = event.clientY - initialMouseY
  imageStyle.value = { ...imageStyle.value, top: `${initialTop + offsetY * 2 + 350}px` }
}

function onMouseUp() {
  if (!isZooming) return
  imageStyle.value = {
    ...imageStyle.value,
    transform: 'scale(1) translate(-50%, -50%)',
    top: '50%',
  }
  isZooming = false
}

onMounted(() => {
  document.addEventListener('mousemove', onMouseMove)
  document.addEventListener('mouseup', onMouseUp)
})

onBeforeUnmount(() => {
  document.removeEventListener('mousemove', onMouseMove)
  document.removeEventListener('mouseup', onMouseUp)
  if (closeTimer) clearTimeout(closeTimer)
  document.body.classList.remove('no-scroll')
})

const modalStyle = computed(() => ({
  display: modalVisible.value ? 'flex' : 'none',
  opacity: modalOpened.value ? 1 : 0,
}))
</script>

<template>
  <BreadcrumbsNav
    :items="[
      { title: 'Главная', link: '/' },
      { title: 'О компании', link: '/about/' },
      { title: 'Сертификаты', link: '/about/certificates/' },
    ]"
  />
  <div class="content">
    <div class="container">
      <h1 class="section-title">Сертификаты</h1>
    </div>
    <div class="container">
      <div class="main">
        <div class="about-side-bar">
          <div class="sidebar-item" data-content="about">
            <NuxtLink to="/about/">О компании</NuxtLink>
            <span class="icon">&gt;</span>
          </div>
          <div class="sidebar-item selected" data-content="certificates">
            <NuxtLink to="/about/certificates/" @click.prevent>Сертификаты</NuxtLink>
            <span class="icon">&gt;</span>
          </div>
        </div>

        <div id="certificates" class="about-content">
          <div class="certificates-content">
            <img
              v-for="cert in content.certificates"
              :key="cert.id"
              :src="certificateUrl(cert.title)"
              :width="cert.width || undefined"
              :height="cert.height || undefined"
              @click="openModal(cert)"
            >
          </div>
        </div>
      </div>
    </div>
  </div>

  <div id="modal" class="modal" :style="modalStyle" @click="closeModal">
    <button type="button" class="lightbox-close close" aria-label="Закрыть просмотр" @click="closeModal">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>
    </button>
    <div class="modal-content" @click="closeModal">
      <img
        id="modalImage"
        ref="modalImageEl"
        class="modal-image zoomable"
        :src="modalSrc || undefined"
        :style="imageStyle"
        @mousedown="onMouseDown"
      >
    </div>
  </div>
</template>