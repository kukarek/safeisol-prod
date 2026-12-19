<script setup lang="ts">
import { LOGO_ICON_URL, SITE_URL } from '~/utils/seo'

useSeoMeta({
  title: 'Доставка термочехлов по всей России — сроки и условия | SAFEISOL',
  description:
    'Доставка термочехлов SAFEISOL по всей России транспортными компаниями. Отправка из Москвы, быстрые сроки, надёжная упаковка. Доставка теплоизоляции в любой регион РФ.',
  keywords:
    'доставка термочехлов, доставка теплоизоляции по России, отправка термочехлов, SAFEISOL доставка, транспортировка теплоизоляции',
  robots: 'index, follow',
  ogType: 'website',
  ogTitle: 'Доставка термочехлов по России — SAFEISOL',
  ogDescription: 'Доставка термочехлов SAFEISOL по всей России. Отправка из Москвы.',
  ogUrl: SITE_URL + '/delivery/',
  ogImage: LOGO_ICON_URL,
  ogSiteName: 'SAFEISOL',
  ogLocale: 'ru_RU',
  twitterCard: 'summary',
  twitterTitle: 'Доставка термочехлов по России — SAFEISOL',
  twitterDescription: 'Доставка термочехлов SAFEISOL по всей России. Отправка из Москвы.',
  twitterImage: LOGO_ICON_URL,
})
useCanonicalUrl('/delivery/')
</script>

<template>
  <BreadcrumbsNav :items="[{ title: 'Главная', link: '/' }, { title: 'Доставка', link: '/delivery/' }]" />

  <div class="content">

    <div class="title">
      <div class="container">

        <h1 class="section-title">Доставка</h1>

      </div>
    </div>

    <div class="map">
      <div class="container">

        <div class="map-block">

          <div class="subtitle">По всей России</div>

          <div class="map-image">

            <img src="/static/main/media/map.webp" alt="Карта доставки">

          </div>

          <div class="delivery-company-logo">

            <div class="subtitle">Транспортными компаниями</div>

            <img src="/static/main/media/delivery_companies.webp" alt="Транспортные компании">

          </div>

        </div>

      </div>
    </div>

  </div>
</template>
