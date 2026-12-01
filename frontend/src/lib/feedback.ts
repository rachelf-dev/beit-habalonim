/* Developer Header
 * HE: כללי הבדיקה של טופס המשוב בצד הלקוח, זהים לשרת (app/api/feedback.py): אורך ההודעה ופרטי קשר.
 * HE: משמש את בועת המשוב (FeedbackBubble); השרת בודק שוב ב-POST /api/feedback.
 * EN: Client-side rules of the feedback form, matching the server (app/api/feedback.py): message
 * EN: length and contact details. Used by FeedbackBubble; the server checks again in
 * EN: POST /api/feedback.
 */
import { identifierType } from './identifier'

export const MESSAGE_MIN = 2
export const MESSAGE_MAX = 1000
export const INVALID_MESSAGE = `נא לכתוב הודעה באורך ${MESSAGE_MIN} עד ${MESSAGE_MAX} תווים.`
export const INVALID_CONTACT =
  'נא להזין מספר טלפון נייד ישראלי או כתובת מייל תקינה, או להשאיר את השדה ריק.'

/** Length as the server counts it, roughly: surrounding and repeated spaces do not count. */
export function messageLength(message: string): number {
  return message
    .split('\n')
    .map((line) => line.split(/\s+/).filter(Boolean).join(' '))
    .join('\n')
    .trim().length
}

export function messageError(message: string): string {
  const length = messageLength(message)
  return length < MESSAGE_MIN || length > MESSAGE_MAX ? INVALID_MESSAGE : ''
}

export function contactError(contact: string): string {
  return contact.trim() && !identifierType(contact) ? INVALID_CONTACT : ''
}
