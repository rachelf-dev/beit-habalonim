<!--
Developer Header
HE: הכותרת העליונה: לוגו שמקשר לעמוד הבית, שורת חיפוש שמובילה ל-/search, כפתור האזור האישי (פותח את
HE: חלון ההתחברות, או תפריט עם יציאה למחובר) ועגלה עם מספר פריטים, ותפריט הקטגוריות מתחתיה.
HE: מקשר ל-/, ל-/search ול-/cart; קורא ל-POST /api/auth/logout דרך מאגר auth.
EN: Top header: logo linking home, search bar that opens /search, account button (opens the
EN: login modal, or a menu with logout when logged in) and the cart with its item count, with the
EN: category menu below. Links to /, /search and /cart; calls POST /api/auth/logout via the auth store.
-->
<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ApiError, GENERIC_ERROR } from '../../api/client'
import { useAuthStore } from '../../stores/auth'
import { useCartStore } from '../../stores/cart'
import AppIcon from '../common/AppIcon.vue'
import DevHeader from '../dev/DevHeader.vue'
import CategoryNav from './CategoryNav.vue'

const auth = useAuthStore()
const cart = useCartStore()
const route = useRoute()
const router = useRouter()

const searchText = ref('')
watch(
  () => (route.name === 'search' ? route.query.q : undefined),
  (q) => {
    searchText.value = typeof q === 'string' ? q : ''
  },
  { immediate: true },
)

function search(): void {
  const q = searchText.value.trim()
  router.push(q ? { name: 'search', query: { q } } : { name: 'search' })
}

const menuOpen = ref(false)
const menuRoot = ref<HTMLElement | null>(null)
const logoutError = ref('')

function onAccountClick(): void {
  if (auth.isLoggedIn) menuOpen.value = !menuOpen.value
  else auth.openLogin()
}

async function logout(): Promise<void> {
  logoutError.value = ''
  try {
    await auth.logout()
    menuOpen.value = false
  } catch (error) {
    logoutError.value = error instanceof ApiError ? error.message : GENERIC_ERROR
  }
}

function onDocumentClick(event: MouseEvent): void {
  if (menuRoot.value && !menuRoot.value.contains(event.target as Node)) menuOpen.value = false
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') menuOpen.value = false
}

watch(menuOpen, (isOpen) => {
  if (isOpen) {
    document.addEventListener('click', onDocumentClick)
    document.addEventListener('keydown', onKeydown)
  } else {
    document.removeEventListener('click', onDocumentClick)
    document.removeEventListener('keydown', onKeydown)
    logoutError.value = ''
  }
})

onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <header class="site-header">
    <div class="container bar">
      <RouterLink to="/" class="logo" aria-label="בית הבלונים – לעמוד הבית">
        <span class="logo__mark"><AppIcon name="balloon" /></span>
        <span class="logo__text">בית הבלונים</span>
      </RouterLink>

      <form class="search" role="search" data-testid="search-form" @submit.prevent="search">
        <label for="site-search" class="visually-hidden">חיפוש מוצרים</label>
        <AppIcon name="search" :size="20" class="search__icon" />
        <input
          id="site-search"
          v-model="searchText"
          class="search__input"
          type="search"
          name="q"
          maxlength="100"
          placeholder="חיפוש בלון, צבע או מספר…"
          enterkeyhint="search"
        />
      </form>

      <div class="actions">
        <div ref="menuRoot" class="account">
          <button
            type="button"
            class="icon-btn"
            :aria-label="
              auth.isLoggedIn ? `האזור האישי של ${auth.displayName}` : 'התחברות לאזור האישי'
            "
            :aria-expanded="auth.isLoggedIn ? menuOpen : undefined"
            :aria-haspopup="auth.isLoggedIn ? 'true' : 'dialog'"
            data-testid="account-button"
            @click.stop="onAccountClick"
          >
            <AppIcon name="user" />
            <span class="icon-btn__label">{{ auth.isLoggedIn ? 'האזור שלי' : 'התחברות' }}</span>
          </button>
          <div v-if="menuOpen" class="menu" data-testid="account-menu">
            <p class="menu__name" dir="auto">{{ auth.displayName }}</p>
            <button type="button" class="btn btn--ghost menu__item" @click="logout">
              <AppIcon name="logout" :size="20" /> התנתקות
            </button>
            <p v-if="logoutError" class="field__error" role="alert">{{ logoutError }}</p>
          </div>
        </div>

        <RouterLink
          to="/cart"
          class="icon-btn"
          :aria-label="cart.itemCount ? `עגלת קניות, ${cart.itemCount} פריטים` : 'עגלת קניות, ריקה'"
        >
          <AppIcon name="cart" />
          <span class="icon-btn__label">עגלה</span>
          <span v-if="cart.itemCount" class="badge" aria-hidden="true">{{ cart.itemCount }}</span>
        </RouterLink>
      </div>
    </div>
    <CategoryNav />
    <DevHeader
      name="AppHeader"
      he="כותרת: לוגו, חיפוש מוצרים, אזור אישי/התחברות ועגלה, ותפריט קטגוריות."
      en="Header: logo, product search, account/login and cart, plus the category menu."
      links="routes: /, /search?q, /cart | API: POST /api/auth/logout"
    />
  </header>
</template>

<style scoped lang="scss">
@use '../../styles/breakpoints' as bp;

.site-header {
  position: sticky;
  inset-block-start: 0;
  z-index: var(--z-header);
  border-block-end: var(--border-hairline);
  background: var(--color-surface);
}

.bar {
  display: grid;
  grid-template-areas:
    'logo actions'
    'search search';
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: var(--space-sm) var(--space-md);
  padding-block: var(--space-sm);

  @include bp.tablet {
    grid-template-areas: 'logo search actions';
    grid-template-columns: auto minmax(0, 1fr) auto;
    gap: var(--space-lg);
  }
}

.logo {
  grid-area: logo;
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
  min-block-size: var(--icon-button-size);
  color: var(--color-action-primary);
  text-decoration: none;
}

.logo__mark {
  display: grid;
  place-items: center;
  inline-size: 2.5rem;
  block-size: 2.5rem;
  border-radius: var(--radius-pill);
  background: var(--color-surface-tint);
  border: 1px solid var(--color-accent-gold);
}

.logo__text {
  font-size: var(--font-size-headline-md);
  font-weight: var(--font-weight-bold);
  line-height: var(--line-height-headline-md);
}

.search {
  grid-area: search;
  position: relative;
  inline-size: 100%;
  max-inline-size: 40rem;
  justify-self: center;
}

.search__icon {
  position: absolute;
  inset-block-start: 50%;
  inset-inline-start: var(--space-md);
  transform: translateY(-50%);
  color: var(--color-text-secondary);
}

.search__input {
  inline-size: 100%;
  min-block-size: var(--icon-button-size);
  padding-block: var(--space-sm);
  padding-inline: calc(var(--space-md) * 2 + 1.25rem) var(--space-md);
  border: var(--border-input-width) solid var(--color-border-soft);
  border-radius: var(--radius-pill);
  background: var(--color-page-bg);
  font-size: var(--font-size-body-sm);

  &::placeholder {
    color: var(--color-text-secondary);
  }

  &:focus-visible {
    border-color: var(--color-action-primary);
    outline: none;
    box-shadow: var(--focus-glow);
  }
}

.actions {
  grid-area: actions;
  display: flex;
  align-items: center;
  gap: var(--space-xs);
}

.account {
  position: relative;
}

.icon-btn {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  min-inline-size: var(--icon-button-size);
  min-block-size: var(--icon-button-size);
  padding-inline: var(--space-sm);
  border: none;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--color-text-primary);
  font-size: var(--font-size-label-md);
  font-weight: var(--font-weight-medium);
  text-decoration: none;
  cursor: pointer;

  &:hover {
    background: var(--color-surface-tint);
  }
}

.icon-btn__label {
  display: none;

  @include bp.tablet {
    display: inline;
  }
}

.badge {
  position: absolute;
  inset-block-start: 0;
  inset-inline-end: 0;
  display: grid;
  place-items: center;
  min-inline-size: 1.25rem;
  block-size: 1.25rem;
  padding-inline: var(--space-xs);
  border-radius: var(--radius-pill);
  background: var(--color-action-primary);
  color: var(--color-on-action);
  font-size: var(--font-size-label-sm);
  font-weight: var(--font-weight-semibold);
}

.menu {
  position: absolute;
  inset-block-start: calc(100% + var(--space-xs));
  inset-inline-end: 0;
  z-index: var(--z-floating);
  min-inline-size: 13rem;
  padding: var(--space-sm);
  border: var(--border-hairline);
  border-radius: var(--radius-container);
  background: var(--color-surface);
  box-shadow: var(--shadow-overlay);
}

.menu__name {
  padding: var(--space-sm);
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-sm);
  overflow-wrap: anywhere;
}

.menu__item {
  justify-content: flex-start;
  inline-size: 100%;
}
</style>
