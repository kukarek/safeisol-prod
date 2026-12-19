<script setup lang="ts">
import { productsOfCategory } from '~/lib/routes'
import { SITE_URL } from '~/utils/seo'

const content = useContent()
const groups = content.categories.map((category) => ({
  category,
  products: productsOfCategory(content, category.id),
}))

useSeoMeta({
  title: 'Каталог термочехлов и теплоизоляционной продукции | SAFEISOL',
  description:
    'Каталог термочехлов SAFEISOL: съёмная теплоизоляция для арматуры, КИПиА, фланцев, турбин. Взрывозащищённые, огнестойкие, логистические термочехлы. Цены от производителя.',
  keywords:
    'каталог термочехлов, термочехлы SAFEISOL купить, теплоизоляция арматуры каталог, взрывозащищённые термочехлы, огнестойкие термочехлы, термочехлы для логистики, съёмная изоляция цена',
  author: 'ООО «Безопасная теплоизоляция»',
  robots: 'index, follow',
  ogType: 'website',
  ogTitle: 'Каталог термочехлов SAFEISOL — цены от производителя',
  ogDescription:
    'Съёмная теплоизоляция для арматуры, КИПиА, фланцев, турбин. Взрывозащищённые, огнестойкие, логистические термочехлы.',
  ogImage: SITE_URL + '/static/logo.webp',
  ogUrl: SITE_URL + '/catalog/',
  ogSiteName: 'SAFEISOL',
  ogLocale: 'ru_RU',
  twitterCard: 'summary',
  twitterTitle: 'Каталог термочехлов SAFEISOL — цены от производителя',
  twitterDescription: 'Съёмная теплоизоляция для арматуры, КИПиА, фланцев, турбин.',
})
useCanonicalUrl('/catalog/')

const collectionPage = {
  '@context': 'https://schema.org',
  '@type': 'CollectionPage',
  name: 'Каталог термочехлов SAFEISOL',
  description:
    'Каталог съёмной теплоизоляции: термочехлы для арматуры, КИПиА, фланцев, турбин',
  url: 'https://safeisol.ru/catalog/',
  provider: {
    '@type': 'Organization',
    name: 'SAFEISOL',
    url: 'https://safeisol.ru',
  },
}
useJsonLd('collection', collectionPage)
</script>

<template>
  <BreadcrumbsNav :items="[{ title: 'Главная', link: '/' }, { title: 'Каталог', link: '/catalog/' }]" />

  <div class="content catalog-grid">

    <ProductStrip :groups="groups" variant="tile" />

  </div>
</template>
