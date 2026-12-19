<script setup lang="ts">
definePageMeta({ alias: ['/404.html'] })

useHead({
  title: 'Страница не найдена',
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
})
</script>

<template>
  <div class="content">
    <div class="container">
      <div class="404_mess" style="height: 100%; margin-top: 50px; justify-content: start; align-items: start; font-size: 25px; font-weight: bold;">Страница не найдена</div>
    </div>
  </div>
</template>
