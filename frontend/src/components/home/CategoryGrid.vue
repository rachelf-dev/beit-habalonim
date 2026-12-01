<!--
Developer Header
HE: גריד הקטגוריות בעמוד הבית: כרטיסייה לכל קטגוריה מוצגת (2 עמודות במובייל, 4 במחשב), עם מצב טעינה ושגיאה.
HE: הנתונים מ-GET /api/categories דרך מאגר site; כל כרטיסייה מקשרת ל-/category/:id.
EN: Home page category grid: one tile per visible category (2 columns on mobile, 4 on desktop),
EN: with loading and error states. Data from GET /api/categories through the site store; each tile
EN: links to /category/:id.
-->
<script setup lang="ts">
import { onMounted } from 'vue'

import { useSiteStore } from '../../stores/site'
import DevHeader from '../dev/DevHeader.vue'
import CategoryCard from './CategoryCard.vue'

const site = useSiteStore()
onMounted(() => site.loadCategories())
</script>

<template>
  <section
    class="categories"
    aria-labelledby="categories-title"
    :aria-busy="site.categoriesState === 'loading'"
  >
    <h2 id="categories-title" class="categories__title">הקטגוריות שלנו</h2>
    <DevHeader
      name="CategoryGrid"
      he="גריד קטגוריות עם כרטיסיות (CategoryCard) ואיור כשאין תמונה."
      en="Category grid of CategoryCard tiles, with an illustration when there is no image."
      links="API: GET /api/categories | route: /category/:id"
    />

    <div v-if="site.categoriesState === 'error'" class="state" role="alert">
      <p>{{ site.categoriesError }}</p>
      <button type="button" class="btn btn--ghost" @click="site.loadCategories(true)">
        לנסות שוב
      </button>
    </div>
    <p v-else-if="site.categoriesState === 'ready' && !site.categories.length" class="state">
      הקטגוריות יופיעו כאן בקרוב.
    </p>
    <ul v-else class="grid">
      <li v-for="(category, index) in site.categories" :key="category.id">
        <CategoryCard :category="category" :index="index" />
      </li>
    </ul>
  </section>
</template>

<style scoped lang="scss">
@use '../../styles/breakpoints' as bp;

.categories__title {
  margin-block-end: var(--space-md);
  font-size: var(--font-size-headline-lg);
  font-weight: var(--font-weight-semibold);
  line-height: var(--line-height-headline-lg);
}

.grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--gutter);
  margin: 0;
  padding: 0;
  list-style: none;

  @include bp.tablet {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  @include bp.desktop {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

.state {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-sm);
  color: var(--color-text-secondary);
}
</style>
