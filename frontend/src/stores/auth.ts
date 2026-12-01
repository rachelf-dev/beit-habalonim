/* Developer Header
 * HE: מאגר ההתחברות של הלקוח: הלקוח המחובר, פתיחה וסגירה של חלון ההתחברות (מהכותרת ובהמשך מהקופה),
 * HE: בקשת קוד, אימות ויציאה. מחובר ל-/api/auth/* דרך src/api/auth.ts.
 * EN: Customer login store: the logged-in customer, opening and closing the login modal (from the
 * EN: header, and later from checkout), requesting and verifying a code, and logout.
 * EN: Talks to /api/auth/* through src/api/auth.ts.
 */
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { authApi, type User } from '../api/auth'
import { ApiError } from '../api/client'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const loaded = ref(false)
  const loginOpen = ref(false)
  /** Runs once after a successful login (Task 8 checkout continues with it). */
  let afterLogin: (() => void) | null = null

  const isLoggedIn = computed(() => user.value !== null)
  /** What the header shows: the full name, else the phone or email the customer logged in with. */
  const displayName = computed(() => {
    const u = user.value
    if (!u) return ''
    return u.full_name || (u.preferred_channel === 'whatsapp' ? u.whatsapp_phone : u.email) || ''
  })

  async function fetchMe(): Promise<void> {
    try {
      user.value = await authApi.me()
    } catch (error) {
      if (!(error instanceof ApiError) || error.status !== 401) throw error
      user.value = null
    } finally {
      loaded.value = true
    }
  }

  function openLogin(onSuccess?: () => void): void {
    afterLogin = onSuccess ?? null
    loginOpen.value = true
  }

  function closeLogin(): void {
    afterLogin = null
    loginOpen.value = false
  }

  const requestCode = (identifier: string) => authApi.requestCode(identifier)

  async function verifyCode(identifier: string, code: string): Promise<void> {
    user.value = await authApi.verifyCode(identifier, code)
    const callback = afterLogin
    closeLogin()
    callback?.()
  }

  async function logout(): Promise<void> {
    await authApi.logout()
    user.value = null
  }

  return {
    user,
    loaded,
    loginOpen,
    isLoggedIn,
    displayName,
    fetchMe,
    openLogin,
    closeLogin,
    requestCode,
    verifyCode,
    logout,
  }
})
