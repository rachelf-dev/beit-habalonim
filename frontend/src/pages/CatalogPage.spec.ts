/* Developer Header
 * HE: בדיקות לעמוד הקטלוג: טעינת מוצרי קטגוריה, חיפוש, מסנני קטגוריה ותקציב בכתובת, הוספה ישירה למוצר בלי
 * HE: אפשרויות, ומצבי אין תוצאות ושגיאה. מחליפות את מודולי ה-API במודולים מדומים.
 * EN: Tests for the catalog page: loading a category, search, category and budget filters in the URL,
 * EN: direct add for products without options, and the no-results and error states. The API modules
 * EN: are mocked.
 */
import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { ProductCard } from '../api/catalog'
import { ApiError, NETWORK_ERROR } from '../api/client'
import { useCartStore } from '../stores/cart'
import { mountApp } from '../test/mountApp'
import CatalogPage from './CatalogPage.vue'

const catalogApi = vi.hoisted(() => ({ products: vi.fn(), product: vi.fn(), quote: vi.fn() }))
vi.mock('../api/catalog', async (original) => ({
  ...(await original<typeof import('../api/catalog')>()),
  catalogApi,
}))
vi.mock('../api/public', () => ({
  publicApi: {
    categories: vi.fn().mockResolvedValue([
      { id: 1, name: 'חלקים', image_url: null },
      { id: 4, name: 'מספרים', image_url: null },
    ]),
    store: vi.fn(),
    sendFeedback: vi.fn(),
  },
}))

const cards: ProductCard[] = [
  {
    id: 1,
    name: 'בלון הליום חלק',
    category_id: 1,
    image_url: null,
    from_price: '8.00',
    in_stock: true,
    has_options: true,
  },
  {
    id: 6,
    name: 'קופסת פרלינים',
    category_id: 8,
    image_url: 'https://img.example/p.webp',
    from_price: '45.00',
    in_stock: true,
    has_options: false,
  },
]

beforeEach(() => {
  localStorage.clear()
  catalogApi.products.mockResolvedValue(cards)
})
afterEach(() => vi.clearAllMocks())

describe('CatalogPage', () => {
  it('loads a category with its budget filter from the URL', async () => {
    const { wrapper } = await mountApp(CatalogPage, {}, '/category/1?max_price=100')
    await flushPromises()

    expect(catalogApi.products).toHaveBeenCalledWith({
      q: undefined,
      categoryId: 1,
      maxPrice: '100',
    })
    expect(wrapper.get('h1').text()).toBe('חלקים')
    expect(wrapper.text()).toContain('2 מוצרים')
    const active = wrapper.findAll('[data-testid="budget-filter"][aria-current="true"]')
    expect(active.map((a) => a.text())).toEqual(['עד 100 ₪'])
  })

  it('shows cards with "from" prices and links or direct add', async () => {
    const { wrapper } = await mountApp(CatalogPage, {}, '/search')
    await flushPromises()

    const [withOptions, plain] = wrapper.findAll('[data-testid="product-card"]')
    expect(withOptions.get('[data-testid="card-price"]').text()).toBe('החל מ-8 ₪')
    expect(withOptions.find('[data-testid="quick-add"]').exists()).toBe(false)
    expect(withOptions.get('a').attributes('href')).toBe('/product/1')
    expect(plain.get('[data-testid="card-price"]').text()).toBe('45 ₪')

    await plain.get('[data-testid="quick-add"]').trigger('click')
    expect(useCartStore().lines[0]).toMatchObject({ productId: 6, optionIds: [], quantity: 1 })
  })

  it('searches and reloads when a filter changes', async () => {
    const { wrapper, router } = await mountApp(CatalogPage, {}, '/search?q=לב')
    await flushPromises()
    expect(wrapper.get('h1').text()).toBe('תוצאות חיפוש: "לב"')
    expect(catalogApi.products).toHaveBeenLastCalledWith({
      q: 'לב',
      categoryId: undefined,
      maxPrice: undefined,
    })

    const numbers = wrapper
      .findAll('[data-testid="category-filter"]')
      .find((a) => a.text() === 'מספרים')
    expect(numbers?.attributes('href')).toBe('/search?q=%D7%9C%D7%91&category=4')

    await router.push('/search?q=לב&max_price=50')
    await flushPromises()
    expect(catalogApi.products).toHaveBeenLastCalledWith({
      q: 'לב',
      categoryId: undefined,
      maxPrice: '50',
    })
  })

  it('shows a no-results message', async () => {
    catalogApi.products.mockResolvedValue([])
    const { wrapper } = await mountApp(CatalogPage, {}, '/search?q=xyz')
    await flushPromises()
    expect(wrapper.text()).toContain('לא מצאנו מוצרים')
  })

  it('shows an error with a retry', async () => {
    catalogApi.products.mockRejectedValueOnce(new ApiError(0, NETWORK_ERROR))
    const { wrapper } = await mountApp(CatalogPage, {}, '/search')
    await flushPromises()
    expect(wrapper.get('[role="alert"]').text()).toContain(NETWORK_ERROR)

    await wrapper.get('[role="alert"] button').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('[data-testid="product-card"]')).toHaveLength(2)
  })
})
