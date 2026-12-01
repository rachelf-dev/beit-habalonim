/* Developer Header
 * HE: בדיקות ללקוח ה-API: אסימון CSRF נשלח רק בבקשות משנות, הודעת השגיאה בעברית מהשרת, הודעה כללית
 * HE: לשגיאות שרת ולבעיית רשת, ו-Retry-After. בודקות את src/api/client.ts עם fetch מדומה.
 * EN: Tests for the API client: the CSRF token goes only on state-changing requests, the server's
 * EN: Hebrew error message, a generic message for server and network errors, and Retry-After.
 * EN: Tests src/api/client.ts with a mocked fetch.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError, GENERIC_ERROR, NETWORK_ERROR, apiRequest } from './client'

function jsonResponse(status: number, body: unknown, headers: Record<string, string> = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', ...headers },
  })
}

const fetchMock = vi.fn()

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
  document.cookie = 'bh_csrf=token%2Fvalue; path=/'
})

afterEach(() => {
  vi.unstubAllGlobals()
  fetchMock.mockReset()
  document.cookie = 'bh_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/'
})

function sentHeaders(): Record<string, string> {
  return fetchMock.mock.calls[0][1].headers as Record<string, string>
}

describe('apiRequest', () => {
  it('sends the CSRF cookie value on POST, with JSON and cookies', async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, { ok: true }))

    await expect(apiRequest('POST', '/api/x', { a: 1 })).resolves.toEqual({ ok: true })

    const [path, init] = fetchMock.mock.calls[0]
    expect(path).toBe('/api/x')
    expect(init.credentials).toBe('same-origin')
    expect(init.body).toBe('{"a":1}')
    expect(sentHeaders()['X-CSRF-Token']).toBe('token/value')
    expect(sentHeaders()['Content-Type']).toBe('application/json')
  })

  it('does not send the CSRF token on GET', async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, []))
    await apiRequest('GET', '/api/categories')
    expect(sentHeaders()).not.toHaveProperty('X-CSRF-Token')
    expect(sentHeaders()).not.toHaveProperty('Content-Type')
  })

  it('returns undefined for 204', async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }))
    await expect(apiRequest('POST', '/api/auth/logout')).resolves.toBeUndefined()
  })

  it('uses the server detail for client errors, with Retry-After', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(429, { detail: 'אפשר לבקש קוד חדש בעוד דקה.' }, { 'Retry-After': '42' }),
    )
    const error = await apiRequest('POST', '/api/auth/request-code', {}).catch((e) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      status: 429,
      message: 'אפשר לבקש קוד חדש בעוד דקה.',
      retryAfter: 42,
    })
  })

  it('never shows server internals for 5xx', async () => {
    fetchMock.mockResolvedValue(jsonResponse(500, { detail: 'Traceback: boom' }))
    await expect(apiRequest('GET', '/api/x')).rejects.toMatchObject({
      status: 500,
      message: GENERIC_ERROR,
    })
  })

  it('reports a network failure in Hebrew', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'))
    await expect(apiRequest('GET', '/api/x')).rejects.toMatchObject({
      status: 0,
      message: NETWORK_ERROR,
    })
  })
})
