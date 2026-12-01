/* Developer Header
 * HE: קריאת מסנני הקטלוג מכתובת העמוד (חיפוש, קטגוריה ותקציב) ובניית קישורים לשינוי מסנן, כך שהמסננים
 * HE: נשמרים בכתובת. אין קריאות API; משמש את עמוד הקטלוג ואת רכיב המסננים.
 * EN: Reads the catalog filters from the page URL (search, category and budget) and builds links that
 * EN: change one filter, so filters live in the URL. No API calls; used by the catalog page and the
 * EN: filters component.
 */
import type { LocationQuery, RouteLocationRaw, RouteParams } from 'vue-router'

import type { ProductFilters } from '../api/catalog'

/** "Up to" budget presets in ILS (SPEC 5.2 budget filter, on the "from" price). */
export const BUDGETS = ['50', '100', '200'] as const

const POSITIVE_ID = /^[1-9]\d{0,8}$/
const AMOUNT = /^\d{1,8}(\.\d{1,2})?$/

function single(value: LocationQuery[string] | RouteParams[string] | undefined): string {
  const first = Array.isArray(value) ? value[0] : value
  return typeof first === 'string' ? first : ''
}

export interface CatalogState extends ProductFilters {
  mode: 'category' | 'search'
}

export function readCatalogRoute(
  name: string | symbol | null | undefined,
  params: RouteParams,
  query: LocationQuery,
): CatalogState {
  const mode = name === 'category' ? 'category' : 'search'
  const rawCategory = mode === 'category' ? single(params.id) : single(query.category)
  const rawBudget = single(query.max_price)
  const q = mode === 'search' ? single(query.q).trim().slice(0, 100) : ''
  return {
    mode,
    q: q || undefined,
    categoryId: POSITIVE_ID.test(rawCategory) ? Number(rawCategory) : undefined,
    maxPrice: AMOUNT.test(rawBudget) ? rawBudget : undefined,
  }
}

/** A link to the same listing with some filters changed (undefined removes a filter). */
export function catalogLink(
  state: CatalogState,
  change: Partial<Pick<ProductFilters, 'categoryId' | 'maxPrice'>>,
): RouteLocationRaw {
  const next = { ...state, ...change }
  const query: Record<string, string> = {}
  if (next.maxPrice) query.max_price = next.maxPrice
  if (state.mode === 'category') {
    // A category page stays a category page; "all" goes to the full listing.
    if (next.categoryId) return { name: 'category', params: { id: next.categoryId }, query }
    return { name: 'search', query }
  }
  if (next.q) query.q = next.q
  if (next.categoryId) query.category = String(next.categoryId)
  return { name: 'search', query }
}
