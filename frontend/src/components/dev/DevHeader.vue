<!--
Developer Header
HE: רכיב שמציג את כותרת המפתח של דף או רכיב, רק במצב פיתוח.
HE: מקבל טקסט בעברית ובאנגלית וקישורים; אין קריאות API.
EN: Component that shows a page's or component's developer header, in development mode only.
EN: Takes Hebrew and English text plus links; no API calls.
-->
<script setup lang="ts">
defineProps<{ he: string; en: string; links?: string }>()
const isDev = import.meta.env.DEV
</script>

<template>
  <aside v-if="isDev" class="dev-header" data-testid="dev-header">
    <p lang="he" dir="rtl">{{ he }}</p>
    <p lang="en" dir="ltr">{{ en }}</p>
    <p v-if="links" dir="ltr" class="dev-header__links">{{ links }}</p>
  </aside>
</template>

<style scoped lang="scss">
.dev-header {
  margin: var(--space-sm);
  padding: var(--space-sm);
  border: 1px dashed var(--color-accent-gold);
  border-radius: var(--radius-base);
  background: var(--color-surface-tint);
  color: var(--color-text-secondary);
  font-size: 0.75rem;

  p {
    margin: 0;
  }
}
</style>
