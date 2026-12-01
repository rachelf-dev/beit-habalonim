/* Developer Header
 * HE: בדיקות לחלון ההתחברות: בדיקת השדה בצד הלקוח, שליחת קוד, שלב הקוד, השהיית שליחה חוזרת, שגיאות מהשרת
 * HE: וכניסה מוצלחת שסוגרת את החלון. מחליפות את /api/auth/* במודול מדומה.
 * EN: Tests for the login modal: client-side field validation, sending a code, the code step, the
 * EN: resend cooldown, server errors, and a successful login that closes the modal. The
 * EN: /api/auth/* calls are mocked.
 */
import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '../../api/client'
import { INVALID_CODE, INVALID_IDENTIFIER } from '../../lib/identifier'
import { useAuthStore } from '../../stores/auth'
import { mountApp } from '../../test/mountApp'
import LoginModal from './LoginModal.vue'

const api = vi.hoisted(() => ({
  requestCode: vi.fn(),
  verifyCode: vi.fn(),
  me: vi.fn(),
  logout: vi.fn(),
}))
vi.mock('../../api/auth', () => ({ authApi: api }))

const USER = {
  id: 7,
  full_name: null,
  email: null,
  whatsapp_phone: '+972541234567',
  preferred_channel: 'whatsapp',
}

async function openModal() {
  const mounted = await mountApp(LoginModal)
  useAuthStore().openLogin()
  await flushPromises()
  return mounted
}

beforeEach(() => {
  vi.useFakeTimers()
  api.requestCode.mockResolvedValue({
    message: 'שלחנו לך קוד בן 6 ספרות בוואטסאפ. הקוד תקף ל-10 דקות.',
    channel: 'whatsapp',
    resend_after_seconds: 3,
  })
})

afterEach(() => {
  vi.useRealTimers()
  vi.clearAllMocks()
})

describe('LoginModal', () => {
  it('is closed until the store opens it, and has an accessible dialog', async () => {
    const { wrapper } = await mountApp(LoginModal)
    expect(wrapper.find('[role="dialog"]').exists()).toBe(false)

    useAuthStore().openLogin()
    await flushPromises()

    const dialog = wrapper.get('[role="dialog"]')
    expect(dialog.attributes('aria-modal')).toBe('true')
    expect(wrapper.get('#login-title').text()).toBe('התחברות לאזור האישי')
    expect(wrapper.get('label[for="login-identifier"]').text()).toBe('טלפון או מייל')
    expect(wrapper.get('a[href="/privacy"]').text()).toBe('למדיניות הפרטיות')
  })

  it('validates the field on the client before calling the server', async () => {
    const { wrapper } = await openModal()
    await wrapper.get('#login-identifier').setValue('03-1234567')
    await wrapper.get('form').trigger('submit')

    expect(api.requestCode).not.toHaveBeenCalled()
    expect(wrapper.get('#login-identifier-error').text()).toBe(INVALID_IDENTIFIER)
    expect(wrapper.get('#login-identifier').attributes('aria-invalid')).toBe('true')
  })

  it('sends the code, then allows a resend only after the cooldown', async () => {
    const { wrapper } = await openModal()
    await wrapper.get('#login-identifier').setValue(' 054-1234567 ')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(api.requestCode).toHaveBeenCalledWith('054-1234567')
    expect(wrapper.get('[role="status"]').text()).toContain('בוואטסאפ')
    expect(wrapper.get('#login-code').attributes('autocomplete')).toBe('one-time-code')

    const resend = () => wrapper.findAll('button').find((b) => b.text().includes('שליחה חוזרת'))
    expect(resend()?.text()).toBe('שליחה חוזרת בעוד 3 שניות')
    expect(resend()?.attributes('disabled')).toBeDefined()

    await vi.advanceTimersByTimeAsync(3000)
    const again = wrapper.findAll('button').find((b) => b.text() === 'שליחת קוד חדש')
    expect(again?.attributes('disabled')).toBeUndefined()

    await again!.trigger('click')
    await flushPromises()
    expect(api.requestCode).toHaveBeenCalledTimes(2)
  })

  it('checks the code format, shows server errors, and logs in', async () => {
    const { wrapper } = await openModal()
    await wrapper.get('#login-identifier').setValue('0541234567')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    await wrapper.get('#login-code').setValue('12a4')
    expect((wrapper.get('#login-code').element as HTMLInputElement).value).toBe('124')
    await wrapper.get('form').trigger('submit')
    expect(wrapper.get('#login-code-error').text()).toBe(INVALID_CODE)
    expect(api.verifyCode).not.toHaveBeenCalled()

    api.verifyCode.mockRejectedValueOnce(new ApiError(400, 'הקוד שגוי. נא לבדוק ולנסות שוב.'))
    await wrapper.get('#login-code').setValue('111111')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(wrapper.get('.form-error').text()).toBe('הקוד שגוי. נא לבדוק ולנסות שוב.')

    api.verifyCode.mockResolvedValueOnce(USER)
    await wrapper.get('#login-code').setValue('123 456')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(api.verifyCode).toHaveBeenLastCalledWith('0541234567', '123456')
    const auth = useAuthStore()
    expect(auth.user).toEqual(USER)
    expect(auth.loginOpen).toBe(false)
    expect(wrapper.find('[role="dialog"]').exists()).toBe(false)
  })

  it('shows a rate-limit message from the server', async () => {
    api.requestCode.mockRejectedValueOnce(new ApiError(429, 'אפשר לבקש קוד חדש בעוד דקה.', 60))
    const { wrapper } = await openModal()
    await wrapper.get('#login-identifier').setValue('a@example.com')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper.get('.form-error').text()).toBe('אפשר לבקש קוד חדש בעוד דקה.')
    expect(wrapper.find('#login-code').exists()).toBe(false)
  })

  it('closes on Escape and starts over when opened again', async () => {
    const { wrapper } = await openModal()
    await wrapper.get('#login-identifier').setValue('0541234567')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(useAuthStore().loginOpen).toBe(false)

    useAuthStore().openLogin()
    await flushPromises()
    expect((wrapper.get('#login-identifier').element as HTMLInputElement).value).toBe('')
  })
})
