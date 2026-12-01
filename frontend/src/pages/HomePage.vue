<!--
Developer Header
HE: עמוד הבית (SPEC 5.1): באנר ראשי וגריד הקטגוריות; הכותרת, התפריט, התחתית והרכיבים הצפים מגיעים מ-App.vue.
HE: נתיב "/"; הקטגוריות מ-GET /api/categories, וכל כרטיסייה מקשרת ל-/category/:id.
EN: Home page (SPEC 5.1): main banner and the category grid; the header, menu, footer and floating
EN: elements come from App.vue. Route "/"; categories from GET /api/categories, each tile links to
EN: /category/:id.
-->
<script setup lang="ts">
import DevHeader from '../components/dev/DevHeader.vue'
import CategoryGrid from '../components/home/CategoryGrid.vue'
import HeroBanner from '../components/home/HeroBanner.vue'
</script>

<template>
  <div class="container home">
    <DevHeader
      name="HomePage"
      he="עמוד הבית: באנר ראשי וגריד קטגוריות."
      en="Home page: main banner and category grid."
      links="route: / | API: GET /api/categories"
    />
    <HeroBanner />
    <CategoryGrid />
  </div>
</template>

<style scoped lang="scss">
.home {
  display: flex;
  flex-direction: column;
  gap: var(--space-xl);
  padding-block-start: var(--space-md);
}
</style>
