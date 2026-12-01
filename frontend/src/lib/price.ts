/* Developer Header
 * HE: הצגת סכומים בשקלים מתוך המחרוזת שהשרת מחזיר ("12.50"), בלי חישוב ובלי מספרים עשרוניים בצד הלקוח.
 * HE: אין קריאות API; משמש את כרטיסי המוצר ואת עמוד המוצר.
 * EN: Displays ILS amounts from the server's decimal string ("12.50") with no arithmetic and no
 * EN: floats on the client. No API calls; used by product cards and the product page.
 */

const AMOUNT = /^(-?)(\d+)(?:\.(\d{1,2}))?$/

/** "12.00" -> "12 ₪", "12.50" -> "12.50 ₪". Unknown input is shown as given. */
export function formatPrice(amount: string): string {
  const match = AMOUNT.exec(amount.trim())
  if (!match) return `${amount} ₪`
  const [, sign, whole, fraction = ''] = match
  const cents = fraction.padEnd(2, '0')
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  return `${sign}${grouped}${cents === '00' ? '' : `.${cents}`} ₪`
}

export function isZeroAmount(amount: string): boolean {
  return /^-?0*(\.0*)?$/.test(amount.trim())
}

/** A price delta for an option chip: "+15 ₪", "-5 ₪", or "" for no change. */
export function formatDelta(amount: string): string {
  if (isZeroAmount(amount)) return ''
  const text = formatPrice(amount)
  return text.startsWith('-') ? text : `+${text}`
}
