/* Developer Header
 * HE: לקוח ה-API של האתר: שולח בקשות JSON עם העוגיות, מוסיף את אסימון ה-CSRF מעוגיית bh_csrf לכל בקשה
 * HE: משנה, ומחזיר שגיאה אחת בעברית (ApiError). משמש את כל מודולי ה-API תחת /api.
 * EN: The site's API client: sends JSON requests with cookies, adds the CSRF token from the bh_csrf
 * EN: cookie to every state-changing request, and turns failures into one Hebrew ApiError.
 * EN: Used by every API module under /api.
 */

export const CSRF_COOKIE = 'bh_csrf'
export const CSRF_HEADER = 'X-CSRF-Token'

export const NETWORK_ERROR = 'אין חיבור לשרת כרגע. נא לבדוק את החיבור ולנסות שוב.'
export const GENERIC_ERROR = 'משהו השתבש. נא לנסות שוב בעוד כמה רגעים.'

export class ApiError extends Error {
  readonly status: number
  /** Seconds from the Retry-After header of a 429 response, when present. */
  readonly retryAfter: number | null

  constructor(status: number, message: string, retryAfter: number | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.retryAfter = retryAfter
  }
}

type Method = 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'

export function readCookie(name: string): string | null {
  for (const part of document.cookie.split(';')) {
    const [key, ...rest] = part.trim().split('=')
    if (key === name) return decodeURIComponent(rest.join('='))
  }
  return null
}

export async function apiRequest<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (method !== 'GET') {
    const csrf = readCookie(CSRF_COOKIE)
    if (csrf) headers[CSRF_HEADER] = csrf
  }

  let response: Response
  try {
    response = await fetch(path, {
      method,
      headers,
      credentials: 'same-origin',
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, NETWORK_ERROR)
  }

  if (response.status === 204) return undefined as T
  const data: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(response.status, errorMessage(response.status, data), retryAfter(response))
  }
  return data as T
}

/** The server's Hebrew `detail` for client errors; never server internals for 5xx. */
function errorMessage(status: number, data: unknown): string {
  if (status < 500 && data && typeof data === 'object' && 'detail' in data) {
    const detail = (data as { detail: unknown }).detail
    if (typeof detail === 'string' && detail) return detail
  }
  return GENERIC_ERROR
}

function retryAfter(response: Response): number | null {
  const value = Number(response.headers.get('Retry-After'))
  return Number.isFinite(value) && value > 0 ? value : null
}
