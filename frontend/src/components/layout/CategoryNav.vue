<!--
Developer Header
HE: תפריט הקטגוריות מתחת לכותרת: שורה שנגללת לרוחב במובייל ומלאה במחשב, עם הקטגוריות המוצגות לפי הסדר.
HE: הנתונים מ-GET /api/categories דרך מאגר site; כל פריט מקשר ל-/category/:id.
EN: Category menu under the header: a horizontally scrolling row on mobile and a full row on desktop,
EN: with the visible categories in order. Data from GET /api/categories through the site store;
EN: each item links to /category/:id.
-->
<script setup lang="ts">
import { onMounted } from 'vue'

import { useSiteStore } from '../../stores/site'
import DevHeader from '../dev/DevHeader.vue'

const site = useSiteStore()
onMounted(() => site.loadCategories())
</script>

<template>
  <nav v-if="site.categories.length" class="category-nav" aria-label="קטגוריות">
    <ul class="container list">
      <li v-for="category in site.categories" :key="category.id">
        <RouterLink :to="`/category/${category.id}`" class="chip" active-class="chip--active">
          {{ category.name }}
        </RouterLink>
      </li>
    </ul>
    <DevHeader
      name="CategoryNav"
      he="תפריט קטגוריות שנגלל לרוחב; נטען מהשרת."
      en="Horizontally scrolling category menu; loaded from the server."
      links="API: GET /api/categories | route: /category/:id"
    />
  </nav>
</template>

<style scoped lang="scss">
@use '../../styles/breakpoints' as bp;

.category-nav {
  border-block-start: var(--border-hairline);
}

.list {
  display: flex;
  gap: var(--space-sm);
  margin-block: 0;
  padding-block: var(--space-sm);
  overflow-x: auto;
  list-style: none;
  scrollbar-width: none;

  @include bp.desktop {
    justify-content: center;
    flex-wrap: wrap;
  }
}

.chip {
  display: inline-flex;
  align-items: center;
  min-block-size: var(--icon-button-size);
  padding-inline: var(--space-md);
  border: var(--border-hairline);
  border-radius: var(--radius-pill);
  background: var(--color-surface);
  color: var(--color-text-primary);
  font-size: var(--font-size-label-lg);
  font-weight: var(--font-weight-medium);
  white-space: nowrap;
  text-decoration: none;
  transition: background-color var(--transition-fast);

  &:hover {
    background: var(--color-surface-tint);
  }
}

.chip--active {
  border-color: var(--color-action-primary);
  color: var(--color-action-primary);
}
</style>
