<!--
Developer Header
HE: עמוד הבית (שלד זמני); יוחלף בבאנר ובגריד קטגוריות במשימה 6.
HE: אין קריאות API כרגע; מקושר מהנתיב "/".
EN: Home page (temporary shell); replaced by the banner and category grid in Task 6.
EN: No API calls yet; linked from the "/" route.
-->
<script setup lang="ts">
import DevHeader from '../components/dev/DevHeader.vue'
</script>

<template>
  <main class="home">
    <DevHeader
      he="עמוד הבית: שלד זמני עד משימה 6. אין כאן פעולות עדיין."
      en="Home page: temporary shell until Task 6. No actions yet."
      links="route: / | API: none"
    />
    <h1>בית הבלונים</h1>
  </main>
</template>

<style scoped lang="scss">
.home {
  padding: var(--margin);
}
</style>
