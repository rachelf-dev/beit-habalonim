<!--
Developer Header
HE: רכיב שמציג את כותרת המפתח של דף או רכיב, רק במצב פיתוח, כתגית קטנה שנפתחת בלחיצה.
HE: מקבל שם, טקסט בעברית ובאנגלית וקישורים; אין קריאות API. משמש את כל הדפים והרכיבים.
EN: Shows a page's or component's developer header, in development mode only, as a small tag that
EN: opens on click. Takes a name, Hebrew and English text plus links; no API calls. Used by every
EN: page and component.
-->
<script setup lang="ts">
defineProps<{ name?: string; he: string; en: string; links?: string }>()
const isDev = import.meta.env.DEV
</script>

<template>
  <details v-if="isDev" class="dev-header" data-testid="dev-header">
    <summary dir="ltr">DEV{{ name ? ` · ${name}` : '' }}</summary>
    <p lang="he" dir="rtl">{{ he }}</p>
    <p lang="en" dir="ltr">{{ en }}</p>
    <p v-if="links" dir="ltr" class="dev-header__links">{{ links }}</p>
  </details>
</template>

<style scoped lang="scss">
.dev-header {
  display: inline-block;
  place-self: flex-start start; // do not stretch inside flex and grid columns
  max-inline-size: 32rem;
  margin: var(--space-xs);
  padding-inline: var(--space-xs);
  border: 1px dashed var(--color-accent-gold);
  border-radius: var(--radius-base);
  background: var(--color-surface-tint);
  color: var(--color-text-secondary);
  font-size: var(--font-size-label-sm);
  line-height: var(--line-height-label-sm);
  text-align: start;

  summary {
    cursor: pointer;
  }

  &[open] {
    padding: var(--space-xs) var(--space-sm);
  }

  p {
    margin-block-start: var(--space-xs);
  }
}

.dev-header__links {
  font-family: monospace;
}
</style>
