<script setup lang="ts">
import type { BreadcrumbItem } from '~/types/ui'
import { absoluteUrl } from '~/utils/seo'

const props = defineProps<{ items: BreadcrumbItem[] }>()

const jsonLd = computed(() => ({
  '@context': 'https://schema.org',
  '@type': 'BreadcrumbList',
  itemListElement: props.items.map((item, index) => ({
    '@type': 'ListItem',
    position: index + 1,
    name: item.title,
    ...(index < props.items.length - 1 ? { item: absoluteUrl(item.link || '/') } : {}),
  })),
}))

useJsonLd('breadcrumbs', jsonLd)
</script>

<template>
  <div class="breadcrumbs">
    <div class="container">
      <ul class="breadcrumbs-list">
        <li v-for="(item, index) in items" :key="index" class="breadcrumbs-item">
          <a v-if="index === items.length - 1" style="color: var(--dark_grey);">{{ item.title }}</a>
          <NuxtLink v-else :to="item.link || '/'" style="text-decoration: none; color: var(--orange);">{{ item.title }}</NuxtLink>
        </li>
      </ul>
    </div>
  </div>
</template>
