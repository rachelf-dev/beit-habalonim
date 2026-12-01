/* Developer Header
 * HE: לוגיקת הבחירה בעמוד המוצר: אילו קבוצות חובה עדיין לא נבחרו, רשימת האפשרויות שנבחרו ותוויותיהן, ובדיקת
 * HE: הכיתוב. אין קריאות API ואין חישוב מחיר (המחיר מגיע מ-POST /api/products/{id}/quote); משמש את עמוד המוצר.
 * EN: Product page selection logic: which required groups are still missing, the chosen option ids and
 * EN: their labels, and the text check. No API calls and no price math (the price comes from
 * EN: POST /api/products/{id}/quote); used by the product page.
 */
import type { OptionGroup, ProductDetail } from '../api/catalog'
import { countWords, tooManyWordsMessage } from './customText'

/** Chosen option id per group id; null or missing means nothing chosen. */
export type Selection = Record<number, number | null>

export function missingRequired(groups: OptionGroup[], selection: Selection): OptionGroup[] {
  return groups.filter((group) => group.is_required && !selection[group.id])
}

export function selectedOptionIds(groups: OptionGroup[], selection: Selection): number[] {
  return groups.flatMap((group) => {
    const id = selection[group.id]
    return id && group.options.some((o) => o.id === id) ? [id] : []
  })
}

export function selectedLabels(groups: OptionGroup[], selection: Selection): string[] {
  return groups.flatMap((group) => {
    const option = group.options.find((o) => o.id === selection[group.id])
    return option ? [`${group.name}: ${option.value}`] : []
  })
}

export function customTextError(product: ProductDetail, text: string): string {
  if (!product.allows_custom_text || product.max_text_words === null) return ''
  return countWords(text) > product.max_text_words
    ? tooManyWordsMessage(product.max_text_words)
    : ''
}

/** Why "add to cart" is not available yet, or '' when the selection is complete. */
export function blockingReason(product: ProductDetail, selection: Selection, text: string): string {
  if (!product.in_stock) return 'המוצר אזל מהמלאי כרגע.'
  const missing = missingRequired(product.option_groups, selection)
  if (missing.length) return `נא לבחור ${missing.map((g) => g.name).join(', ')}.`
  return customTextError(product, text)
}
