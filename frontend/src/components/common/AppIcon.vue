<!--
Developer Header
HE: סט אייקוני קו קטן (SVG) של האתר: חיפוש, משתמש, עגלה, סגירה, צ'אט, בלון ועוד; צבע לפי הטקסט שסביבו.
HE: אין קריאות API; משמש את הכותרת, חלון ההתחברות ובועת המשוב.
EN: The site's small line-icon set (SVG): search, user, cart, close, chat, balloon and more; it takes
EN: the color of the surrounding text. No API calls; used by the header, login modal and feedback.
-->
<script setup lang="ts">
// Rendered inside buttons and links, where an interactive DevHeader is not allowed: this leaf
// component keeps only the comment header above.
import { computed } from 'vue'

export type IconName =
  | 'search'
  | 'user'
  | 'cart'
  | 'close'
  | 'chat'
  | 'balloon'
  | 'logout'
  | 'back'
  | 'plus'
  | 'minus'
  | 'check'

const props = withDefaults(defineProps<{ name: IconName; size?: number }>(), { size: 24 })

const PATHS: Record<IconName, string[]> = {
  search: ['M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14z', 'M20 20l-4-4'],
  user: ['M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z', 'M4 20c1.5-3.5 4.5-5 8-5s6.5 1.5 8 5'],
  cart: ['M6 7h12l-1 13H7L6 7z', 'M9 7a3 3 0 0 1 6 0'],
  close: ['M6 6l12 12', 'M18 6L6 18'],
  chat: ['M4 5h16v11H9l-5 4V5z', 'M8 9h8', 'M8 12h5'],
  balloon: [
    'M12 3c3.3 0 6 2.6 6 6 0 3.8-3.2 7-6 7s-6-3.2-6-7c0-3.4 2.7-6 6-6z',
    'M12 16l-1 2h2l-1-2',
    'M12 18c0 1.5-1 2-1 3',
  ],
  logout: ['M10 5H5v14h5', 'M14 8l-4 4 4 4', 'M10 12h10'],
  // Points to the inline end: right-to-left "back" is a right-pointing arrow flipped by the layout.
  back: ['M15 6l-6 6 6 6'],
  plus: ['M12 5v14', 'M5 12h14'],
  minus: ['M5 12h14'],
  check: ['M5 12.5l4.5 4.5L19 7.5'],
}
const paths = computed(() => PATHS[props.name])
</script>

<template>
  <svg
    class="icon"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <path v-for="d in paths" :key="d" :d="d" />
  </svg>
</template>

<style scoped lang="scss">
.icon {
  flex: none;
}
</style>
