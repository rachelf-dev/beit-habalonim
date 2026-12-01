/* Developer Header
 * HE: בדיקות לכותרת: הלוגו מקשר הביתה, החיפוש מוביל ל-/search, כפתור האזור האישי פותח את חלון ההתחברות כשאין חיבור
 * HE: ותפריט עם יציאה למחובר, ותג מספר הפריטים בעגלה. מחליפות את מודולי ה-API במודולים מדומים.
 * EN: Tests for the header: the logo links home, search opens /search, the account button opens the
 * EN: login modal when logged out and a menu with logout when logged in, and the cart count badge.
 * EN: The API modules are mocked.
 */
import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useAuthStore } from '../../stores/auth'
import { useCartStore } from '../../stores/cart'
import { mountApp } from '../../test/mountApp'
import AppHeader from './AppHeader.vue'

const authApi = vi.hoisted(() => ({
  requestCode: vi.fn(),
  verifyCode: vi.fn(),
  me: vi.fn(),
  logout: vi.fn(),
}))
vi.mock('../../api/auth', () => ({ authApi }))
vi.mock('../../api/public', () => ({
  publicApi: {
    categories: vi.fn().mockResolvedValue([{ id: 1, name: 'חלקים', image_url: null }]),
    store: vi.fn(),
    sendFeedback: vi.fn(),
  },
}))

beforeEach(() => localStorage.clear())
afterEach(() => vi.clearAllMocks())

describe('AppHeader', () => {
  it('links the logo home and shows search and the category menu', async () => {
    const { wrapper } = await mountApp(AppHeader)
    await flushPromises()

    expect(wrapper.get('a.logo').attributes('href')).toBe('/')
    expect(wrapper.get('#site-search').attributes('disabled')).toBeUndefined()
    expect(wrapper.get('nav[aria-label="קטגוריות"] a').attributes('href')).toBe('/category/1')
  })

  it('opens the login modal when logged out', async () => {
    const { wrapper } = await mountApp(AppHeader)
    await wrapper.get('[data-testid="account-button"]').trigger('click')
    expect(useAuthStore().loginOpen).toBe(true)
    expect(wrapper.find('[data-testid="account-menu"]').exists()).toBe(false)
  })

  it('shows a menu with logout when logged in', async () => {
    authApi.logout.mockResolvedValue(undefined)
    const { wrapper } = await mountApp(AppHeader)
    const auth = useAuthStore()
    auth.user = {
      id: 1,
      full_name: 'דנה לוי',
      email: 'dana@example.com',
      whatsapp_phone: null,
      preferred_channel: 'email',
    }
    await flushPromises()

    const button = wrapper.get('[data-testid="account-button"]')
    expect(button.attributes('aria-label')).toBe('האזור האישי של דנה לוי')
    await button.trigger('click')
    expect(button.attributes('aria-expanded')).toBe('true')
    expect(auth.loginOpen).toBe(false)

    const menu = wrapper.get('[data-testid="account-menu"]')
    expect(menu.text()).toContain('דנה לוי')
    await menu.get('button').trigger('click')
    await flushPromises()

    expect(authApi.logout).toHaveBeenCalled()
    expect(auth.user).toBeNull()
    expect(wrapper.find('[data-testid="account-menu"]').exists()).toBe(false)
  })

  it('shows the cart count only when the cart has items', async () => {
    const { wrapper } = await mountApp(AppHeader)
    const cartLink = () => wrapper.get('a[href="/cart"]')
    expect(cartLink().find('.badge').exists()).toBe(false)
    expect(cartLink().attributes('aria-label')).toBe('עגלת קניות, ריקה')

    const cart = useCartStore()
    for (const productId of [1, 2, 3]) {
      cart.addLine({
        productId,
        productName: 'בלון',
        optionIds: [],
        optionLabels: [],
        customText: null,
        quantity: 2,
      })
    }
    await flushPromises()
    expect(cartLink().get('.badge').text()).toBe('3')
    expect(cartLink().attributes('aria-label')).toBe('עגלת קניות, 3 פריטים')
  })

  it('searches from the header and shows the current query', async () => {
    const { wrapper, router } = await mountApp(AppHeader)
    const input = wrapper.get<HTMLInputElement>('#site-search')

    await input.setValue('  בלון לב ')
    await wrapper.get('[data-testid="search-form"]').trigger('submit')
    // The catalog page is lazy-loaded, so navigation can take longer than one flush.
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('search'))
    expect(router.currentRoute.value.query).toEqual({ q: 'בלון לב' })

    await router.push({ name: 'search', query: { q: 'מספר' } })
    await flushPromises()
    expect(input.element.value).toBe('מספר')

    await input.setValue('   ')
    await wrapper.get('[data-testid="search-form"]').trigger('submit')
    await vi.waitFor(() => expect(router.currentRoute.value.query).toEqual({}))
  })
})
