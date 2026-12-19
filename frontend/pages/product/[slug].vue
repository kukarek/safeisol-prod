<script setup lang="ts">
import type { BreadcrumbItem } from '~/types/ui'
import { categoryUrl, productUrl, productsOfCategory } from '~/lib/routes'
import { LOGO_ICON_URL, SITE_URL, absoluteUrl } from '~/utils/seo'

const route = useRoute()
const content = useContent()
const webp = useWebpPath()
const leadQuestionnaires = useState<Array<{ src: string; name?: string }>>('lead-questionnaires', () => [])

const slug = computed(() => String(route.params.slug || ''))
const product = computed(() => content.products.find((item) => item.slug === slug.value))
const category = computed(() => {
  const item = product.value
  if (!item) return undefined
  return content.categories.find((entry) => String(entry.id) === String(item.category))
})

if (!product.value) {
  throw createError({ statusCode: 404, statusMessage: 'Страница не найдена', fatal: true })
}

const images = computed(() => product.value?.content?.images || [])
const documents = computed(() => product.value?.content?.documents || [])
const tables = computed(() => product.value?.content?.tables || [])
const descriptionBlocks = computed(() => groupContentBlocks(product.value?.content?.description))
const firstImage = computed(() => images.value[0] || null)

/* Legacy checks for the presence of the key, not for a non-empty array. */
const hasTablesKey = computed(
  () => !!product.value?.content && Object.prototype.hasOwnProperty.call(product.value.content, 'tables'),
)
const hasDocumentsKey = computed(
  () => !!product.value?.content && Object.prototype.hasOwnProperty.call(product.value.content, 'documents'),
)

const categoryHasMultipleProducts = computed(
  () => !!category.value && productsOfCategory(content, category.value.id).length > 1,
)

const breadcrumbs = computed<BreadcrumbItem[]>(() => {
  const item = product.value
  if (!item) return []
  const items: BreadcrumbItem[] = [
    { title: 'Главная', link: '/' },
    { title: 'Каталог', link: '/catalog/' },
  ]
  if (category.value && categoryHasMultipleProducts.value) {
    items.push({ title: category.value.title, link: categoryUrl(category.value.slug) })
  }
  items.push({ title: item.title, link: productUrl(item.slug) })
  return items
})

/* --- image selection / lightbox (product.js) --- */
const selectedIndex = ref(0)
const selectedImage = computed(() => images.value[selectedIndex.value] || images.value[0] || null)
const mainImageSrc = computed(() => (selectedImage.value ? mediaUrl(webp(selectedImage.value.src)) : ''))
const mainImageAlt = computed(() => selectedImage.value?.alt || '')

function selectImage(index: number) {
  selectedIndex.value = index
}

const modalVisible = ref(false)
const modalOpacity = ref(0)
const modalSrc = ref('')
const modalAlt = ref('')

function openLightbox() {
  modalSrc.value = mainImageSrc.value
  modalAlt.value = mainImageAlt.value
  modalVisible.value = true
  if (import.meta.client) document.body.classList.add('no-scroll')
  nextTick(() => requestAnimationFrame(() => { modalOpacity.value = 1 }))
}

function closeLightbox(event?: MouseEvent) {
  if (event) {
    const target = event.target as Element | null
    if (event.target !== event.currentTarget && !target?.classList.contains('close')) return
  }
  modalVisible.value = false
  modalOpacity.value = 0
  if (import.meta.client) document.body.classList.remove('no-scroll')
}

const modalStyle = computed(() => ({
  display: modalVisible.value ? 'flex' : 'none',
  opacity: modalOpacity.value,
}))

/* --- tabs (product.js) --- */
const activeTab = ref<'desc' | 'feature' | 'docs'>('desc')

function selectTab(tab: 'desc' | 'feature' | 'docs') {
  activeTab.value = tab
}

function openDocument(doc: { src: string }) {
  window.location.href = documentUrl(doc.src)
}

/* --- product CTA hides when the footer is visible (header.js) --- */
let footerObserver: IntersectionObserver | null = null

function setupFooterObserver() {
  if (!import.meta.client || !('IntersectionObserver' in window)) return
  const cta = document.querySelector('.product-cta')
  const footer = document.querySelector('.footer')
  if (!cta || !footer) return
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
  if (import.meta.client) {
    document.body.classList.remove('is-at-footer')
    document.body.classList.remove('no-scroll')
  }
  leadQuestionnaires.value = []
})

/* Reset page-local state when only the route param changes (SPA reuse). */
watch(product, (value) => {
  if (!value) {
    showError({ statusCode: 404, statusMessage: 'Страница не найдена', fatal: true })
    return
  }
  selectedIndex.value = 0
  activeTab.value = 'desc'
  closeLightbox()
  leadQuestionnaires.value = (value.content?.documents || []).filter((doc) =>
    (doc.name || '').includes('Опросный лист'),
  )
  nextTick(setupFooterObserver)
}, { immediate: true })

useSeoMeta({
  title: () => `${product.value?.title ?? ''} — купить от производителя, цена | SAFEISOL`,
  description: () =>
    `${product.value?.description ?? ''} Цена от производителя, расчёт и доставка по РФ.`,
  keywords: () => {
    const title = product.value?.title ?? ''
    return [product.value?.keywords, `${title} купить`, `${title} цена`].filter(Boolean).join(', ')
  },
  robots: 'index, follow',
  ogType: 'product',
  ogTitle: () => `${product.value?.title ?? ''} — купить от производителя | SAFEISOL`,
  ogDescription: () =>
    `${product.value?.description ?? ''} Цена от производителя, доставка по РФ.`,
  ogUrl: () => absoluteUrl(productUrl(product.value?.slug ?? '')),
  ogSiteName: 'SAFEISOL',
  ogImage: () => (firstImage.value ? absoluteUrl(mediaUrl(firstImage.value.src)) : undefined),
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
  twitterTitle: () => `${product.value?.title ?? ''} — купить от производителя | SAFEISOL`,
  twitterDescription: () =>
    `${product.value?.description ?? ''} Цена от производителя, доставка по РФ.`,
  twitterImage: () => (firstImage.value ? absoluteUrl(mediaUrl(firstImage.value.src)) : undefined),
})
useCanonicalUrl(() => productUrl(product.value?.slug ?? ''))

const productJsonLd = computed(() => {
  const item = product.value
  if (!item) return {}
  return {
    '@context': 'https://schema.org',
    '@type': 'Product',
    name: item.title,
    description: item.description ?? '',
    brand: { '@type': 'Brand', name: 'SAFEISOL' },
    manufacturer: {
      '@type': 'Organization',
      name: 'ООО «Безопасная теплоизоляция»',
      url: 'https://safeisol.ru',
    },
    ...(firstImage.value ? { image: absoluteUrl(mediaUrl(firstImage.value.src)) } : {}),
  }
})
useJsonLd('product', productJsonLd)
</script>

<template>
  <BreadcrumbsNav :items="breadcrumbs" />

  <div class="content">

    <div class="title">
      <div class="container">
        <h1 class="section-title">{{ product?.title }}</h1>
      </div>

    </div>
    <div class="product">
      <div class="container">

        <div class="product-block">
          <div class="product-img-block">
            <div class="mini_imgs">
              <div
                v-for="(image, index) in images"
                :key="index"
                class="mini-img"
                :class="{ selected: selectedIndex === index }"
                @click="selectImage(index)"
              >
                <img :src="thumbnailUrl(image.src)" :alt="image.alt || ''" loading="lazy" decoding="async">
              </div>
            </div>
            <div class="selected_img">
              <img
                v-if="selectedImage"
                id="main-image"
                :src="mainImageSrc"
                :alt="mainImageAlt"
                :title="mainImageAlt"
                @click="openLightbox"
              >
            </div>
          </div>
          <div class="product-desc-block">
            <div class="product-desc">{{ product?.content?.brief_desc }}</div>
            <div class="product-price-note">
              <span class="product-price-label">Стоимость</span>
              <span class="product-price-value">по запросу</span>
            </div>
            <div class="product-cta">
              <div class="form-button openModalForm"><p>Оставить заявку</p></div>
              <a class="product-call" href="tel:+74994992127">
                <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 14 14" aria-hidden="true">
                  <path d="M14,11.052a0.5,0.5,0,0,0-.03-0.209,1.758,1.758,0,0,0-.756-0.527C12.65,10,12.073,9.69,11.515,9.363a2.047,2.047,0,0,0-.886-0.457c-0.607,0-1.493,1.8-2.031,1.8a2.138,2.138,0,0,1-.856-0.388A9.894,9.894,0,0,1,3.672,6.253,2.134,2.134,0,0,1,3.283,5.4c0-.536,1.8-1.421,1.8-2.027a2.045,2.045,0,0,0-.458-0.885C4.3,1.932,3.99,1.355,3.672.789A1.755,1.755,0,0,0,3.144.034,0.5,0.5,0,0,0,2.935,0,4.427,4.427,0,0,0,1.551.312,2.62,2.62,0,0,0,.5,1.524,3.789,3.789,0,0,0-.011,3.372a7.644,7.644,0,0,0,.687,2.6A9.291,9.291,0,0,0,1.5,7.714a16.783,16.783,0,0,0,4.778,4.769,9.283,9.283,0,0,0,1.742.825,7.673,7.673,0,0,0,2.608.686,3.805,3.805,0,0,0,1.851-.507,2.62,2.62,0,0,0,1.214-1.052A4.418,4.418,0,0,0,14,11.052Z"></path>
                </svg>
                +7 (499) 499-21-27
              </a>
            </div>
          </div>
        </div>
      </div>
      <div class="product-navbar">
        <div class="container">
          <div class="product-navbar-block">
            <ul class="product-navbar-ul">
              <li id="navbar-desc" class="product-navbar-li">
                <a href="#" :class="activeTab === 'desc' ? 'selected' : 'navbar-link'" @click.prevent="selectTab('desc')">ОПИСАНИЕ</a>
              </li>
              <li v-if="hasTablesKey" id="navbar-feature" class="product-navbar-li">
                <a href="#" :class="activeTab === 'feature' ? 'selected' : 'navbar-link'" @click.prevent="selectTab('feature')">ХАРАКТЕРИСТИКИ</a>
              </li>
              <li v-if="hasDocumentsKey" id="navbar-docs" class="product-navbar-li">
                <a href="#" :class="activeTab === 'docs' ? 'selected' : 'navbar-link'" @click.prevent="selectTab('docs')">ДОКУМЕНТЫ</a>
              </li>
            </ul>
          </div>
        </div>
      </div>

      <div class="container">

        <div v-show="activeTab === 'desc'" id="content-desc" class="product-full-description">
          <ContentBlocks :blocks="descriptionBlocks" variant="product" />
        </div>

      </div>
      <div class="container">

        <div v-show="activeTab === 'feature'" id="content-feature" class="feature">
          <table>
            <tbody>
              <template v-for="(table, tableIndex) in tables" :key="tableIndex">
                <tr>
                  <td colspan="2" style="font-weight: bold; background: white; color: var(--dark_gray);">
                    {{ table.header }}
                  </td>
                </tr>
                <tr v-for="(row, rowIndex) in table.rows || []" :key="rowIndex">
                  <td v-for="(cell, cellIndex) in row" :key="cellIndex">{{ cell }}</td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>

      </div>
      <div class="container">

        <div v-show="activeTab === 'docs'" id="content-docs" class="docs">
          <div v-for="doc in documents" :key="doc.src" class="document" @click="openDocument(doc)">

            <div class="doc-ico">
              <svg
                class="doc-ico"
                xmlns="http://www.w3.org/2000/svg"
                width="50"
                height="60"
                viewBox="0 0 24 24"
                fill="none"
                stroke="gray"
                stroke-width="1"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6z" />
                <line x1="14" y1="2" x2="14" y2="8" />
                <line x1="9" y1="12" x2="15" y2="12" />
                <line x1="9" y1="16" x2="15" y2="16" />
              </svg>
            </div>

            <div class="doc-info">
              <p class="name">{{ doc.name }}</p>
              <p class="format">Формат: {{ doc.format }}</p>
              <p class="size">Размер: {{ doc.size }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>

  </div>

  <div id="modal" class="modal" :style="modalStyle" @click="closeLightbox">
    <button type="button" class="lightbox-close close" aria-label="Закрыть просмотр" @click="closeLightbox">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>
    </button>
    <div class="modal-content" @click="closeLightbox">
      <img id="modal-image" class="modal-image" :src="modalSrc || undefined" :alt="modalAlt || undefined" :title="modalAlt || undefined" @click="closeLightbox">
    </div>
  </div>
</template>