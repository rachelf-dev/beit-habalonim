/* Developer Header
 * HE: בדיקות למאגר העגלה: כל הוספה בשורה נפרדת, בלי מחירים, שמירה ב-localStorage, טעינה מחדש וסינון נתונים
 * HE: פגומים, והגבלת הכמות. אין קריאות API.
 * EN: Tests for the cart store: every add is its own line, with no prices, saved in localStorage,
 * EN: reloaded with damaged data filtered out, and the quantity limit. No API calls.
 */
import { flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'

import { CART_STORAGE_KEY, useCartStore, type NewCartLine } from './cart'

const digit7: NewCartLine = {
  productId: 2,
  productName: 'בלון מספר',
  optionIds: [107, 201],
  optionLabels: ['ספרה: 7', 'צבע: זהב'],
  customText: null,
  quantity: 1,
}

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
})

describe('cart store', () => {
  it('adds every balloon as its own line, even the same one twice', () => {
    const cart = useCartStore()
    cart.addLine(digit7)
    cart.addLine(digit7)
    expect(cart.itemCount).toBe(2)
    expect(cart.lines[0].id).not.toBe(cart.lines[1].id)
    expect(Object.keys(cart.lines[0]).some((key) => key.toLowerCase().includes('price'))).toBe(
      false,
    )
  })

  it('keeps quantity between 1 and 99', () => {
    const cart = useCartStore()
    expect(cart.addLine({ ...digit7, quantity: 0 }).quantity).toBe(1)
    expect(cart.addLine({ ...digit7, quantity: 500 }).quantity).toBe(99)
  })

  it('saves lines and reloads them, dropping damaged entries', async () => {
    useCartStore().addLine(digit7)
    await flushPromises()
    const saved = JSON.parse(localStorage.getItem(CART_STORAGE_KEY) ?? '[]')
    expect(saved).toHaveLength(1)

    localStorage.setItem(
      CART_STORAGE_KEY,
      JSON.stringify([...saved, { id: 'x', productId: 'bad' }, { ...saved[0], quantity: 0 }]),
    )
    setActivePinia(createPinia())
    const reloaded = useCartStore()
    expect(reloaded.lines).toHaveLength(1)
    expect(reloaded.lines[0].optionIds).toEqual([107, 201])
  })

  it('starts empty when storage holds invalid JSON', () => {
    localStorage.setItem(CART_STORAGE_KEY, '{not json')
    expect(useCartStore().itemCount).toBe(0)
  })
})
