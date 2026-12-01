/* Developer Header
 * HE: בדיקה בצד הלקוח של השדה "טלפון או מייל", זהה לכללי השרת (app/auth/identifiers.py): נייד ישראלי
 * HE: או כתובת מייל. משמש את חלון ההתחברות ואת בועת המשוב; השרת בודק שוב ב-/api/auth/* וב-/api/feedback.
 * EN: Client-side check of the "phone or email" field, matching the server rules
 * EN: (app/auth/identifiers.py): an Israeli mobile number or an email address. Used by the login
 * EN: modal and the feedback bubble; the server checks again in /api/auth/* and /api/feedback.
 */

export const INVALID_IDENTIFIER = 'נא להזין מספר טלפון נייד ישראלי או כתובת מייל תקינה.'
export const CODE_LENGTH = 6
export const INVALID_CODE = `הקוד צריך להכיל ${CODE_LENGTH} ספרות.`

const MAX_LENGTH = 254
const PHONE_SEPARATORS = /[\s\-().]/g
const ISRAELI_MOBILE = /^5[0-9]{8}$/
// A practical subset of what the server's email-validator accepts: local@domain.tld.
const EMAIL = /^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$/

export type IdentifierType = 'phone' | 'email'

/** The identifier type, or null when the text is neither a valid Israeli mobile nor an email. */
export function identifierType(raw: string): IdentifierType | null {
  const text = raw.trim()
  if (!text || text.length > MAX_LENGTH) return null
  if (text.includes('@')) return EMAIL.test(text) ? 'email' : null
  return isIsraeliMobile(text) ? 'phone' : null
}

function isIsraeliMobile(text: string): boolean {
  let number = text.replace(PHONE_SEPARATORS, '')
  for (const prefix of ['+972', '00972', '972']) {
    if (number.startsWith(prefix)) {
      number = number.slice(prefix.length)
      break
    }
  }
  if (number.startsWith('0')) number = number.slice(1)
  return ISRAELI_MOBILE.test(number)
}

export function isValidCode(raw: string): boolean {
  return new RegExp(`^[0-9]{${CODE_LENGTH}}$`).test(raw.trim())
}
