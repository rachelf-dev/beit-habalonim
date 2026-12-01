/* Developer Header
 * HE: בדיקות לבועת המשוב: פתיחה וסגירה, הודעת "האתר בפיתוח", בדיקות הטופס בצד הלקוח, שליחה עם נתיב העמוד
 * HE: הנוכחי, ושגיאה מהשרת. מחליפות את POST /api/feedback במודול מדומה.
 * EN: Tests for the feedback bubble: opening and closing, the "site in development" note, client-side
 * EN: form checks, sending with the current page path, and a server error. POST /api/feedback is
 * EN: mocked.
 */
import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '../../api/client'
import { INVALID_CONTACT, INVALID_MESSAGE } from '../../lib/feedback'
import { mountApp } from '../../test/mountApp'
import FeedbackBubble from './FeedbackBubble.vue'

const publicApi = vi.hoisted(() => ({
  categories: vi.fn(),
  store: vi.fn(),
  sendFeedback: vi.fn(),
}))
vi.mock('../../api/public', () => ({ publicApi }))

afterEach(() => vi.clearAllMocks())

async function openBubble(path = '/') {
  const mounted = await mountApp(FeedbackBubble, {}, path)
  await mounted.wrapper.get('[data-testid="feedback-bubble"]').trigger('click')
  return mounted
}

describe('FeedbackBubble', () => {
  it('toggles a panel with the site-in-development note', async () => {
    const { wrapper } = await mountApp(FeedbackBubble)
    const bubble = wrapper.get('[data-testid="feedback-bubble"]')
    expect(bubble.attributes('aria-expanded')).toBe('false')
    expect(wrapper.find('#feedback-panel').exists()).toBe(false)

    await bubble.trigger('click')
    expect(bubble.attributes('aria-expanded')).toBe('true')
    expect(wrapper.get('#feedback-title').text()).toContain('האתר בפיתוח')

    await wrapper.get('button[aria-label="סגירת חלון המשוב"]').trigger('click')
    expect(wrapper.find('#feedback-panel').exists()).toBe(false)
  })

  it('checks the message and contact before sending', async () => {
    const { wrapper } = await openBubble()
    await wrapper.get('#feedback-message').setValue(' א ')
    await wrapper.get('#feedback-contact').setValue('not a phone')
    await wrapper.get('form').trigger('submit')

    expect(publicApi.sendFeedback).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain(INVALID_MESSAGE)
    expect(wrapper.text()).toContain(INVALID_CONTACT)
  })

  it('sends the message with the current page and shows the thank-you note', async () => {
    publicApi.sendFeedback.mockResolvedValue({ message: 'תודה! ההודעה הגיעה אלינו.' })
    const { wrapper } = await openBubble('/category/2')
    await wrapper.get('#feedback-message').setValue('הכפתור לא עובד')
    await wrapper.get('#feedback-contact').setValue('  ')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(publicApi.sendFeedback).toHaveBeenCalledWith({
      message: 'הכפתור לא עובד',
      contact: null,
      page: '/category/2',
    })
    expect(wrapper.get('[role="status"]').text()).toBe('תודה! ההודעה הגיעה אלינו.')
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('shows a server error and keeps the text', async () => {
    publicApi.sendFeedback.mockRejectedValue(
      new ApiError(429, 'נשלחו הרבה הודעות בזמן קצר. אפשר לנסות שוב בעוד 20 דקות.'),
    )
    const { wrapper } = await openBubble()
    await wrapper.get('#feedback-message').setValue('שלום')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper.get('.form-error').text()).toContain('נשלחו הרבה הודעות')
    expect((wrapper.get('#feedback-message').element as HTMLTextAreaElement).value).toBe('שלום')
  })
})
