<script setup lang="ts">
import { LOGO_ICON_URL, ORG_NAME, SITE_URL } from '~/utils/seo'

useSeoMeta({
  title: 'О компании «Безопасная теплоизоляция» — производитель термочехлов | SAFEISOL',
  description:
    'ООО «Безопасная теплоизоляция» — производитель термочехлов SAFEISOL. 10 лет на рынке, 1000+ проектов. Собственное производство в Москве, полный цикл от расчёта до монтажа.',
  keywords:
    'безопасная теплоизоляция производитель, SAFEISOL компания, производство термочехлов Москва, завод теплоизоляции, съёмная теплоизоляция производитель',
  author: 'ООО «Безопасная теплоизоляция»',
  robots: 'index, follow',
  ogType: 'website',
  ogTitle: 'О компании SAFEISOL — производитель термочехлов с 2015 года',
  ogDescription:
    'Собственное производство в Москве. 1000+ реализованных проектов. Полный цикл: расчёт, проектирование, изготовление, монтаж.',
  ogImage: SITE_URL + '/static/logo.webp',
  ogUrl: SITE_URL + '/about/',
  ogSiteName: 'SAFEISOL',
  ogLocale: 'ru_RU',
  twitterCard: 'summary',
  twitterTitle: 'О компании SAFEISOL — производитель термочехлов',
  twitterDescription: 'Собственное производство в Москве. 1000+ реализованных проектов.',
  twitterImage: LOGO_ICON_URL,
})
useCanonicalUrl('/about/')

const aboutPage = {
  '@context': 'https://schema.org',
  '@type': 'AboutPage',
  name: 'О компании SAFEISOL',
  description: 'Производитель термочехлов SAFEISOL. 10 лет на рынке, 1000+ проектов.',
  url: 'https://safeisol.ru/about/',
  mainEntity: {
    '@type': 'Organization',
    name: ORG_NAME,
    alternateName: 'SAFEISOL',
    url: 'https://safeisol.ru',
    foundingDate: '2015',
    areaServed: { '@type': 'Country', name: 'Россия' },
  },
}
useJsonLd('about', aboutPage)
</script>

<template>
  <BreadcrumbsNav :items="[{ title: 'Главная', link: '/' }, { title: 'О компании', link: '/about/' }]" />
  <div class="content">
    <div class="container">
      <h1 class="section-title">О компании</h1>
    </div>
    <div class="container">
      <div class="main">
        <div class="about-side-bar">
          <div class="sidebar-item selected" data-content="about">
            <NuxtLink to="/about/" @click.prevent>О компании</NuxtLink>
            <span class="icon">&gt;</span>
          </div>
          <div class="sidebar-item" data-content="certificates">
            <NuxtLink to="/about/certificates/">Сертификаты</NuxtLink>
            <span class="icon">&gt;</span>
          </div>
        </div>

        <div id="about" class="about-content">

          <div class="text-card text-card--lead">
            <p class="subtitle">ООО «Безопасная теплоизоляция» это организация основанная на принципах педантичности, бережливого производства, систем управления персоналом и МТС.</p>
          </div>

          <div class="text-card">
            <p>Особенное внимание к качеству для нас это:</p>
            <ul>
              <li>Качество работающих специалистов;</li>
              <li>Качество межличностного общения внутри компании и с клиентами;</li>
              <li>Качество передачи ценной рабочей информации для грамотной проработки;</li>
              <li>Качественная производимая продукция.</li>
            </ul>
          </div>

          <div class="text-card">
            <p>Мы предлагаем широкий выбор термочехлов SAFEISOL (СЭЙФИЗОЛ) для решения обогрева и изоляции производственного оборудования, узлов или исполнительных механизмов а также пищевой логистики. Наши специалисты знают о термочехлах все и с удовольствием делятся своими знаниями для Вашей экономии, экономии сил, экономии времени и самое главное, экономии денежных средств! Если Вы ищите возможности экономии финансов в производстве, в коммунальном строительстве или в теплосети, то самое время начать с теплоизоляции, предлагаемую нашей компанией!</p>
          </div>

          <div class="stats-container">
            <div class="stats-grid">
              <div class="stats-item">
                <p class="stats-number">
                  <span class="stats-symbol">&gt;</span>10
                </p>
                <p class="stats-title">лет</p>
                <p class="stats-subtitle">на рынке</p>
              </div>
              <div class="stats-item">
                <p class="stats-number">
                  <span class="stats-symbol">&gt;</span>1000
                </p>
                <p class="stats-title">выполненных</p>
                <p class="stats-subtitle">проектов</p>
              </div>
            </div>
          </div>

          <div class="text-card">
            <p>В процессе строительства и в период эксплуатации зданий мы часто задумываемся об охране труда и технике безопасности. И именно в это время Вам как никогда помогут наши огнезащитные шторы для ведения безопасных огневых работ! Защитите свое имущество, защитите своих сотрудников. Огнезащитные экраны, шторы и перегородки сделают Ваши здания безопасными для эксплуатации и надежными при возникновении возгораний! Гибкий подход, короткие сроки производства и высокое качество продукции удовлетворят потребности любого заказчика.</p>
          </div>

          <div class="text-card">
            <p class="text-card__title">Мы предлагаем:</p>
            <ul>
              <li>абсолютное понимание Вашей проблемы и запроса;</li>
              <li>минимального количества времени на обработку заказа и ответа;</li>
              <li>оперативная помощь в расчетах тепловых потерь;</li>
              <li>подбор оптимального теплоизоляционного слоя;</li>
              <li>выгодную конкурентоспособную цену;</li>
              <li>простоту общения и высококвалифицированную помощь в разъяснениях;</li>
              <li>минимальный срок производства;</li>
              <li>высокое качество продукции;</li>
              <li>монтаж и гарантию, наши специалист произведут монтаж штор, экранов, чехлов в согласованные сроки в удобное для Вас время.</li>
            </ul>
          </div>

          <div class="text-card text-card--quote">
            <p>Наша философия: помогать решать сложные проблемы! Простота и легкость в общении и обмене информацией! Мы не смотрим на конкурентов, Мы их уважаем, Мы смотрим в будущее и Мы смотрим на заказчиков, дабы удовлетворить их потребности!  Вы покупаете теплоизоляцию, а не сложные технологические комплексы, и мы это понимаем! Вы инвестируете, Мы согреем ваши инвестиции.</p>
          </div>

        </div>
      </div>
    </div>
  </div>
</template>