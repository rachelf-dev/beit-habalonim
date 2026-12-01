<!--
Developer Header
HE: בועת משוב צפה (שמאל למטה): מציגה שהאתר בפיתוח ומאפשרת לכל מבקר לשלוח משוב או דיווח על תקלה, עם פרטי
HE: קשר לא חובה; בדיקה בצד הלקוח ושוב בשרת. ההודעה נשלחת למנהלת במייל בלבד דרך POST /api/feedback.
EN: Floating feedback bubble (bottom left): says the site is in development and lets any visitor send
EN: feedback or a bug report, with optional contact details; checked on the client and again on the
EN: server. Sent to the admin by email only through POST /api/feedback.
-->
<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import { ApiError, GENERIC_ERROR } from '../../api/client'
import { publicApi } from '../../api/public'
import { useDialogFocus } from '../../composables/useDialogFocus'
import {
  MESSAGE_MAX,
  contactError as checkContact,
  messageError as checkMessage,
  messageLength,
} from '../../lib/feedback'
import AppIcon from '../common/AppIcon.vue'
import DevHeader from '../dev/DevHeader.vue'

const route = useRoute()
const open = ref(false)
const panel = ref<HTMLElement | null>(null)

const message = ref('')
const contact = ref('')
const messageError = ref('')
const contactError = ref('')
const formError = ref('')
const sentMessage = ref('')
const busy = ref(false)

const length = computed(() => messageLength(message.value))

useDialogFocus(open, panel, () => (open.value = false), { trap: false })

watch(open, (isOpen) => {
  if (isOpen && sentMessage.value) {
    // A new opening after a successful send starts with an empty form.
    sentMessage.value = ''
    message.value = ''
    contact.value = ''
  }
})

function validate(): boolean {
  messageError.value = checkMessage(message.value)
  contactError.value = checkContact(contact.value)
  return !messageError.value && !contactError.value
}

async function submit(): Promise<void> {
  formError.value = ''
  if (!validate()) return
  busy.value = true
  try {
    const result = await publicApi.sendFeedback({
      message: message.value,
      contact: contact.value.trim() || null,
      page: route.fullPath,
    })
    sentMessage.value = result.message
  } catch (error) {
    formError.value = error instanceof ApiError ? error.message : GENERIC_ERROR
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="feedback">
    <section
      v-if="open"
      id="feedback-panel"
      ref="panel"
      class="panel"
      role="dialog"
      aria-labelledby="feedback-title"
      tabindex="-1"
    >
      <DevHeader
        name="FeedbackBubble"
        he="בועת משוב: הודעה שהאתר בפיתוח וטופס משוב או דיווח על תקלה (מייל למנהלת)."
        en="Feedback bubble: site-in-development note and a feedback/bug form (email to admin)."
        links="API: POST /api/feedback"
      />
      <div class="panel__head">
        <h2 id="feedback-title" class="panel__title">האתר בפיתוח 🎈</h2>
        <button type="button" class="close" aria-label="סגירת חלון המשוב" @click="open = false">
          <AppIcon name="close" :size="20" />
        </button>
      </div>
      <p class="panel__note">
        האתר עדיין נבנה, וייתכן שחלק מהדברים לא עובדים כמו שצריך. נשמח לשמוע מה דעתך או על כל תקלה
        שמצאת.
      </p>

      <p v-if="sentMessage" class="sent" role="status">{{ sentMessage }}</p>

      <form v-else class="form" novalidate @submit.prevent="submit">
        <div class="field">
          <label class="field__label" for="feedback-message">ההודעה שלך</label>
          <textarea
            id="feedback-message"
            v-model="message"
            class="field__input textarea"
            rows="4"
            :maxlength="MESSAGE_MAX"
            autofocus
            :aria-invalid="messageError ? 'true' : 'false'"
            aria-describedby="feedback-message-count feedback-message-error"
          ></textarea>
          <p id="feedback-message-count" class="field__help count">
            {{ length }}/{{ MESSAGE_MAX }}
          </p>
          <p v-if="messageError" id="feedback-message-error" class="field__error" role="alert">
            {{ messageError }}
          </p>
        </div>

        <div class="field">
          <label class="field__label" for="feedback-contact">טלפון או מייל לחזרה (לא חובה)</label>
          <input
            id="feedback-contact"
            v-model="contact"
            class="field__input"
            type="text"
            dir="auto"
            autocomplete="email"
            maxlength="254"
            :aria-invalid="contactError ? 'true' : 'false'"
            :aria-describedby="contactError ? 'feedback-contact-error' : undefined"
          />
          <p v-if="contactError" id="feedback-contact-error" class="field__error" role="alert">
            {{ contactError }}
          </p>
        </div>

        <p v-if="formError" class="form-error" role="alert">{{ formError }}</p>

        <button type="submit" class="btn btn--primary btn--block" :disabled="busy">
          {{ busy ? 'שולחים…' : 'שליחה' }}
        </button>
      </form>
    </section>

    <button
      type="button"
      class="bubble"
      :aria-expanded="open"
      aria-controls="feedback-panel"
      data-testid="feedback-bubble"
      @click="open = !open"
    >
      <AppIcon name="chat" />
      <span class="bubble__label">משוב</span>
    </button>
  </div>
</template>

<style scoped lang="scss">
.feedback {
  position: fixed;
  inset-block-end: var(--space-md);
  inset-inline-end: var(--space-md); // RTL: the left side of the screen
  z-index: var(--z-floating);
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: var(--space-sm);
}

.bubble {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  min-block-size: var(--icon-button-size);
  padding-inline: var(--space-md);
  border: 1px solid var(--color-accent-gold);
  border-radius: var(--radius-pill);
  background: var(--color-surface);
  color: var(--color-text-gold);
  font-size: var(--font-size-label-lg);
  font-weight: var(--font-weight-semibold);
  box-shadow: var(--shadow-overlay);
  cursor: pointer;

  &:hover {
    background: var(--color-surface-tint);
  }
}

.panel {
  inline-size: min(22rem, calc(100vw - 2 * var(--space-md)));
  max-block-size: calc(100dvh - 6rem);
  overflow-y: auto;
  padding: var(--space-md);
  border: var(--border-hairline);
  border-radius: var(--radius-container);
  background: var(--color-surface);
  box-shadow: var(--shadow-overlay);

  &:focus {
    outline: none;
  }
}

.panel__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.panel__title {
  font-size: var(--font-size-headline-sm);
  font-weight: var(--font-weight-semibold);
  line-height: var(--line-height-headline-sm);
}

.close {
  display: grid;
  place-items: center;
  inline-size: var(--icon-button-size);
  block-size: var(--icon-button-size);
  border: none;
  border-radius: var(--radius-pill);
  background: transparent;
  cursor: pointer;

  &:hover {
    background: var(--color-surface-tint);
  }
}

.panel__note {
  margin-block: var(--space-xs) var(--space-md);
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-sm);
  line-height: var(--line-height-body-sm);
}

.form {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.textarea {
  resize: vertical;
}

.count {
  text-align: end;
}

.sent {
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-base);
  background: var(--color-surface-tint);
  color: var(--color-success);
  font-weight: var(--font-weight-medium);
}

.form-error {
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-base);
  background: var(--color-error-bg);
  color: var(--color-error);
  font-size: var(--font-size-body-sm);
}
</style>
