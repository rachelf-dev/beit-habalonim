<!--
Developer Header
HE: גלריית תמונות בעמוד המוצר: תמונה ראשית ותמונות ממוזערות לבחירה, או איור בסגנון האתר כשאין תמונה.
HE: אין קריאות API; מקבל את כתובות התמונות מעמוד המוצר (GET /api/products/{id}).
EN: Product page image gallery: a main image with thumbnails to switch, or a site-style
EN: illustration when there is no image. No API calls; gets the image URLs from the product page
EN: (GET /api/products/{id}).
-->
<script setup lang="ts">
import { ref, watch } from 'vue'

import BalloonIllustration from '../common/BalloonIllustration.vue'
import DevHeader from '../dev/DevHeader.vue'

const props = defineProps<{ images: string[]; name: string; soldOut: boolean }>()

const active = ref(0)
watch(
  () => props.images,
  () => {
    active.value = 0
  },
)
</script>

<template>
  <div class="gallery">
    <div class="gallery__main">
      <img
        v-if="images.length"
        :src="images[active]"
        :alt="name"
        class="gallery__img"
        data-testid="gallery-main"
      />
      <BalloonIllustration v-else class="gallery__placeholder" data-testid="gallery-placeholder" />
      <span v-if="soldOut" class="gallery__sold-out">אזל</span>
    </div>
    <ul v-if="images.length > 1" class="thumbs" aria-label="תמונות נוספות">
      <li v-for="(src, index) in images" :key="src">
        <button
          type="button"
          class="thumb"
          :class="{ 'thumb--active': index === active }"
          :aria-label="`תמונה ${index + 1} מתוך ${images.length}`"
          :aria-pressed="index === active"
          @click="active = index"
        >
          <img :src="src" alt="" loading="lazy" class="thumb__img" />
        </button>
      </li>
    </ul>
    <DevHeader
      name="ProductGallery"
      he="גלריית תמונות המוצר, או איור כשאין תמונה."
      en="Product image gallery, or an illustration when there is no image."
      links="data: GET /api/products/{id} (images)"
    />
  </div>
</template>

<style scoped lang="scss">
.gallery {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.gallery__main {
  position: relative;
  display: grid;
  place-items: center;
  aspect-ratio: 1;
  overflow: hidden;
  border: var(--border-hairline);
  border-radius: var(--radius-container);
  background: var(--color-page-bg);
  box-shadow: var(--shadow-card);
}

.gallery__img {
  inline-size: 100%;
  block-size: 100%;
  object-fit: cover;
}

.gallery__placeholder {
  inline-size: 55%;
  block-size: 55%;
}

.gallery__sold-out {
  position: absolute;
  inset-block-start: var(--space-md);
  inset-inline-start: var(--space-md);
  padding: var(--space-xs) var(--space-md);
  border: var(--border-hairline);
  border-radius: var(--radius-pill);
  background: var(--color-surface);
  color: var(--color-out-of-stock-text);
  font-size: var(--font-size-label-md);
  font-weight: var(--font-weight-semibold);
}

.thumbs {
  display: flex;
  gap: var(--space-sm);
  margin: 0;
  padding: 0;
  overflow-x: auto;
  list-style: none;
}

.thumb {
  display: block;
  inline-size: 4.5rem;
  block-size: 4.5rem;
  padding: 0;
  overflow: hidden;
  border: var(--border-hairline);
  border-radius: var(--radius-base);
  background: var(--color-page-bg);
  cursor: pointer;
}

.thumb--active {
  border-color: var(--color-action-primary);
  box-shadow: var(--focus-glow);
}

.thumb__img {
  inline-size: 100%;
  block-size: 100%;
  object-fit: cover;
}
</style>
