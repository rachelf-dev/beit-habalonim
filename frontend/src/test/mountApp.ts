/* Developer Header
 * HE: עזר לבדיקות: מרכיב רכיב עם Pinia חדש ו-Router בזיכרון עם נתיבי האתר, ומחכה שה-Router יהיה מוכן.
 * HE: משמש את בדיקות הרכיבים; אין קריאות API (מודולי ה-API מוחלפים בכל בדיקה).
 * EN: Test helper: mounts a component with a fresh Pinia and an in-memory router with the site's
 * EN: routes, and waits for the router. Used by component tests; no API calls (each test mocks the
 * EN: API modules).
 */
import { mount, type ComponentMountingOptions } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import type { Component } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { routes } from '../router'

export async function mountApp<C extends Component>(
  component: C,
  options: ComponentMountingOptions<C> = {},
  path = '/',
) {
  const pinia = createPinia()
  setActivePinia(pinia)
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push(path)
  await router.isReady()
  const wrapper = mount(component, {
    ...options,
    global: {
      ...options.global,
      plugins: [pinia, router],
      stubs: { teleport: true, ...options.global?.stubs },
    },
  } as ComponentMountingOptions<C>)
  return { wrapper, router, pinia }
}
