<!--
Developer Header
HE: כרטיסיית קטגוריה בגריד של עמוד הבית: תמונה (או איור בלונים כשאין תמונה) ושם, כקישור לעמוד הקטגוריה.
HE: אין קריאות API; מקבל קטגוריה מ-CategoryGrid ומקשר ל-/category/:id.
EN: Category tile in the home page grid: image (or a balloon illustration when there is none) and
EN: name, as a link to the category page. No API calls; gets a category from CategoryGrid and links
EN: to /category/:id.
-->
<script setup lang="ts">
import type { Category } from '../../api/public'
import BalloonIllustration from '../common/BalloonIllustration.vue'

defineProps<{ category: Category; index: number }>()
</script>

<template>
  <RouterLink :to="`/category/${category.id}`" class="card" data-testid="category-card">
    <div class="card__media">
      <img
        v-if="category.image_url"
        :src="category.image_url"
        alt=""
        loading="lazy"
        class="card__img"
      />
      <BalloonIllustration v-else :variant="index" class="card__placeholder" />
    </div>
    <span class="card__name">{{ category.name }}</span>
  </RouterLink>
</template>

<style scoped lang="scss">
.card {
  display: flex;
  flex-direction: column;
  block-size: 100%;
  overflow: hidden;
  border: var(--border-hairline);
  border-radius: var(--radius-container);
  background: var(--color-surface);
  color: var(--color-text-primary);
  text-decoration: none;
  box-shadow: var(--shadow-card);
  transition:
    box-shadow var(--transition-fast),
    transform var(--transition-fast);

  &:hover {
    box-shadow: var(--shadow-hover);
    transform: var(--lift-hover);
  }
}

.card__media {
  display: grid;
  place-items: center;
  aspect-ratio: 1;
  background: var(--color-page-bg);
}

.card__img {
  inline-size: 100%;
  block-size: 100%;
  object-fit: cover;
}

.card__placeholder {
  inline-size: 60%;
  block-size: 60%;
}

.card__name {
  padding: var(--space-sm) var(--space-md) var(--space-md);
  font-size: var(--font-size-headline-sm);
  font-weight: var(--font-weight-semibold);
  line-height: var(--line-height-headline-sm);
}
</style>
