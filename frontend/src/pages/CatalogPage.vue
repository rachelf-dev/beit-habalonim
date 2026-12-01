<!--
Developer Header
HE: עמוד הקטלוג: מוצרים של קטגוריה (/category/:id) או תוצאות חיפוש וכל המוצרים (/search), עם מסנני
HE: קטגוריה ותקציב בכתובת, גריד כרטיסי מוצר, ומצבי טעינה, שגיאה ואין תוצאות.
HE: קורא ל-GET /api/products ול-GET /api/categories; מקשר ל-/product/:id.
EN: Catalog page: a category's products (/category/:id) or search results and all products
EN: (/search), with category and budget filters in the URL, a product card grid, and loading,
EN: error and no-results states. Calls GET /api/products and GET /api/categories; links to
EN: /product/:id.
-->
<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import { catalogApi, type ProductCard as Card } from '../api/catalog'
import { ApiError, GENERIC_ERROR } from '../api/client'
import CatalogFilters from '../components/catalog/CatalogFilters.vue'
import ProductCard from '../components/catalog/ProductCard.vue'
import DevHeader from '../components/dev/DevHeader.vue'
import { readCatalogRoute } from '../lib/catalogQuery'
import { useSiteStore } from '../stores/site'

const route = useRoute()
const site = useSiteStore()

const state = computed(() => readCatalogRoute(route.name, route.params, route.query))
const products = ref<Card[]>([])
const status = ref<'loading' | 'ready' | 'error'>('loading')
const errorMessage = ref('')
let requestId = 0

const categoryName = computed(
  () => site.categories.find((c) => c.id === state.value.categoryId)?.name ?? '',
)
const title = computed(() => {
  const { mode, q } = state.value
  if (mode === 'category') return categoryName.value || 'קטגוריה'
  if (q) return `תוצאות חיפוש: "${q}"`
  return categoryName.value || 'כל המוצרים'
})
const countLabel = computed(() =>
  products.value.length === 1 ? 'מוצר אחד' : `${products.value.length} מוצרים`,
)

async function load(): Promise<void> {
  const current = ++requestId
  status.value = 'loading'
  try {
    const { q, categoryId, maxPrice } = state.value
    const result = await catalogApi.products({ q, categoryId, maxPrice })
    if (current !== requestId) return
    products.value = result
    status.value = 'ready'
  } catch (error) {
    if (current !== requestId) return
    errorMessage.value = error instanceof ApiError ? error.message : GENERIC_ERROR
    status.value = 'error'
  }
}

watch(() => [state.value.mode, state.value.q, state.value.categoryId, state.value.maxPrice], load)
watch(
  title,
  (value) => {
    document.title = `${value} | בית הבלונים`
  },
  { immediate: true },
)
onMounted(() => {
  site.loadCategories()
  load()
})
</script>

<template>
  <div class="container catalog">
    <DevHeader
      name="CatalogPage"
      he="קטלוג: קטגוריה או חיפוש, עם מסנני קטגוריה ותקציב וגריד מוצרים."
      en="Catalog: a category or search results, with category and budget filters and a grid."
      links="API: GET /api/products, GET /api/categories | routes: /category/:id, /search, /product/:id"
    />
    <header class="catalog__head">
      <h1 class="catalog__title">{{ title }}</h1>
      <p v-if="status === 'ready'" class="catalog__count" role="status">{{ countLabel }}</p>
    </header>

    <CatalogFilters :state="state" />

    <section aria-label="מוצרים" :aria-busy="status === 'loading'">
      <div v-if="status === 'error'" class="state" role="alert">
        <p>{{ errorMessage }}</p>
        <button type="button" class="btn btn--ghost" @click="load">לנסות שוב</button>
      </div>
      <div v-else-if="status === 'ready' && !products.length" class="state">
        <p>לא מצאנו מוצרים שמתאימים לחיפוש.</p>
        <RouterLink :to="{ name: 'search' }" class="btn btn--ghost">לכל המוצרים</RouterLink>
      </div>
      <p v-else-if="status === 'loading' && !products.length" class="state">טוען מוצרים…</p>
      <ul v-else class="grid" data-testid="product-grid">
        <li v-for="(product, index) in products" :key="product.id">
          <ProductCard :product="product" :index="index" />
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped lang="scss">
@use '../styles/breakpoints' as bp;

.catalog {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  padding-block: var(--space-lg) var(--space-xl);
}

.catalog__head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--space-sm);
}

.catalog__title {
  font-size: var(--font-size-headline-lg);
  font-weight: var(--font-weight-semibold);
  line-height: var(--line-height-headline-lg);
  color: var(--color-action-primary);
}

.catalog__count {
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-sm);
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
