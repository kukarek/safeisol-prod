<script setup lang="ts">
import type { Project } from '~/types/content'
import { PAGE_ELLIPSIS, paginate } from '~/utils/pagination'
import { LOGO_ICON_URL, SITE_URL } from '~/utils/seo'

const content = useContent()
const route = useRoute()
const webp = useWebpPath()

const paged = computed(() => paginate(content.projects, route.query.page, 8))

useSeoMeta({
  title: 'Выполненные проекты по теплоизоляции | SAFEISOL',
  description:
    'Более 1000 реализованных проектов по теплоизоляции оборудования. Термочехлы SAFEISOL для нефтегазовой, химической, энергетической промышленности. Фото выполненных работ.',
  keywords:
    'выполненные проекты теплоизоляция, примеры работ термочехлы, портфолио SAFEISOL, реализованные проекты изоляция, теплоизоляция промышленного оборудования',
  robots: 'index, follow',
  ogType: 'website',
  ogTitle: 'Выполненные проекты по теплоизоляции — SAFEISOL',
  ogDescription: '1000+ реализованных проектов. Термочехлы SAFEISOL для промышленности.',
  ogUrl: SITE_URL + '/complete_projects/',
  ogImage: LOGO_ICON_URL,
  ogSiteName: 'SAFEISOL',
  ogLocale: 'ru_RU',
  twitterCard: 'summary',
  twitterTitle: 'Выполненные проекты по теплоизоляции — SAFEISOL',
  twitterDescription: '1000+ реализованных проектов. Термочехлы SAFEISOL для промышленности.',
  twitterImage: LOGO_ICON_URL,
})
useCanonicalUrl('/complete_projects/')

const collectionPage = {
  '@context': 'https://schema.org',
  '@type': 'CollectionPage',
  name: 'Выполненные проекты по теплоизоляции — SAFEISOL',
  description:
    'Более 1000 реализованных проектов по теплоизоляции оборудования термочехлами SAFEISOL',
  url: 'https://safeisol.ru/complete_projects/',
  provider: {
    '@type': 'Organization',
    name: 'SAFEISOL',
    url: 'https://safeisol.ru',
  },
}
useJsonLd('collection-projects', collectionPage)

/* Full-size file: legacy webp filter picks the sibling .webp when it exists. */
function fullImageUrl(imagePath: string): string {
  return '/static/main/media/' + webp(`complete projects/${imagePath}`)
}

/* Lightbox, ported from complete_projects.js */
const modalVisible = ref(false)
const modalOpacity = ref(0)
const modalSrc = ref('')

function openModal(project: Project) {
  modalSrc.value = fullImageUrl(project.image_path)
  modalVisible.value = true
  document.body.classList.add('no-scroll')
  nextTick(() => requestAnimationFrame(() => { modalOpacity.value = 1 }))
}

function closeModal() {
  modalVisible.value = false
  modalOpacity.value = 0
  document.body.classList.remove('no-scroll')
}

const modalStyle = computed(() => ({
  display: modalVisible.value ? 'flex' : 'none',
  opacity: modalOpacity.value,
}))

// Legacy pagination was a full reload: new page starts at the top, lightbox closed.
watch(
  () => paged.value.page,
  async () => {
    closeModal()
    await nextTick()
    if (import.meta.client) window.scrollTo(0, 0)
  },
)

onBeforeUnmount(() => {
  document.body.classList.remove('no-scroll')
})
</script>

<template>
  <BreadcrumbsNav
    :items="[
      { title: 'Главная', link: '/' },
      { title: 'Выполненные проекты', link: '/complete_projects/' },
    ]"
  />

  <div class="content">

    <div class="container projects-head">
      <h1 class="section-title">Выполненные проекты</h1>

      <nav v-if="paged.numPages > 1" class="pager" aria-label="Страницы выполненных проектов">
        <NuxtLink
          v-if="paged.hasPrevious"
          class="pager__arrow"
          :to="{ path: '/complete_projects/', query: { page: paged.previousPage } }"
          aria-label="Предыдущая страница"
        >&lsaquo;</NuxtLink>
        <template v-for="(entry, index) in paged.pageRange" :key="index">
          <span v-if="entry === PAGE_ELLIPSIS" class="pager__dots">&hellip;</span>
          <span v-else-if="entry === paged.page" class="pager__page is-active">{{ entry }}</span>
          <NuxtLink v-else class="pager__page" :to="{ path: '/complete_projects/', query: { page: entry } }">{{ entry }}</NuxtLink>
        </template>
        <NuxtLink
          v-if="paged.hasNext"
          class="pager__arrow"
          :to="{ path: '/complete_projects/', query: { page: paged.nextPage } }"
          aria-label="Следующая страница"
        >&rsaquo;</NuxtLink>
      </nav>
    </div>

    <div class="container tile_goods">
      <div v-for="project in paged.items" :key="project.id" class="product">
        <div class="product-img-block">
          <img
            class="product-img"
            :src="projectThumbnailUrl(project.image_path)"
            :data-file="fullImageUrl(project.image_path)"
            :alt="project.name"
            loading="lazy"
            decoding="async"
            @click="openModal(project)"
          >
        </div>
      </div>
    </div>
  </div>

  <div id="modal" class="modal" :style="modalStyle" @click.self="closeModal">
    <button type="button" class="lightbox-close close" aria-label="Закрыть просмотр" @click="closeModal">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>
    </button>
    <div class="modal-content">
      <img id="modalImage" class="modal-image zoomable" :src="modalSrc || undefined">
    </div>
  </div>
</template>
