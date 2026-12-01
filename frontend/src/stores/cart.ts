/* Developer Header
 * HE: מאגר העגלה: שורות עגלה בלי מחירים (מוצר, האפשרויות שנבחרו, כיתוב וכמות), כל הוספה בשורה משלה, ונשמר
 * HE: ב-localStorage. אין קריאות API; מקושר לעמוד המוצר, לכרטיסי המוצר ולתג בכותרת. עמוד העגלה במשימה 8.
 * EN: Cart store: cart lines with no prices (product, chosen options, text and quantity), every add on
 * EN: its own line, kept in localStorage. No API calls; linked to the product page, product cards and
 * EN: the header badge. The cart page and its server checks come in Task 8.
 */
import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'

import { MAX_QUANTITY } from '../api/catalog'

export const CART_STORAGE_KEY = 'bh_cart_v1'

export interface CartLine {
  id: string
  productId: number
  /** For display only; Task 8 reloads names and prices from the server. */
  productName: string
  optionIds: number[]
  optionLabels: string[]
  customText: string | null
  quantity: number
}

export type NewCartLine = Omit<CartLine, 'id'>

function isCartLine(value: unknown): value is CartLine {
  if (!value || typeof value !== 'object') return false
  const line = value as Record<string, unknown>
  return (
    typeof line.id === 'string' &&
    Number.isInteger(line.productId) &&
    typeof line.productName === 'string' &&
    Array.isArray(line.optionIds) &&
    line.optionIds.every((id) => Number.isInteger(id)) &&
    Array.isArray(line.optionLabels) &&
    line.optionLabels.every((label) => typeof label === 'string') &&
    (line.customText === null || typeof line.customText === 'string') &&
    Number.isInteger(line.quantity) &&
    (line.quantity as number) >= 1 &&
    (line.quantity as number) <= MAX_QUANTITY
  )
}

function loadLines(): CartLine[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(CART_STORAGE_KEY) ?? '[]')
    return Array.isArray(parsed) ? parsed.filter(isCartLine) : []
  } catch {
    return []
  }
}

function newLineId(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`
}

export const useCartStore = defineStore('cart', () => {
  const lines = ref<CartLine[]>(loadLines())
  const itemCount = computed(() => lines.value.length)

  function addLine(line: NewCartLine): CartLine {
    const quantity = Math.min(Math.max(Math.trunc(line.quantity), 1), MAX_QUANTITY)
    const added: CartLine = {
      ...line,
      optionIds: [...line.optionIds],
      optionLabels: [...line.optionLabels],
      quantity,
      id: newLineId(),
    }
    lines.value.push(added)
    return added
  }

  watch(
    lines,
    (value) => {
      try {
        localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(value))
      } catch {
        // Storage full or blocked (private mode): the cart still works for this visit.
      }
    },
    { deep: true },
  )

  return { lines, itemCount, addLine }
})
