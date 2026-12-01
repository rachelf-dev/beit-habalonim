<!--
Developer Header
HE: חלון ההתחברות ללקוחות (SPEC 5.5): שדה אחד "טלפון או מייל" עם בדיקה בצד הלקוח ו"שליחת קוד", ואז הזנת
HE: קוד בן 6 ספרות עם שליחה חוזרת אחרי השהיה, והערת מדיניות הפרטיות. נפתח מכפתור האזור האישי בכותרת.
HE: קורא ל-POST /api/auth/request-code ול-POST /api/auth/verify-code דרך מאגר auth; מקשר ל-/privacy.
EN: Customer login modal (SPEC 5.5): one "phone or email" field with client-side validation and
EN: "send code", then a 6-digit code step with a resend after a cooldown, plus the privacy-policy
EN: note. Opened from the header account button. Calls POST /api/auth/request-code and
EN: POST /api/auth/verify-code through the auth store; links to /privacy.
-->
<script setup lang="ts">
import { computed, onBeforeUnmount, ref, toRef, watch } from 'vue'

import type { Channel } from '../../api/auth'
import { ApiError, GENERIC_ERROR } from '../../api/client'
import { useDialogFocus } from '../../composables/useDialogFocus'
import {
  CODE_LENGTH,
  INVALID_CODE,
  INVALID_IDENTIFIER,
  identifierType,
  isValidCode,
} from '../../lib/identifier'
import { useAuthStore } from '../../stores/auth'
import AppIcon from '../common/AppIcon.vue'
import DevHeader from '../dev/DevHeader.vue'

const auth = useAuthStore()
const open = toRef(auth, 'loginOpen')
const dialog = ref<HTMLElement | null>(null)

type Step = 'identifier' | 'code'
const step = ref<Step>('identifier')
const identifier = ref('')
const code = ref('')
const fieldError = ref('')
const formError = ref('')
const sentMessage = ref('')
const channel = ref<Channel>('email')
const busy = ref(false)
const cooldown = ref(0)
let timer: ReturnType<typeof setInterval> | undefined

const stepTitle = computed(() =>
  step.value === 'identifier'
    ? 'נשלח לך קוד חד-פעמי בוואטסאפ (לטלפון) או במייל.'
    : channel.value === 'whatsapp'
      ? 'הזנת הקוד שקיבלת בוואטסאפ.'
      : 'הזנת הקוד שקיבלת במייל.',
)

useDialogFocus(open, dialog, close)

function close(): void {
  auth.closeLogin()
}

function reset(): void {
  step.value = 'identifier'
  identifier.value = ''
  code.value = ''
  fieldError.value = ''
  formError.value = ''
  sentMessage.value = ''
  busy.value = false
  stopCooldown()
}

watch(open, (isOpen) => {
  document.body.style.overflow = isOpen ? 'hidden' : ''
  if (!isOpen) reset()
})

function startCooldown(seconds: number): void {
  stopCooldown()
  cooldown.value = Math.max(0, Math.ceil(seconds))
  if (!cooldown.value) return
  timer = setInterval(() => {
    cooldown.value -= 1
    if (cooldown.value <= 0) stopCooldown()
  }, 1000)
}

function stopCooldown(): void {
  if (timer !== undefined) clearInterval(timer)
  timer = undefined
  cooldown.value = 0
}

onBeforeUnmount(() => {
  stopCooldown()
  document.body.style.overflow = ''
})

function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : GENERIC_ERROR
}

async function sendCode(): Promise<void> {
  formError.value = ''
  const type = identifierType(identifier.value)
  if (!type) {
    fieldError.value = INVALID_IDENTIFIER
    return
  }
  fieldError.value = ''
  busy.value = true
  try {
    const result = await auth.requestCode(identifier.value.trim())
    sentMessage.value = result.message
    channel.value = result.channel
    code.value = ''
    step.value = 'code'
    startCooldown(result.resend_after_seconds)
  } catch (error) {
    formError.value = messageOf(error)
    if (error instanceof ApiError && error.retryAfter && step.value === 'code') {
      startCooldown(error.retryAfter)
    }
  } finally {
    busy.value = false
  }
}

async function verify(): Promise<void> {
  formError.value = ''
  if (!isValidCode(code.value)) {
    fieldError.value = INVALID_CODE
    return
  }
  fieldError.value = ''
  busy.value = true
  try {
    await auth.verifyCode(identifier.value.trim(), code.value.trim())
  } catch (error) {
    formError.value = messageOf(error)
    code.value = ''
  } finally {
    busy.value = false
  }
}

function changeIdentifier(): void {
  step.value = 'identifier'
  code.value = ''
  fieldError.value = ''
  formError.value = ''
  stopCooldown()
}

function onCodeInput(event: Event): void {
  // Digits only; pasted codes with spaces ("123 456") still work.
  code.value = (event.target as HTMLInputElement).value.replace(/\D/g, '').slice(0, CODE_LENGTH)
}
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="backdrop" data-testid="login-backdrop" @mousedown.self="close">
      <section
        ref="dialog"
        class="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="login-title"
        aria-describedby="login-subtitle"
        tabindex="-1"
      >
        <DevHeader
          name="LoginModal"
          he="חלון התחברות בקוד חד-פעמי: טלפון או מייל, שליחת קוד, אימות ושליחה חוזרת."
          en="One-time-code login modal: phone or email, send code, verify and resend."
          links="API: POST /api/auth/request-code, POST /api/auth/verify-code | page: /privacy"
        />
        <button type="button" class="close btn btn--ghost" aria-label="סגירה" @click="close">
          <AppIcon name="close" />
        </button>

        <h2 id="login-title" class="title">התחברות לאזור האישי</h2>
        <p id="login-subtitle" class="subtitle">{{ stepTitle }}</p>

        <ol class="steps" aria-label="שלבי ההתחברות">
          <li :aria-current="step === 'identifier' ? 'step' : undefined">
            <span class="steps__num">1</span> שליחת קוד
          </li>
          <li :aria-current="step === 'code' ? 'step' : undefined">
            <span class="steps__num">2</span> אימות הקוד
          </li>
        </ol>

        <form v-if="step === 'identifier'" class="form" novalidate @submit.prevent="sendCode">
          <div class="field">
            <label class="field__label" for="login-identifier">טלפון או מייל</label>
            <input
              id="login-identifier"
              v-model="identifier"
              class="field__input"
              type="text"
              dir="auto"
              autocomplete="username"
              inputmode="email"
              placeholder="050-0000000 או name@example.com"
              maxlength="254"
              autofocus
              :aria-invalid="fieldError ? 'true' : 'false'"
              :aria-describedby="fieldError ? 'login-identifier-error' : 'login-identifier-help'"
            />
            <p v-if="fieldError" id="login-identifier-error" class="field__error" role="alert">
              {{ fieldError }}
            </p>
            <p v-else id="login-identifier-help" class="field__help">
              טלפון נייד מקבל את הקוד בוואטסאפ, וכתובת מייל מקבלת אותו במייל.
            </p>
          </div>

          <p class="privacy">
            מסירת הפרטים כפופה
            <RouterLink to="/privacy" @click="close">למדיניות הפרטיות</RouterLink>.
          </p>

          <p v-if="formError" class="form-error" role="alert">{{ formError }}</p>

          <button type="submit" class="btn btn--primary btn--block" :disabled="busy">
            {{ busy ? 'שולחים…' : 'שליחת קוד' }}
          </button>
        </form>

        <form v-else class="form" novalidate @submit.prevent="verify">
          <p class="sent" role="status">{{ sentMessage }}</p>
          <div class="field">
            <label class="field__label" for="login-code">קוד בן {{ CODE_LENGTH }} ספרות</label>
            <input
              id="login-code"
              :value="code"
              class="field__input field__input--code"
              type="text"
              dir="ltr"
              inputmode="numeric"
              autocomplete="one-time-code"
              :maxlength="CODE_LENGTH"
              autofocus
              :aria-invalid="fieldError ? 'true' : 'false'"
              :aria-describedby="fieldError ? 'login-code-error' : undefined"
              @input="onCodeInput"
            />
            <p v-if="fieldError" id="login-code-error" class="field__error" role="alert">
              {{ fieldError }}
            </p>
          </div>

          <p v-if="formError" class="form-error" role="alert">{{ formError }}</p>

          <button type="submit" class="btn btn--primary btn--block" :disabled="busy">
            {{ busy ? 'בודקים…' : 'אימות וכניסה' }}
          </button>

          <div class="secondary-actions">
            <button
              type="button"
              class="btn btn--link"
              :disabled="busy || cooldown > 0"
              @click="sendCode"
            >
              {{ cooldown > 0 ? `שליחה חוזרת בעוד ${cooldown} שניות` : 'שליחת קוד חדש' }}
            </button>
            <button type="button" class="btn btn--link" :disabled="busy" @click="changeIdentifier">
              שינוי טלפון או מייל
            </button>
          </div>
        </form>
      </section>
    </div>
  </Teleport>
</template>

<style scoped lang="scss">
@use '../../styles/breakpoints' as bp;

.backdrop {
  position: fixed;
  inset: 0;
  z-index: var(--z-modal);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  background: var(--color-backdrop);

  @include bp.tablet {
    align-items: center;
    padding: var(--space-lg);
  }
}

.modal {
  position: relative;
  inline-size: 100%;
  max-inline-size: 28rem;
  max-block-size: 100dvh;
  overflow-y: auto;
  padding: var(--space-lg);
  border-start-start-radius: var(--radius-specialty);
  border-start-end-radius: var(--radius-specialty);
  background: var(--color-surface);
  box-shadow: var(--shadow-overlay);

  @include bp.tablet {
    border-radius: var(--radius-specialty);
    padding: var(--space-xl);
  }

  &:focus {
    outline: none;
  }
}

.close {
  position: absolute;
  inset-block-start: var(--space-sm);
  inset-inline-end: var(--space-sm);
  inline-size: var(--icon-button-size);
  min-block-size: var(--icon-button-size);
  padding: 0;
  border-radius: var(--radius-pill);
}

.title {
  margin-block-start: var(--space-md);
  padding-inline-end: var(--icon-button-size);
  font-size: var(--font-size-headline-lg);
  font-weight: var(--font-weight-bold);
  line-height: var(--line-height-headline-lg);
}

.subtitle {
  margin-block-start: var(--space-xs);
  color: var(--color-text-secondary);
}

.steps {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-xs);
  margin-block: var(--space-lg);
  padding: var(--space-xs);
  border-radius: var(--radius-container);
  background: var(--color-surface-tint);
  list-style: none;
  font-size: var(--font-size-label-lg);
  color: var(--color-text-secondary);

  li {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: var(--space-sm);
    padding: var(--space-sm);
    border-radius: var(--radius-base);
  }

  li[aria-current='step'] {
    background: var(--color-surface);
    color: var(--color-action-primary);
    font-weight: var(--font-weight-semibold);
    box-shadow: var(--shadow-card);
  }
}

.steps__num {
  display: inline-grid;
  place-items: center;
  inline-size: 1.5rem;
  block-size: 1.5rem;
  border-radius: var(--radius-pill);
  background: var(--color-border-soft);
  color: var(--color-text-primary);
  font-size: var(--font-size-label-md);

  [aria-current='step'] & {
    background: var(--color-action-primary);
    color: var(--color-on-action);
  }
}

.form {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.field__input--code {
  font-size: var(--font-size-headline-md);
  letter-spacing: 0.4em;
  text-align: center;
}

.privacy {
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-sm);
  line-height: var(--line-height-body-sm);

  a {
    color: var(--color-text-gold);
    font-weight: var(--font-weight-medium);
  }
}

.sent {
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-base);
  background: var(--color-surface-tint);
  font-size: var(--font-size-body-sm);
  line-height: var(--line-height-body-sm);
}

.form-error {
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-base);
  background: var(--color-error-bg);
  color: var(--color-error);
  font-size: var(--font-size-body-sm);
  line-height: var(--line-height-body-sm);
}

.secondary-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: var(--space-sm);
}
</style>
