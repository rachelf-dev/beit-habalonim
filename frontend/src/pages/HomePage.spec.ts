/* Developer Header
 * HE: בדיקות לעמוד הבית: הבאנר עם המשפט השיווקי, כרטיסיית קטגוריה לכל קטגוריה (תמונה או איור), ומצבי
 * HE: שגיאה וריק. מחליפות את GET /api/categories במודול מדומה.
 * EN: Tests for the home page: the banner with the marketing line, one tile per category (image or
 * EN: illustration), and the error and empty states. GET /api/categories is mocked.
 */
import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, NETWORK_ERROR } from '../api/client'
import { mountApp } from '../test/mountApp'
import HomePage from './HomePage.vue'

const publicApi = vi.hoisted(() => ({
  categories: vi.fn(),
  store: vi.fn(),
  sendFeedback: vi.fn(),
}))
vi.mock('../api/public', () => ({ publicApi }))

afterEach(() => vi.clearAllMocks())

describe('HomePage', () => {
  it('renders the banner and a tile per category', async () => {
    publicApi.categories.mockResolvedValue([
      { id: 1, name: 'חלקים', image_url: 'https://img.example/1.webp' },
      { id: 2, name: 'מספרים', image_url: null },
    ])
    const { wrapper } = await mountApp(HomePage)
    await flushPromises()

    expect(wrapper.get('h1').text()).toBe('בלונים ופרלינים לכל חגיגה')
    const cards = wrapper.findAll('[data-testid="category-card"]')
    expect(cards.map((c) => c.text())).toEqual(['חלקים', 'מספרים'])
    expect(cards[0].attributes('href')).toBe('/category/1')
    expect(cards[0].get('img').attributes('src')).toBe('https://img.example/1.webp')
    expect(cards[1].find('img').exists()).toBe(false)
    expect(cards[1].find('svg').exists()).toBe(true)
  })

  it('shows an error with a retry', async () => {
    publicApi.categories.mockRejectedValueOnce(new ApiError(0, NETWORK_ERROR))
    const { wrapper } = await mountApp(HomePage)
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toContain(NETWORK_ERROR)

    publicApi.categories.mockResolvedValueOnce([{ id: 3, name: 'לבבות', image_url: null }])
    await wrapper.get('[role="alert"] button').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('[data-testid="category-card"]')).toHaveLength(1)
  })

  it('shows a note when there are no categories', async () => {
    publicApi.categories.mockResolvedValue([])
    const { wrapper } = await mountApp(HomePage)
    await flushPromises()
    expect(wrapper.text()).toContain('הקטגוריות יופיעו כאן בקרוב.')
  })
})
