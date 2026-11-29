/* Developer Header
 * HE: בדיקה שרכיב DevHeader מציג את הטקסטים בעברית ובאנגלית במצב פיתוח.
 * HE: אין קריאות API.
 * EN: Test that DevHeader renders the Hebrew and English text in development mode.
 * EN: No API calls.
 */
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import DevHeader from './DevHeader.vue'

describe('DevHeader', () => {
  it('renders both languages', () => {
    const wrapper = mount(DevHeader, { props: { he: 'שלום', en: 'Hello' } })
    expect(wrapper.text()).toContain('שלום')
    expect(wrapper.text()).toContain('Hello')
  })
})
