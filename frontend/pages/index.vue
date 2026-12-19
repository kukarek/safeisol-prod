<script setup lang="ts">
import { productsOfCategory } from '~/lib/routes'
import { LOGO_ICON_URL, SITE_URL } from '~/utils/seo'

const content = useContent()
const groups = content.categories.map((category) => ({
  category,
  products: productsOfCategory(content, category.id),
}))

useSeoMeta({
  title: 'Термочехлы SAFEISOL — купить съёмную теплоизоляцию от производителя | Москва',
  description:
    'Производство съёмных термочехлов SAFEISOL для арматуры, КИПиА, фланцев, турбин. Цена от производителя, расчёт теплопотерь, монтаж, доставка по РФ. 10 лет опыта, 1000+ проектов.',
  keywords:
    'термочехлы купить, съёмная теплоизоляция, термочехлы для арматуры цена, теплоизоляция КИПиА, термочехлы от производителя, теплоизоляция трубопроводов, утепление арматуры, теплоизоляция фланцев, термочехлы Москва, SAFEISOL',
  robots: 'index, follow',
  ogType: 'website',
  ogTitle: 'Термочехлы SAFEISOL — съёмная теплоизоляция от производителя',
  ogDescription:
    'Производство термочехлов для арматуры, КИПиА, фланцев, турбин. Цена от производителя, расчёт, монтаж, доставка по РФ.',
  ogUrl: SITE_URL + '/',
  ogSiteName: 'SAFEISOL — Безопасная теплоизоляция',
  ogLocale: 'ru_RU',
  ogImage: LOGO_ICON_URL,
  twitterCard: 'summary',
  twitterTitle: 'Термочехлы SAFEISOL — съёмная теплоизоляция от производителя',
  twitterDescription:
    'Производство термочехлов для арматуры, КИПиА, фланцев, турбин. Цена от производителя, доставка по РФ.',
  twitterImage: LOGO_ICON_URL,
})
useCanonicalUrl('/')

const organization = {
  '@context': 'https://schema.org',
  '@type': 'Organization',
  name: 'ООО «Безопасная теплоизоляция»',
  alternateName: 'SAFEISOL',
  url: 'https://safeisol.ru',
  logo: LOGO_ICON_URL,
  description:
    'Производитель съёмных теплоизоляционных чехлов (термочехлов) SAFEISOL для запорной арматуры, КИПиА, фланцевых соединений, паровых и газовых турбин. Более 10 лет на рынке, свыше 1000 реализованных проектов.',
  foundingDate: '2015',
  numberOfEmployees: { '@type': 'QuantitativeValue', minValue: 10, maxValue: 50 },
  areaServed: { '@type': 'Country', name: 'Россия' },
  knowsAbout: [
    'съёмная теплоизоляция',
    'термочехлы',
    'теплоизоляция арматуры',
    'взрывозащищённые термочехлы',
    'огнестойкие термочехлы',
  ],
  contactPoint: {
    '@type': 'ContactPoint',
    telephone: '+7-499-499-21-27',
    contactType: 'sales',
    email: 'sale@safeisol.ru',
    areaServed: 'RU',
    availableLanguage: 'Russian',
  },
  address: {
    '@type': 'PostalAddress',
    streetAddress: 'Варшавское шоссе д.125 стр. 1',
    addressLocality: 'Москва',
    postalCode: '117587',
    addressCountry: 'RU',
  },
  sameAs: [],
}
const website = {
  '@context': 'https://schema.org',
  '@type': 'WebSite',
  name: 'SAFEISOL — Безопасная теплоизоляция',
  url: 'https://safeisol.ru',
}
const faq = {
  '@context': 'https://schema.org',
  '@type': 'FAQPage',
  mainEntity: [
    {
      '@type': 'Question',
      name: 'Что такое съёмная теплоизоляция?',
      acceptedAnswer: {
        '@type': 'Answer',
        text: 'Съёмная теплоизоляция (термочехлы) — это многоразовые теплоизоляционные конструкции, которые надеваются на арматуру, фланцы, КИПиА и другое оборудование. В отличие от традиционной изоляции, термочехлы можно быстро снять для обслуживания и установить обратно.',
      },
    },
    {
      '@type': 'Question',
      name: 'Какой диапазон рабочих температур у термочехлов SAFEISOL?',
      acceptedAnswer: {
        '@type': 'Answer',
        text: 'Термочехлы SAFEISOL работают в диапазоне от −60°C до +900°C в зависимости от типа изделия и применяемых материалов. Для взрывозащищённых термочехлов SAFEISOL Ex диапазон составляет от −60°C до +80°C.',
      },
    },
    {
      '@type': 'Question',
      name: 'Как заказать термочехлы SAFEISOL?',
      acceptedAnswer: {
        '@type': 'Answer',
        text: 'Оставьте заявку на сайте или позвоните по телефону +7 (499) 499-21-27. Специалисты проведут предпроектное обследование, выполнят расчёт теплопотерь, разработают проект и изготовят термочехлы. Доставка по всей России.',
      },
    },
    {
      '@type': 'Question',
      name: 'Какие отрасли используют термочехлы SAFEISOL?',
      acceptedAnswer: {
        '@type': 'Answer',
        text: 'Термочехлы SAFEISOL применяются в нефтегазовой, химической, нефтехимической промышленности, энергетике, теплоснабжении, пищевой промышленности и фармацевтической логистике.',
      },
    },
  ],
}
useJsonLd('organization', organization)
useJsonLd('website', website)
useJsonLd('faq', faq)
</script>

<template>
  <div class="content">

    <div class="main-block">
      <div class="main-slide">

        <div class="main-text">
          <h1 class="main-title">Согреем ваши инвестиции</h1>
        </div>
      </div>

    </div>

    <div class="div-for-indent">
      <ProductStrip :groups="groups" variant="carousel" />
    </div>

    <div class="about-block">
      <div class="container">
        <div class="about-title"><NuxtLink class="blurlink" to="/about/">О компании</NuxtLink></div>
        <div class="about-text">Наша филосовия - помогать решать сложные проблемы! Простота и легкость в общении и обмене информацией! Мы не смотрим на конкурентов, Мы их уважаем, Мы смотрим в будущее и Мы смотрим на заказчиков, дабы удовлетворить их потребности!  Вы покупаете теплоизоляцию, а не сложные технологические комплексы, и мы это понимаем! Вы инвестируете, Мы согреем ваши инвестиции.</div>
      </div>
    </div>

  </div>
</template>
