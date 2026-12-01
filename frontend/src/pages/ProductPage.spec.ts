/* Developer Header
 * HE: בדיקות לעמוד המוצר: אפשרויות ובחירת ספרה, מחיר מהשרת בלבד, חסימת הוספה עד בחירת קבוצות חובה, כיתוב מעל
 * HE: מגבלת המילים, מוצר שאזל, מוצר בלי אפשרויות ומוצר שלא נמצא. מחליפות את מודול ה-API של הקטלוג.
 * EN: Tests for the product page: options and the digit picker, the price only from the server,
 * EN: blocking add until required groups are chosen, text over the word limit, sold-out products,
 * EN: products with no options and a missing product. The catalog API module is mocked.
 */
import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { ProductDetail, Quote } from '../api/catalog'
import { ApiError } from '../api/client'
import { useCartStore } from '../stores/cart'
import { mountApp } from '../test/mountApp'
import ProductPage from './ProductPage.vue'

const catalogApi = vi.hoisted(() => ({ products: vi.fn(), product: vi.fn(), quote: vi.fn() }))
vi.mock('../api/catalog', async (original) => ({
  ...(await original<typeof import('../api/catalog')>()),
  catalogApi,
}))

const numberBalloon: ProductDetail = {
  id: 2,
  name: 'בלון מספר',
  description: 'בוחרים ספרה, צבע וגודל.',
  category_id: 4,
  category_name: 'מספרים',
  base_price: '25.00',
  from_price: '25.00',
  in_stock: true,
  allows_custom_text: false,
  max_text_words: null,
  images: [],
  option_groups: [
    {
      id: 10,
      name: 'ספרה',
      is_required: true,
      options: Array.from({ length: 10 }, (_, d) => ({
        id: 100 + d,
        value: String(d),
        price_delta: '0.00',
      })),
    },
    {
      id: 20,
      name: 'גודל',
      is_required: true,
      options: [
        { id: 201, value: '40 ס"מ', price_delta: '0.00' },
        { id: 202, value: '100 ס"מ', price_delta: '20.00' },
      ],
    },
  ],
}

const mailer: ProductDetail = {
  ...numberBalloon,
  id: 3,
  name: 'מיילר עם כיתוב',
  allows_custom_text: true,
  max_text_words: 4,
  option_groups: [],
}

function quoteFor(body: { option_ids: number[]; custom_text: string | null; quantity: number }) {
  const unit = body.option_ids.includes(202) ? '45.00' : '25.00'
  return Promise.resolve<Quote>({
    unit_price: unit,
    quantity: body.quantity,
    line_total: body.quantity === 1 ? unit : 'SERVER-TOTAL',
    option_ids: body.option_ids,
    custom_text: body.custom_text,
  })
}

async function open(product: ProductDetail) {
  catalogApi.product.mockResolvedValue(product)
  const mounted = await mountApp(ProductPage, {}, `/product/${product.id}`)
  await flushPromises()
  return mounted
}

async function settle(): Promise<void> {
  await vi.advanceTimersByTimeAsync(300)
  await flushPromises()
}

beforeEach(() => {
  vi.useFakeTimers()
  localStorage.clear()
  catalogApi.quote.mockImplementation((_id: number, body) => quoteFor(body))
})
afterEach(() => {
  vi.useRealTimers()
  vi.clearAllMocks()
})

describe('ProductPage', () => {
  it('shows the digit picker, size deltas and the "from" price before a choice', async () => {
    const { wrapper } = await open(numberBalloon)

    expect(wrapper.get('h1').text()).toBe('בלון מספר')
    expect(wrapper.find('[data-testid="gallery-placeholder"]').exists()).toBe(true)
    const groups = wrapper.findAll('[data-testid="option-group"]')
    expect(groups).toHaveLength(2)
    expect(groups[0].findAll('input[type="radio"]')).toHaveLength(10)
    expect(groups[1].text()).toContain('+20 ₪')
    expect(wrapper.get('[data-testid="price"]').text()).toBe('החל מ-25 ₪')
    await settle()
    expect(catalogApi.quote).not.toHaveBeenCalled()
  })

  it('shows the server price once required groups are chosen', async () => {
    const { wrapper } = await open(numberBalloon)
    await wrapper.get('input[value="107"]').setValue(true)
    await wrapper.get('input[value="202"]').setValue(true)
    await settle()

    expect(catalogApi.quote).toHaveBeenLastCalledWith(2, {
      option_ids: [107, 202],
      custom_text: null,
      quantity: 1,
    })
    expect(wrapper.get('[data-testid="price"]').text()).toBe('45 ₪')

    await wrapper.get('[data-testid="quantity-plus"]').trigger('click')
    await settle()
    // The total comes from the server, not from client arithmetic.
    expect(wrapper.get('[data-testid="line-total"]').text()).toContain('SERVER-TOTAL')
  })

  it('does not add until required groups are chosen', async () => {
    const { wrapper } = await open(numberBalloon)
    await wrapper.get('input[value="201"]').setValue(true)
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper.text()).toContain('נא לבחור ספרה.')
    expect(useCartStore().itemCount).toBe(0)
  })

  it('adds each balloon as its own cart line with the server-confirmed options', async () => {
    const { wrapper } = await open(numberBalloon)
    await wrapper.get('input[value="107"]').setValue(true)
    await wrapper.get('input[value="201"]').setValue(true)
    await settle()
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    await wrapper.get('input[value="103"]').setValue(true)
    await settle()
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    const cart = useCartStore()
    expect(cart.lines.map((l) => l.optionIds)).toEqual([
      [107, 201],
      [103, 201],
    ])
    expect(cart.lines[0].optionLabels).toEqual(['ספרה: 7', 'גודל: 40 ס"מ'])
    expect(wrapper.get('[data-testid="added"]').text()).toContain('בלון מספר נוסף לסל.')
  })

  it('shows the server error and adds nothing when the quote is rejected', async () => {
    catalogApi.quote.mockRejectedValue(new ApiError(422, 'אחת האפשרויות שנבחרו כבר לא זמינה.'))
    const { wrapper } = await open(numberBalloon)
    await wrapper.get('input[value="107"]').setValue(true)
    await wrapper.get('input[value="201"]').setValue(true)
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toContain('כבר לא זמינה')
    expect(useCartStore().itemCount).toBe(0)
  })

  it('counts custom text words and blocks text over the limit', async () => {
    const { wrapper } = await open(mailer)
    const text = wrapper.get('[data-testid="custom-text"]')

    await text.setValue('  מזל   טוב ')
    expect(wrapper.get('[data-testid="word-count"]').text()).toBe('2/4 מילים')
    await settle()
    expect(catalogApi.quote).toHaveBeenLastCalledWith(3, {
      option_ids: [],
      custom_text: 'מזל טוב',
      quantity: 1,
    })

    catalogApi.quote.mockClear()
    await text.setValue('אחת שתיים שלוש ארבע חמש')
    await settle()
    expect(wrapper.get('[role="alert"]').text()).toBe('הכיתוב יכול להכיל עד 4 מילים.')
    expect(text.attributes('aria-invalid')).toBe('true')
    expect(catalogApi.quote).not.toHaveBeenCalled()
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(useCartStore().itemCount).toBe(0)
  })

  it('adds a product with no options directly, text being optional', async () => {
    const { wrapper } = await open(mailer)
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(useCartStore().lines[0]).toMatchObject({ productId: 3, customText: null, quantity: 1 })
  })

  it('marks a sold-out product and offers no add to cart', async () => {
    const { wrapper } = await open({ ...numberBalloon, in_stock: false })
    expect(wrapper.get('[data-testid="sold-out"]').text()).toContain('אזל')
    expect(wrapper.find('[data-testid="add-to-cart"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="option-group"]').exists()).toBe(false)
  })

  it('shows "not found" for a missing product', async () => {
    catalogApi.product.mockRejectedValue(new ApiError(404, 'המוצר לא נמצא.'))
    const { wrapper } = await mountApp(ProductPage, {}, '/product/999')
    await flushPromises()
    expect(wrapper.get('h1').text()).toBe('המוצר לא נמצא')
  })
})
