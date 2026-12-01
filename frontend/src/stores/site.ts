/* Developer Header
 * HE: מאגר נתוני האתר הציבוריים: הקטגוריות (לתפריט ולגריד) ופרטי החנות (לתחתית), נטענים פעם אחת.
 * HE: קורא ל-GET /api/categories ול-GET /api/store דרך src/api/public.ts.
 * EN: Public site data store: categories (for the menu and the grid) and store details (for the
 * EN: footer), loaded once. Calls GET /api/categories and GET /api/store through src/api/public.ts.
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

import { ApiError } from '../api/client'
import { publicApi, type Category, type StoreInfo } from '../api/public'

type LoadState = 'idle' | 'loading' | 'ready' | 'error'

export const useSiteStore = defineStore('site', () => {
  const categories = ref<Category[]>([])
  const categoriesState = ref<LoadState>('idle')
  const categoriesError = ref('')

  const store = ref<StoreInfo | null>(null)
  const storeState = ref<LoadState>('idle')

  async function loadCategories(force = false): Promise<void> {
    if (!force && (categoriesState.value === 'loading' || categoriesState.value === 'ready')) return
    categoriesState.value = 'loading'
    try {
      categories.value = await publicApi.categories()
      categoriesState.value = 'ready'
    } catch (error) {
      categoriesError.value = error instanceof ApiError ? error.message : String(error)
      categoriesState.value = 'error'
    }
  }

  async function loadStore(): Promise<void> {
    if (storeState.value === 'loading' || storeState.value === 'ready') return
    storeState.value = 'loading'
    try {
      store.value = await publicApi.store()
      storeState.value = 'ready'
    } catch {
      // The footer simply leaves the store details out (404 until settings exist).
      storeState.value = 'error'
    }
  }

  return {
    categories,
    categoriesState,
    categoriesError,
    store,
    storeState,
    loadCategories,
    loadStore,
  }
})
