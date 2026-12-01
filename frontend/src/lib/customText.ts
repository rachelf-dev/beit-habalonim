/* Developer Header
 * HE: כללי הכיתוב האישי, זהים לשרת: איחוד רווחים, טקסט ריק נחשב "בלי כיתוב", וספירת מילים מול המגבלה.
 * HE: אין קריאות API; משמש את שדה הכיתוב בעמוד המוצר. המקבילה בשרת: app/domain/pricing.py.
 * EN: Custom text rules, the same as the server's: collapse whitespace, empty text means "no text",
 * EN: and count words against the limit. No API calls; used by the product page text field. Server
 * EN: twin: app/domain/pricing.py.
 */

export function normalizeCustomText(text: string): string | null {
  const normalized = text.split(/\s+/u).filter(Boolean).join(' ')
  return normalized || null
}

export function countWords(text: string): number {
  const normalized = normalizeCustomText(text)
  return normalized === null ? 0 : normalized.split(' ').length
}

export function tooManyWordsMessage(maxWords: number): string {
  return `הכיתוב יכול להכיל עד ${maxWords} מילים.`
}
