/* Developer Header
 * HE: התנהגות נגישות לחלונות קופצים: מעבירה פוקוס לחלון בפתיחה, שומרת את Tab בתוכו, סוגרת ב-Esc ומחזירה
 * HE: את הפוקוס למקום הקודם בסגירה. משמש את חלון ההתחברות ובועת המשוב; אין קריאות API.
 * EN: Accessibility behavior for pop-up dialogs: moves focus into the dialog when it opens, keeps Tab
 * EN: inside it, closes on Esc and returns focus to where it was on close. Used by the login modal
 * EN: and the feedback bubble; no API calls.
 */
import { nextTick, onBeforeUnmount, watch, type Ref } from 'vue'

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'

export function useDialogFocus(
  open: Ref<boolean>,
  container: Ref<HTMLElement | null>,
  onClose: () => void,
  options: { trap?: boolean } = {},
): void {
  const trap = options.trap ?? true
  let returnTo: HTMLElement | null = null

  function focusables(): HTMLElement[] {
    return Array.from(container.value?.querySelectorAll<HTMLElement>(FOCUSABLE) ?? []).filter(
      (el) => !el.closest('[hidden]'),
    )
  }

  function onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Escape') {
      event.preventDefault()
      onClose()
      return
    }
    if (event.key !== 'Tab' || !trap) return
    const items = focusables()
    if (!items.length) return
    const first = items[0]
    const last = items[items.length - 1]
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault()
      last.focus()
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault()
      first.focus()
    }
  }

  watch(open, async (isOpen) => {
    if (isOpen) {
      returnTo = document.activeElement instanceof HTMLElement ? document.activeElement : null
      document.addEventListener('keydown', onKeydown)
      await nextTick()
      const autofocus = container.value?.querySelector<HTMLElement>('[autofocus]')
      ;(autofocus ?? focusables()[0] ?? container.value)?.focus()
    } else {
      document.removeEventListener('keydown', onKeydown)
      returnTo?.focus()
      returnTo = null
    }
  })

  onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))
}
