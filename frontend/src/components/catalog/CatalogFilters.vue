<!--
Developer Header
HE: מסנני הקטלוג: שבבי קטגוריה ("הכל" וכל קטגוריה מוצגת) ושבבי תקציב ("עד" סכום, לפי מחיר "החל מ").
HE: כל שבב הוא קישור שמשנה את הכתובת; אין קריאות API. משמש את עמוד הקטלוג (/category/:id, /search).
EN: Catalog filters: category chips ("all" and each visible category) and budget chips ("up to" an
EN: amount, on the "from" price). Each chip is a link that changes the URL; no API calls. Used by the
EN: catalog page (/category/:id, /search).
-->
<script setup lang="ts">
import { formatPrice } from '../../lib/price'
import { BUDGETS, catalogLink, type CatalogState } from '../../lib/catalogQuery'
import { useSiteStore } from '../../stores/site'
import DevHeader from '../dev/DevHeader.vue'

defineProps<{ state: CatalogState }>()

const site = useSiteStore()
</script>

<template>
  <div class="filters">
    <nav v-if="site.categories.length" class="row" aria-label="סינון לפי קטגוריה">
      <RouterLink
        :to="catalogLink(state, { categoryId: undefined })"
        class="chip"
        :class="{ 'chip--active': !state.categoryId }"
        :aria-current="!state.categoryId ? 'true' : undefined"
      >
        הכל
      </RouterLink>
      <RouterLink
        v-for="category in site.categories"
        :key="category.id"
        :to="catalogLink(state, { categoryId: category.id })"
        class="chip"
        :class="{ 'chip--active': state.categoryId === category.id }"
        :aria-current="state.categoryId === category.id ? 'true' : undefined"
        data-testid="category-filter"
      >
        {{ category.name }}
      </RouterLink>
    </nav>

    <nav class="row" aria-label="סינון לפי תקציב">
      <span class="row__label">תקציב:</span>
      <RouterLink
        v-for="budget in BUDGETS"
        :key="budget"
        :to="catalogLink(state, { maxPrice: state.maxPrice === budget ? undefined : budget })"
        class="chip"
        :class="{ 'chip--active': state.maxPrice === budget }"
        :aria-current="state.maxPrice === budget ? 'true' : undefined"
        data-testid="budget-filter"
      >
        עד {{ formatPrice(budget) }}
      </RouterLink>
      <RouterLink
        v-if="state.maxPrice"
        :to="catalogLink(state, { maxPrice: undefined })"
        class="btn btn--link"
      >
        כל המחירים
      </RouterLink>
    </nav>
    <DevHeader
      name="CatalogFilters"
      he="מסנני קטגוריה ותקציב ככתובות; התקציב מסנן לפי מחיר 'החל מ'."
      en="Category and budget filters as links; the budget filters on the 'from' price."
      links="routes: /category/:id, /search?q&category&max_price"
    />
  </div>
</template>

<style scoped lang="scss">
@use '../../styles/breakpoints' as bp;

.filters {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  padding: var(--space-md);
  border: var(--border-hairline);
  border-radius: var(--radius-container);
  background: var(--color-surface-tint);
}

.row {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  overflow-x: auto;
  scrollbar-width: none;

  @include bp.tablet {
    flex-wrap: wrap;
  }
}

.row__label {
  flex-shrink: 0;
  font-size: var(--font-size-label-lg);
  font-weight: var(--font-weight-semibold);
}

.chip {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  min-block-size: var(--icon-button-size);
  padding-inline: var(--space-md);
  border: var(--border-hairline);
  border-radius: var(--radius-pill);
  background: var(--color-surface);
  color: var(--color-text-primary);
  font-size: var(--font-size-label-md);
  font-weight: var(--font-weight-medium);
  white-space: nowrap;
  text-decoration: none;
  transition: background-color var(--transition-fast);

  &:hover {
    background: var(--color-page-bg);
  }
}

.chip--active {
  border-color: var(--color-action-primary);
  background: var(--color-action-primary);
  color: var(--color-on-action);

  &:hover {
    background: var(--color-action-primary-hover);
  }
}
</style>
