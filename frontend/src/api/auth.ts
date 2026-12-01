/* Developer Header
 * HE: קריאות ה-API של התחברות הלקוחות בקוד חד-פעמי: בקשת קוד, אימות, הלקוח המחובר ויציאה.
 * HE: POST /api/auth/request-code, POST /api/auth/verify-code, GET /api/auth/me, POST /api/auth/logout.
 * EN: API calls for one-time-code customer login: request a code, verify it, read the current
 * EN: customer and log out. POST /api/auth/request-code, POST /api/auth/verify-code,
 * EN: GET /api/auth/me, POST /api/auth/logout.
 */
import { apiRequest } from './client'

export type Channel = 'whatsapp' | 'email'

export interface User {
  id: number
  full_name: string | null
  email: string | null
  whatsapp_phone: string | null
  preferred_channel: Channel
}

export interface CodeRequested {
  message: string
  channel: Channel
  resend_after_seconds: number
}

export const authApi = {
  requestCode: (identifier: string) =>
    apiRequest<CodeRequested>('POST', '/api/auth/request-code', { identifier }),
  verifyCode: (identifier: string, code: string) =>
    apiRequest<User>('POST', '/api/auth/verify-code', { identifier, code }),
  me: () => apiRequest<User>('GET', '/api/auth/me'),
  logout: () => apiRequest<void>('POST', '/api/auth/logout'),
}
