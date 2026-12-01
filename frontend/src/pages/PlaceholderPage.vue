<!--
Developer Header
HE: עמוד "בקרוב" זמני לנתיבים שעדיין לא נבנו (קטגוריה, עגלה, מדיניות פרטיות, תקנון), ועמוד "לא נמצא".
HE: אין קריאות API; משמש את /category/:id, /cart, /privacy, /terms ונתיבים לא מוכרים, ומקשר ל-/.
EN: Temporary "coming soon" page for routes not built yet (category, cart, privacy policy, terms),
EN: and the "not found" page. No API calls; used by /category/:id, /cart, /privacy, /terms and
EN: unknown routes, and links to /.
-->
<script setup lang="ts">
import DevHeader from '../components/dev/DevHeader.vue'

defineProps<{ title: string; note?: string }>()
</script>

<template>
  <div class="container placeholder">
    <DevHeader
      name="PlaceholderPage"
      he="עמוד זמני עד שהנתיב ייבנה (משימות 7, 8 ו-12)."
      en="Temporary page until the route is built (Tasks 7, 8 and 12)."
      links="routes: /category/:id, /cart, /privacy, /terms, 404 | link: /"
    />
    <h1 class="placeholder__title">{{ title }}</h1>
    <p class="placeholder__note">{{ note ?? 'העמוד הזה יהיה זמין בקרוב.' }}</p>
    <RouterLink to="/" class="btn btn--primary">חזרה לעמוד הבית</RouterLink>
  </div>
</template>

<style scoped lang="scss">
.placeholder {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-md);
  padding-block: var(--space-xl);
}

.placeholder__title {
  font-size: var(--font-size-headline-lg);
  font-weight: var(--font-weight-semibold);
  line-height: var(--line-height-headline-lg);
}

.placeholder__note {
  color: var(--color-text-secondary);
}
</style>
