<script setup lang="ts">
import { serviceUrl } from '~/lib/routes'
import type { BreadcrumbItem } from '~/types/ui'
import { LOGO_ICON_URL, SITE_URL } from '~/utils/seo'

const route = useRoute()
const content = useContent()

const slug = computed(() => String(route.params.slug || ''))
const service = computed(() => content.services.find((item) => item.slug === slug.value))
if (!service.value) {
  throw createError({ statusCode: 404, statusMessage: 'Страница не найдена', fatal: true })
}
const blocks = computed(() => groupContentBlocks(service.value?.content))

const breadcrumbs = computed<BreadcrumbItem[]>(() => {
  const item = service.value
  if (!item) return []
  return [
    { title: 'Главная', link: '/' },
    { title: 'Услуги', link: '/services/' },
    { title: item.name, link: serviceUrl(item.slug) },
  ]
})

watch(service, (value) => {
  if (!value) showError({ statusCode: 404, statusMessage: 'Страница не найдена', fatal: true })
})

useSeoMeta({
  title: () => `${service.value?.name ?? ''} — заказать услугу | SAFEISOL`,
  description: () =>
    `${service.value?.name ?? ''} от SAFEISOL. Профессиональное выполнение работ по теплоизоляции промышленного оборудования. Бесплатный расчёт, гарантия качества.`,
  keywords: () =>
    `${service.value?.name ?? ''}, заказать теплоизоляцию, услуги теплоизоляции, SAFEISOL услуги, теплоизоляционные работы заказать`,
  robots: 'index, follow',
  ogTitle: () => `${service.value?.name ?? ''} — SAFEISOL`,
  ogDescription: () =>
    `${service.value?.name ?? ''}. Профессиональные услуги по теплоизоляции от производителя SAFEISOL.`,
  ogType: 'website',
  ogUrl: () => SITE_URL + serviceUrl(service.value?.slug ?? ''),
  ogSiteName: 'SAFEISOL',
  ogImage: LOGO_ICON_URL,
  ogLocale: 'ru_RU',
  twitterCard: 'summary',
  twitterTitle: () => `${service.value?.name ?? ''} — SAFEISOL`,
  twitterDescription: () =>
    `${service.value?.name ?? ''}. Профессиональные услуги по теплоизоляции.`,
})
useCanonicalUrl(() => serviceUrl(service.value?.slug ?? ''))

const serviceJsonLd = computed(() => {
  const item = service.value
  if (!item) return {}
  return {
    '@context': 'https://schema.org',
    '@type': 'Service',
    name: item.name,
    description: `${item.name} от SAFEISOL. Профессиональное выполнение работ по теплоизоляции.`,
    url: SITE_URL + serviceUrl(item.slug),
    areaServed: { '@type': 'Country', name: 'Россия' },
    provider: { '@type': 'Organization', name: 'SAFEISOL', url: 'https://safeisol.ru' },
  }
})
useJsonLd('service', serviceJsonLd)
</script>

<template>
  <BreadcrumbsNav :items="breadcrumbs" />

  <div class="content">
    <div class="container">
      <h1 class="section-title">{{ service?.name }}</h1>
    </div>
    <div class="container">

      <div class="service-description">
        <ContentBlocks :blocks="blocks" variant="service" />
        <div class="form-button openModalForm"><p>Оставить заявку</p></div>
      </div>

    </div>
    <MobileLeadCta />
  </div>
</template>
