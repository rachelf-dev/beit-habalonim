<!--
Developer Header
HE: מקום שמור ריק לכפתור עוזר ה-AI הצף (ימין למטה); לא ממומש עד משימת העוזר.
HE: אין קריאות API ואין קישורים; מוצג בכל הדפים דרך App.vue.
EN: Empty reserved slot for the floating AI assistant button (bottom right); not implemented until
EN: the assistant task. No API calls and no links; shown on every page through App.vue.
-->
<script setup lang="ts">
import DevHeader from '../dev/DevHeader.vue'
</script>

<template>
  <div class="ai-slot" data-testid="ai-slot">
    <DevHeader
      name="AiAssistantSlot"
      he="מקום שמור לכפתור עוזר ה-AI; ריק בכוונה."
      en="Reserved slot for the AI assistant button; intentionally empty."
    />
  </div>
</template>

<style scoped lang="scss">
.ai-slot {
  position: fixed;
  inset-block-end: var(--space-md);
  inset-inline-start: var(--space-md); // RTL: the right side of the screen
  z-index: var(--z-floating);
}
</style>
