/* Developer Header
 * HE: בדיקות לעזרי הקטלוג: כללי הכיתוב האישי (זהים לשרת), הצגת מחירים מהמחרוזת של השרת, קריאת המסננים
 * HE: מהכתובת ובניית קישורי סינון, ולוגיקת הבחירה בעמוד המוצר. אין קריאות API.
 * EN: Tests for the catalog helpers: custom text rules (the same as the server's), showing prices from
 * EN: the server's string, reading filters from the URL and building filter links, and the product
 * EN: page selection logic. No API calls.
 */
import { describe, expect, it } from 'vitest'

import type { ProductDetail } from '../api/catalog'
import { catalogLink, readCatalogRoute } from './catalogQuery'
import { countWords, normalizeCustomText } from './customText'
import { formatDelta, formatPrice, isZeroAmount } from './price'
import { blockingReason, missingRequired, selectedLabels, selectedOptionIds } from './selection'

describe('custom text (mirrors app/domain/pricing.py)', () => {
  it.each([
    ['', 0, null],
    ['   ', 0, null],
    ['\n\t', 0, null],
    ['שלום', 1, 'שלום'],
    ['  מזל   טוב ', 2, 'מזל טוב'],
    ['יום\tהולדת\nשמח נועה', 4, 'יום הולדת שמח נועה'],
  ])('%j has %i words', (text, words, normalized) => {
    expect(countWords(text)).toBe(words)
    expect(normalizeCustomText(text)).toBe(normalized)
  })
})

describe('price display', () => {
  it.each([
    ['12.00', '12 ₪'],
    ['12.50', '12.50 ₪'],
    ['0.00', '0 ₪'],
    ['1250.00', '1,250 ₪'],
    ['7.5', '7.50 ₪'],
    ['-5.00', '-5 ₪'],
    ['100', '100 ₪'],
  ])('%s -> %s', (amount, shown) => {
    expect(formatPrice(amount)).toBe(shown)
  })

  it('shows deltas with a sign and hides zero', () => {
    expect(formatDelta('15.00')).toBe('+15 ₪')
    expect(formatDelta('-5.00')).toBe('-5 ₪')
    expect(formatDelta('0.00')).toBe('')
    expect(isZeroAmount('0')).toBe(true)
    expect(isZeroAmount('0.01')).toBe(false)
  })
})

describe('catalog URL filters', () => {
  it('reads a category page', () => {
    expect(readCatalogRoute('category', { id: '3' }, { max_price: '100', q: 'x' })).toEqual({
      mode: 'category',
      q: undefined,
      categoryId: 3,
      maxPrice: '100',
    })
  })

  it('reads a search page and drops invalid values', () => {
    expect(readCatalogRoute('search', {}, { q: '  לב ', category: '0', max_price: '-1' })).toEqual({
      mode: 'search',
      q: 'לב',
      categoryId: undefined,
      maxPrice: undefined,
    })
    expect(readCatalogRoute('search', {}, { category: '2', max_price: '50.5' })).toMatchObject({
      categoryId: 2,
      maxPrice: '50.5',
    })
  })

  it('builds filter links that keep the other filters', () => {
    const category = readCatalogRoute('category', { id: '3' }, { max_price: '100' })
    expect(catalogLink(category, { categoryId: 4 })).toEqual({
      name: 'category',
      params: { id: 4 },
      query: { max_price: '100' },
    })
    expect(catalogLink(category, { categoryId: undefined })).toEqual({
      name: 'search',
      query: { max_price: '100' },
    })
    expect(catalogLink(category, { maxPrice: undefined })).toEqual({
      name: 'category',
      params: { id: 3 },
      query: {},
    })

    const search = readCatalogRoute('search', {}, { q: 'לב' })
    expect(catalogLink(search, { categoryId: 2, maxPrice: '50' })).toEqual({
      name: 'search',
      query: { q: 'לב', category: '2', max_price: '50' },
    })
  })
})

describe('product selection', () => {
  const product: ProductDetail = {
    id: 1,
    name: 'בלון מספר',
    description: '',
    category_id: 4,
    category_name: 'מספרים',
    base_price: '25.00',
    from_price: '25.00',
    in_stock: true,
    allows_custom_text: true,
    max_text_words: 4,
    images: [],
    option_groups: [
      {
        id: 10,
        name: 'ספרה',
        is_required: true,
        options: [
          { id: 100, value: '0', price_delta: '0.00' },
          { id: 107, value: '7', price_delta: '0.00' },
        ],
      },
      {
        id: 20,
        name: 'גודל',
        is_required: true,
        options: [{ id: 200, value: '100 ס"מ', price_delta: '20.00' }],
      },
      {
        id: 30,
        name: 'סרט',
        is_required: false,
        options: [{ id: 300, value: 'זהב', price_delta: '3.00' }],
      },
    ],
  }

  it('lists the missing required groups', () => {
    expect(missingRequired(product.option_groups, {}).map((g) => g.name)).toEqual(['ספרה', 'גודל'])
    expect(blockingReason(product, { 20: 200 }, '')).toBe('נא לבחור ספרה.')
    expect(blockingReason(product, { 10: 107, 20: 200 }, '')).toBe('')
  })

  it('returns option ids and labels in group order, ignoring unknown ids', () => {
    const selection = { 30: 300, 10: 107, 20: 999 }
    expect(selectedOptionIds(product.option_groups, selection)).toEqual([107, 300])
    expect(selectedLabels(product.option_groups, selection)).toEqual(['ספרה: 7', 'סרט: זהב'])
  })

  it('blocks text over the word limit and sold-out products', () => {
    const complete = { 10: 107, 20: 200 }
    expect(blockingReason(product, complete, 'אחת שתיים שלוש ארבע')).toBe('')
    expect(blockingReason(product, complete, 'אחת שתיים שלוש ארבע חמש')).toBe(
      'הכיתוב יכול להכיל עד 4 מילים.',
    )
    expect(blockingReason({ ...product, in_stock: false }, complete, '')).toBe(
      'המוצר אזל מהמלאי כרגע.',
    )
  })
})
