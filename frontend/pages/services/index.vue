<script setup lang="ts">
import { serviceUrl } from '~/lib/routes'
import { LOGO_ICON_URL, SITE_URL } from '~/utils/seo'

const content = useContent()

useSeoMeta({
  title: 'Услуги по теплоизоляции оборудования | SAFEISOL',
  description:
    'Услуги по теплоизоляции: расчёт теплопотерь, предпроектное обследование, проектирование, монтаж термочехлов, производство под заказ. Заказать расчёт бесплатно.',
  keywords:
    'расчёт теплопотерь заказать, монтаж теплоизоляции, проектирование теплоизоляции, обследование оборудования, установка термочехлов, теплоизоляционные работы цена',
  robots: 'index, follow',
  ogTitle: 'Услуги по теплоизоляции оборудования — SAFEISOL',
  ogDescription:
    'Расчёт теплопотерь, обследование, проектирование, монтаж термочехлов. Производство под заказ по чертежам.',
  ogImage: LOGO_ICON_URL,
  ogUrl: SITE_URL + '/services/',
  ogType: 'website',
  ogSiteName: 'SAFEISOL',
  ogLocale: 'ru_RU',
  twitterCard: 'summary',
  twitterTitle: 'Услуги по теплоизоляции оборудования — SAFEISOL',
  twitterDescription: 'Расчёт теплопотерь, обследование, проектирование, монтаж термочехлов.',
  twitterImage: LOGO_ICON_URL,
})
useCanonicalUrl('/services/')

const serviceList = {
  '@context': 'https://schema.org',
  '@type': 'Service',
  serviceType: 'Теплоизоляционные работы',
  name: 'Услуги по теплоизоляции промышленного оборудования',
  description:
    'Расчёт теплопотерь, предпроектное обследование, проектирование, монтаж и производство термочехлов',
  url: 'https://safeisol.ru/services/',
  areaServed: { '@type': 'Country', name: 'Россия' },
  provider: { '@type': 'Organization', name: 'SAFEISOL', url: 'https://safeisol.ru' },
}
useJsonLd('services', serviceList)
</script>

<template>
  <BreadcrumbsNav :items="[{ title: 'Главная', link: '/' }, { title: 'Услуги', link: '/services/' }]" />

  <div class="content">
    <div class="container">
      <div class="services-block">
        <h1 class="section-title">Услуги</h1>
        <div class="services">

          <NuxtLink
            v-for="item in content.services"
            :key="item.slug"
            class="service gray"
            :to="serviceUrl(item.slug)"
          >
            <p>{{ item.name }}</p>
          </NuxtLink>
        </div>

      </div>
    </div>

  </div>
</template>
