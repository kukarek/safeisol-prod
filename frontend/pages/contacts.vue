<script setup lang="ts">
import { LOGO_ICON_URL, SITE_URL } from '~/utils/seo'

useSeoMeta({
  title: 'Контакты ООО «Безопасная теплоизоляция» | SAFEISOL',
  description:
    'Контакты производителя термочехлов SAFEISOL. Телефон +7 (499) 499-21-27, email sale@safeisol.ru. Москва, Варшавское шоссе. Бесплатная консультация и расчёт.',
  keywords:
    'SAFEISOL контакты, безопасная теплоизоляция телефон, заказать термочехлы Москва, производитель теплоизоляции контакты, купить термочехлы телефон',
  robots: 'index, follow',
  ogType: 'website',
  ogTitle: 'Контакты SAFEISOL — телефон, email, адрес',
  ogDescription: 'Контакты производителя термочехлов SAFEISOL. +7 (499) 499-21-27.',
  ogUrl: SITE_URL + '/contacts/',
  ogImage: LOGO_ICON_URL,
  ogSiteName: 'SAFEISOL',
  ogLocale: 'ru_RU',
  twitterCard: 'summary',
  twitterTitle: 'Контакты SAFEISOL — телефон, email, адрес',
  twitterDescription: 'Контакты производителя термочехлов SAFEISOL. +7 (499) 499-21-27.',
  twitterImage: LOGO_ICON_URL,
})
useCanonicalUrl('/contacts/')

const localBusiness = {
  '@context': 'https://schema.org',
  '@type': 'LocalBusiness',
  name: 'ООО «Безопасная теплоизоляция»',
  image: LOGO_ICON_URL,
  url: 'https://safeisol.ru',
  telephone: '+7-499-499-21-27',
  email: 'sale@safeisol.ru',
  address: {
    '@type': 'PostalAddress',
    streetAddress: 'Варшавское шоссе д.125 стр. 1',
    addressLocality: 'Москва',
    postalCode: '117587',
    addressCountry: 'RU',
  },
  openingHoursSpecification: [
    {
      '@type': 'OpeningHoursSpecification',
      dayOfWeek: ['Monday', 'Tuesday', 'Wednesday', 'Thursday'],
      opens: '09:00',
      closes: '18:00',
    },
    {
      '@type': 'OpeningHoursSpecification',
      dayOfWeek: 'Friday',
      opens: '09:00',
      closes: '17:00',
    },
  ],
}
useJsonLd('local-business', localBusiness)
</script>

<template>
  <BreadcrumbsNav :items="[{ title: 'Главная', link: '/' }, { title: 'Контакты', link: '/contacts/' }]" />

  <div class="content">

    <div class="title">

      <div class="container">
        <h1 class="section-title">Контакты</h1>
      </div>

    </div>

    <div class="contacts-section">

      <div class="container">

        <div class="contacts-block">

          <div class="contact-card contact-card--lead">
            <p class="contact-card__label">Компания</p>
            <p class="contact-card__value contact-card__value--big">ООО «Безопасная теплоизоляция»</p>
            <p class="contact-card__note">Полную информацию об услугах и товарах можно получить по электронному адресу или по телефону.</p>
          </div>

          <div class="contacts-main">

            <div class="contacts-cards">

              <div class="contacts-row contacts-row--eq">

                <div class="contact-card">
                  <span class="contact-card__icon" aria-hidden="true">
                    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0Z" /><circle cx="12" cy="10" r="3" /></svg>
                  </span>
                  <p class="contact-card__label">Адрес</p>
                  <p class="contact-card__value">117587, г. Москва,<br>Варшавское шоссе,<br>д. 125, стр. 1</p>
                  <a class="contact-card__note contact-card__note--link" href="https://yandex.ru/maps/-/CHq6mYkC" target="_blank" rel="noopener">Показать на карте</a>
                </div>

                <div class="contact-card">
                  <span class="contact-card__icon" aria-hidden="true">
                    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.2a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2Z" /></svg>
                  </span>
                  <p class="contact-card__label">Телефон</p>
                  <a class="contact-card__value contact-card__value--link" href="tel:+74994992127">+7 (499) 499-21-27</a>
                  <p class="contact-card__note">Бесплатный звонок по России</p>
                </div>

              </div>

              <div class="contacts-row contacts-row--wide">

                <div class="contact-card">
                  <span class="contact-card__icon" aria-hidden="true">
                    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="2" /><path d="m2 7 10 6 10-6" /></svg>
                  </span>
                  <p class="contact-card__label">Электронная почта</p>
                  <ul class="contact-list">
                    <li><span>Отдел продаж</span><a href="mailto:sale@safeisol.ru">sale@safeisol.ru</a></li>
                    <li><span>Технический отдел</span><a href="mailto:service@safeisol.ru">service@safeisol.ru</a></li>
                    <li><span>Бухгалтерия</span><a href="mailto:fin@safeisol.ru">fin@safeisol.ru</a></li>
                  </ul>
                </div>

                <div class="contact-card">
                  <span class="contact-card__icon" aria-hidden="true">
                    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg>
                  </span>
                  <p class="contact-card__label">Часы работы</p>
                  <p class="contact-card__value">пн–чт 9:00–18:00<br>пт 9:00–17:00</p>
                  <p class="contact-card__note">сб, вс — выходной</p>
                </div>

              </div>

            </div>

            <div class="location">
              <div style="position:relative;overflow:hidden;"><a href="https://yandex.ru/maps/213/moscow/?utm_medium=mapframe&amp;utm_source=maps" style="color:#eee;font-size:12px;position:absolute;top:0px;">Москва</a><a href="https://yandex.ru/maps/213/moscow/house/varshavskoye_shosse_125s1/Z04YcAVgTEQHQFtvfXpzdnplZQ==/?ll=37.622530%2C55.626567&amp;utm_medium=mapframe&amp;utm_source=maps&amp;z=16.76" style="color:#eee;font-size:12px;position:absolute;top:14px;">Яндекс Карты</a><iframe src="https://yandex.ru/map-widget/v1/?ll=37.622530%2C55.626567&amp;mode=whatshere&amp;whatshere%5Bpoint%5D=37.621056%2C55.628476&amp;whatshere%5Bzoom%5D=17&amp;z=16.76" width="560" height="400" frameborder="1" allowfullscreen="true" style="position:relative;"></iframe></div>
            </div>

          </div>
        </div>
      </div>

    </div>

  </div>
</template>
