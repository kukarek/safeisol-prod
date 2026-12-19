<script setup lang="ts">
import { productUrl } from '~/lib/routes'

const content = useContent()
const route = useRoute()

const searchOpen = ref(false)
const sidebarOpen = ref(false)
const query = ref('')
const searchInputEl = ref<HTMLInputElement | null>(null)

const navItems = [
  { key: 'home', to: '/', label: 'Главная' },
  { key: 'about', to: '/about/', label: 'О компании' },
  { key: 'catalog', to: '/catalog/', label: 'Каталог товаров' },
  { key: 'services', to: '/services/', label: 'Услуги' },
  { key: 'complete_projects', to: '/complete_projects/', label: 'Выполненные проекты' },
  { key: 'delivery', to: '/delivery/', label: 'Доставка' },
  { key: 'contacts', to: '/contacts/', label: 'Контакты' },
]

/**
 * Legacy header active state: catalog only on /catalog/, about also on
 * /about/certificates/, services also on service details. Category and
 * product pages had no highlighted item on the legacy site.
 */
const activeKey = computed(() => {
  switch (pageCssKeyForPath(route.path)) {
    case 'about':
    case 'certificates':
      return 'about'
    case 'catalog':
      return 'catalog'
    case 'services':
    case 'service':
      return 'services'
    case 'complete-projects':
      return 'complete_projects'
    case 'delivery':
      return 'delivery'
    case 'contacts':
      return 'contacts'
    default:
      return ''
  }
})

const filteredProducts = computed(() => {
  const q = query.value ? query.value.toLowerCase() : ''
  if (!q) return []
  return content.products.filter((product) => product.title.toLowerCase().includes(q))
})

function openSearch() {
  searchOpen.value = true
  nextTick(() => searchInputEl.value?.focus())
}

function closeSearch() {
  searchOpen.value = false
}

function openSidebar() {
  sidebarOpen.value = true
  document.body.style.overflow = 'hidden'
}

function closeSidebar() {
  sidebarOpen.value = false
  if (document.body.style.overflow === 'hidden' && !document.body.style.position) {
    document.body.style.overflow = ''
  }
}

function toggleSidebar() {
  if (sidebarOpen.value) closeSidebar()
  else openSidebar()
}

function onDocumentClick(event: MouseEvent) {
  if (!searchOpen.value) return
  const target = event.target as Element | null
  if (!target) return
  if (target.closest('#searchPopup') || target.closest('.header-search__btn')) return
  closeSearch()
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && searchOpen.value) closeSearch()
}

onMounted(() => {
  document.addEventListener('click', onDocumentClick)
  document.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKeydown)
  if (sidebarOpen.value) closeSidebar()
})

// SPA route changes must not leave a popup/menu open (legacy reloaded the page).
watch(
  () => route.fullPath,
  () => {
    closeSearch()
    query.value = ''
    if (sidebarOpen.value) closeSidebar()
  },
)

// Clicking a result for the page you are already on does not change the
// route, so close the popup explicitly like the legacy full reload did.
function onResultClick() {
  closeSearch()
}
</script>

<template>
  <header class="header hidden-mob">

    <div class="container">

      <div class="header-info">

        <button id="mobile-menu-button" aria-label="Открыть меню" @click="toggleSidebar">
          <svg width="100%" height="100%" viewBox="0 0 30 20" xmlns="http://www.w3.org/2000/svg">
            <rect width="30" height="4" fill="var(--orange)" />
            <rect y="8" width="30" height="4" fill="var(--orange)" />
            <rect y="16" width="30" height="4" fill="var(--orange)" />
          </svg>
        </button>
        <div class="header-phone-contact">

          <svg class="phone-svg" xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 14 14">
            <path class="phone-svg-path" d="M14,11.052a0.5,0.5,0,0,0-.03-0.209,1.758,1.758,0,0,0-.756-0.527C12.65,10,12.073,9.69,11.515,9.363a2.047,2.047,0,0,0-.886-0.457c-0.607,0-1.493,1.8-2.031,1.8a2.138,2.138,0,0,1-.856-0.388A9.894,9.894,0,0,1,3.672,6.253,2.134,2.134,0,0,1,3.283,5.4c0-.536,1.8-1.421,1.8-2.027a2.045,2.045,0,0,0-.458-0.885C4.3,1.932,3.99,1.355,3.672.789A1.755,1.755,0,0,0,3.144.034,0.5,0.5,0,0,0,2.935,0,4.427,4.427,0,0,0,1.551.312,2.62,2.62,0,0,0,.5,1.524,3.789,3.789,0,0,0-.011,3.372a7.644,7.644,0,0,0,.687,2.6A9.291,9.291,0,0,0,1.5,7.714a16.783,16.783,0,0,0,4.778,4.769,9.283,9.283,0,0,0,1.742.825,7.673,7.673,0,0,0,2.608.686,3.805,3.805,0,0,0,1.851-.507,2.62,2.62,0,0,0,1.214-1.052A4.418,4.418,0,0,0,14,11.052Z"></path>
          </svg>

          <a class="header-phone-link" href="tel:+7 (499) 499-21-27">+7 (499) 499-21-27</a>

        </div>

        <div class="flag">
          <img src="/static/main/media/flag.webp" alt="флаг РФ" />
        </div>

        <div class="header-mail-contact">

          <svg class="mail-svg" viewBox="0 0 24 20">
            <path class="mail-svg-path" d="M21.2.9H2.8C1.3.9 0 2.1 0 3.6v12.8c0 1.5 1.3 2.7 2.8 2.7h18.3c1.6 0 2.8-1.2 2.8-2.7V3.6C24 2.1 22.7.9 21.2.9zm0 15.8H2.8c-.2 0-.4-.1-.4-.3V5.3l8.3 7c.2.1.4.2.6.2h1.4c.2 0 .4-.1.6-.2l8.3-7v11.1c0 .1-.2.3-.4.3zM12 10.1L3.9 3.3H20l-8 6.8z"></path>
          </svg>

          <a href="mailto:sale@safeisol.ru" class="header-mail-link">sale@safeisol.ru</a>

        </div>

        <button class="header-search__btn" aria-label="Поиск" @click="openSearch">
          <svg id="searchButton" xmlns="http://www.w3.org/2000/svg" width="30" height="30" viewBox="0 0 17 17">
            <path class="sscls-1" d="M7.5,0A7.5,7.5,0,1,1,0,7.5,7.5,7.5,0,0,1,7.5,0Zm0,2A5.5,5.5,0,1,1,2,7.5,5.5,5.5,0,0,1,7.5,2Z">

            </path>
            <path class="sscls-1" d="M13.417,12.035l3.3,3.3a0.978,0.978,0,1,1-1.382,1.382l-3.3-3.3A0.978,0.978,0,0,1,13.417,12.035Z">

            </path>
          </svg>
        </button>

      </div>

    </div>
  </header>
  <div id="searchPopup" class="search-popup" :style="{ display: searchOpen ? 'flex' : 'none' }">
    <div class="container">
      <input
        id="searchInput"
        ref="searchInputEl"
        v-model="query"
        type="text"
        class="searchinput"
        placeholder="Введите название товара..."
      >
      <span id="closePopupButton" class="close-popup-button" @click="closeSearch">&times;</span>
      <ul id="searchResults">
        <li v-for="product in filteredProducts" :key="product.slug">
          <NuxtLink :to="productUrl(product.slug)" @click="onResultClick">{{ product.title }}</NuxtLink>
        </li>
      </ul>
    </div>
  </div>

  <div id="mob-panel-nav" class="mobile-sidebar" :class="{ active: sidebarOpen }">

    <div class="mob-panel-header">
      <p>МЕНЮ</p>
      <button class="close-mob-sidebar" aria-label="Закрыть меню" @click="closeSidebar">
        <svg width="60" height="60" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
          <line x1="4" y1="4" x2="20" y2="20" stroke="var(--dark_gray)" stroke-width="3" />
          <line x1="20" y1="4" x2="4" y2="20" stroke="var(--dark_gray)" stroke-width="3" />
        </svg>
      </button>
    </div>

    <nav class="mob-panel-nav">
      <div class="lnav__item">
        <NuxtLink to="/" class="lnav__link">Главная<i class="icn icn--right-b"></i></NuxtLink>
      </div>
      <div class="lnav__item">
        <NuxtLink to="/about/" class="lnav__link">О компании<i class="icn icn--right-b"></i></NuxtLink>
      </div>
      <div class="lnav__item">
        <NuxtLink to="/catalog/" class="lnav__link">Каталог товаров<i class="icn icn--right-b"></i></NuxtLink>
      </div>
      <div class="lnav__item">
        <NuxtLink to="/services/" class="lnav__link">Услуги<i class="icn icn--right-b"></i></NuxtLink>
      </div>
      <div class="lnav__item">
        <NuxtLink to="/complete_projects/" class="lnav__link">Выполненные проекты<i class="icn icn--right-b"></i></NuxtLink>
      </div>
      <div class="lnav__item">
        <NuxtLink to="/delivery/" class="lnav__link">Доставка<i class="icn icn--right-b"></i></NuxtLink>
      </div>
      <div class="lnav__item">
        <NuxtLink to="/contacts/" class="lnav__link">Контакты<i class="icn icn--right-b"></i></NuxtLink>
      </div>
    </nav>

    <div class="mob-panel-footer">
      <div class="mob-panel__phone">
        Бесплатный звонок по России
        <div class="mob-panel__number">
          <a href="tel:+7 (499) 499-21-27" aria-label="Позвонить: +7 (499) 499-21-27">+7 (499) 499-21-27</a>
        </div>
      </div>
    </div>

  </div>

  <form id="mob-search" class="mob-search visible-xs visible-sm opened" @submit.prevent>
    <span class="search__close" data-action="">✖</span>
    <input type="hidden" name="search-on" value="1">
    <input type="text" name="find" class="find" value="" placeholder="Поиск по сайту">
    <button class="search__btn icn icn--loupe"></button>
  </form>

  <nav class="navbar" aria-label="Основная навигация">
    <div class="container">
      <ul class="header-ul">
        <li v-for="item in navItems" :key="item.key" class="header-li">
          <NuxtLink :class="activeKey === item.key ? 'navbar-a-selected' : 'navbar-a'" :to="item.to">{{ item.label }}</NuxtLink>
        </li>
      </ul>
    </div>
  </nav>
</template>
