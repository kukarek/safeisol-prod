<script setup lang="ts">
import type { BreadcrumbItem } from '~/types/ui'
import { categoryUrl, productUrl, productsOfCategory } from '~/lib/routes'
import { LOGO_ICON_URL, SITE_URL } from '~/utils/seo'

const route = useRoute()
const content = useContent()

const slug = computed(() => String(route.params.slug || ''))
const category = computed(() => content.categories.find((item) => item.slug === slug.value))
const products = computed(() => (category.value ? productsOfCategory(content, category.value.id) : []))

if (!category.value) {
  throw createError({ statusCode: 404, statusMessage: 'Страница не найдена', fatal: true })
}

watch(category, (value) => {
  if (!value) showError({ statusCode: 404, statusMessage: 'Страница не найдена', fatal: true })
})

/*
 * Any category with exactly one product is a 301 redirect on the legacy site.
 * Direct requests are handled at HTTP level (Nitro route rule locally, Nginx
 * in production); this watcher covers SPA navigations to the same URL.
 */
watch(
  products,
  async (list) => {
    if (list.length === 1) {
      await navigateTo(productUrl(list[0]!.slug), { redirectCode: 301, replace: true })
    }
  },
  { immediate: true },
)

const breadcrumbs = computed<BreadcrumbItem[]>(() => {
  const item = category.value
  if (!item) return []
  return [
    { title: 'Главная', link: '/' },
    { title: 'Каталог', link: '/catalog/' },
    { title: item.title, link: categoryUrl(item.slug) },
  ]
})

useSeoMeta({
  title: () => `${category.value?.title ?? ''} — купить от производителя | SAFEISOL`,
  description: () =>
    `${category.value?.title ?? ''} от производителя SAFEISOL — купить съёмную теплоизоляцию с доставкой по РФ. Расчёт, проектирование, монтаж. Цены на сайте.`,
  keywords: () =>
    `${category.value?.title ?? ''} купить, ${category.value?.title ?? ''} цена, ${category.value?.title ?? ''} от производителя, съёмная теплоизоляция, SAFEISOL`,
  robots: 'index, follow',
  ogTitle: () => `${category.value?.title ?? ''} — купить от производителя | SAFEISOL`,
  ogDescription: () =>
    `${category.value?.title ?? ''} от SAFEISOL. Цена от производителя, расчёт теплопотерь, доставка по РФ.`,
  ogType: 'website',
  ogUrl: () => SITE_URL + categoryUrl(category.value?.slug ?? ''),
  ogImage: LOGO_ICON_URL,
  ogSiteName: 'SAFEISOL',
  ogLocale: 'ru_RU',
  twitterCard: 'summary',
  twitterTitle: () => `${category.value?.title ?? ''} — купить от производителя | SAFEISOL`,
  twitterDescription: () =>
    `${category.value?.title ?? ''} от SAFEISOL. Цена от производителя, доставка по РФ.`,
  twitterImage: LOGO_ICON_URL,
})
useCanonicalUrl(() => categoryUrl(category.value?.slug ?? ''))

const collectionPage = computed(() => {
  const item = category.value
  if (!item) return {}
  return {
    '@context': 'https://schema.org',
    '@type': 'CollectionPage',
    name: `${item.title} — SAFEISOL`,
    description: `${item.title} от производителя SAFEISOL — съёмная теплоизоляция с доставкой по РФ`,
    url: SITE_URL + categoryUrl(item.slug),
    provider: { '@type': 'Organization', name: 'SAFEISOL', url: 'https://safeisol.ru' },
  }
})
useJsonLd('collection', collectionPage)
</script>

<template>
  <BreadcrumbsNav :items="breadcrumbs" />

  <div class="content catalog-grid">

    <ProductStrip
      v-if="category && products.length !== 1"
      :groups="[{ category, products }]"
      variant="tile"
    />

  </div>
</template>
