<script setup lang="ts">
import type { NuxtError } from '#app'
import { PAGE_CSS_VERSION } from '~/utils/pages'

const props = defineProps<{ error: NuxtError }>()

const title = 'Страница не найдена'
const message = computed(() =>
  props.error?.statusCode === 404 ? 'Страница не найдена' : 'Произошла ошибка',
)

useHead({
  htmlAttrs: { lang: 'ru' },
  title,
  meta: [
    { name: 'robots', content: 'noindex, follow' },
    { name: 'description', content: 'Извините, страница не найдена. Возможно, она была удалена или перемещена.' },
    { property: 'og:title', content: 'Страница не найдена | SafeIsol' },
    { property: 'og:description', content: 'Ошибка 404. Такой страницы на сайте SafeIsol не существует.' },
    { property: 'og:image', content: 'https://safeisol.ru/static/main/media/logo-ico.png' },
    { property: 'og:url', content: 'https://safeisol.ru/404' },
    { property: 'og:type', content: 'website' },
    { property: 'og:site_name', content: 'SafeIsol' },
  ],
  link: [{ rel: 'stylesheet', href: `/css/pages/404.css?v=${PAGE_CSS_VERSION}`, key: 'page-css' }],
})
</script>

<template>
  <NuxtLayout name="default">
    <div class="content">
      <div class="container">
        <div class="404_mess" style="height: 100%; margin-top: 50px; justify-content: start; align-items: start; font-size: 25px; font-weight: bold;">{{ message }}</div>
      </div>
    </div>
  </NuxtLayout>
</template>