<!--
Developer Header
HE: רכיב השורש של האפליקציה: הכותרת, הדף הנוכחי לפי ה-Router, התחתית, בועת המשוב, המקום השמור לעוזר ה-AI
HE: וחלון ההתחברות. בטעינה בודק אם הלקוח מחובר (GET /api/auth/me); מחובר לכל הדפים דרך ה-Router.
EN: Root component: header, the current page from the router, footer, feedback bubble, the reserved
EN: AI assistant slot and the login modal. On load it checks the logged-in customer
EN: (GET /api/auth/me); linked to every page through the router.
-->
<script setup lang="ts">
import { onMounted } from 'vue'

import LoginModal from './components/auth/LoginModal.vue'
import DevHeader from './components/dev/DevHeader.vue'
import FeedbackBubble from './components/feedback/FeedbackBubble.vue'
import AiAssistantSlot from './components/layout/AiAssistantSlot.vue'
import AppFooter from './components/layout/AppFooter.vue'
import AppHeader from './components/layout/AppHeader.vue'
import { useAuthStore } from './stores/auth'

const auth = useAuthStore()
onMounted(() => {
  // A failure here only means the header shows the login button.
  auth.fetchMe().catch(() => undefined)
})
</script>

<template>
  <a href="#main" class="skip-link">דילוג לתוכן הראשי</a>
  <AppHeader />
  <main id="main" tabindex="-1">
    <RouterView />
  </main>
  <AppFooter />
  <FeedbackBubble />
  <AiAssistantSlot />
  <LoginModal />
  <DevHeader
    name="App"
    he="שלד האתר: כותרת, דף, תחתית, רכיבים צפים וחלון התחברות."
    en="Site shell: header, page, footer, floating elements and login modal."
    links="API: GET /api/auth/me"
  />
</template>

<style scoped lang="scss">
.skip-link {
  position: absolute;
  inset-block-start: var(--space-sm);
  inset-inline-start: var(--space-sm);
  z-index: var(--z-modal);
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-base);
  background: var(--color-action-primary);
  color: var(--color-on-action);
  transform: translateY(-200%);

  &:focus {
    transform: none;
  }
}

main {
  min-block-size: 60vh;

  &:focus {
    outline: none;
  }
}
</style>
