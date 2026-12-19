<script setup lang="ts">
import type { ContentBlock } from '~/types/content'

const props = defineProps<{
  blocks: ContentBlock[]
  variant: 'product' | 'service'
}>()

const webp = useWebpPath()
</script>

<template>
  <template v-for="(item, index) in blocks" :key="index">
    <div
      v-if="item.type === 'paragraph'"
      class="text-card"
      :class="{ 'text-card--lead': variant === 'service' && index === 0 }"
    >
      <p class="paragraph">{{ paragraphText(item) }}</p>
    </div>
    <div v-else-if="item.type === 'list' || variant === 'service'" class="text-card">
      <p class="paragraph text-card__title">{{ listTitle(item) }}</p>
      <ul>
        <li
          v-for="(entry, entryIndex) in listValues(item)"
          :key="entryIndex"
          :class="variant === 'product' ? 'product-li' : undefined"
        >{{ entry }}</li>
      </ul>
    </div>
    <div v-else class="product-desc-img-container">
      <img
        class="product-desc-img"
        :src="mediaUrl(webp(descriptionImagePath(item)))"
        :alt="item.alt || ''"
        :title="item.alt || ''"
        loading="lazy"
        decoding="async"
      >
    </div>
  </template>
</template>
