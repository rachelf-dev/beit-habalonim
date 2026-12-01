<!--
Developer Header
HE: בורר כמות עם כפתורי פלוס ומינוס, בין 1 ל-99 (אותה מגבלה כמו בשרת). אין קריאות API; משמש את עמוד המוצר.
HE: אין קישורים לדפים אחרים.
EN: Quantity stepper with plus and minus buttons, from 1 to 99 (the server's limit). No API calls;
EN: used by the product page. No links to other pages.
-->
<script setup lang="ts">
import { MAX_QUANTITY } from '../../api/catalog'
import AppIcon from '../common/AppIcon.vue'
import DevHeader from '../dev/DevHeader.vue'

defineProps<{ disabled?: boolean }>()
const model = defineModel<number>({ required: true })

function step(by: number): void {
  model.value = Math.min(Math.max(model.value + by, 1), MAX_QUANTITY)
}
</script>

<template>
  <div class="stepper" role="group" aria-labelledby="quantity-label">
    <span id="quantity-label" class="stepper__label">כמות:</span>
    <div class="stepper__controls">
      <button
        type="button"
        class="stepper__btn"
        aria-label="הוספת יחידה"
        :disabled="disabled || model >= MAX_QUANTITY"
        data-testid="quantity-plus"
        @click="step(1)"
      >
        <AppIcon name="plus" :size="20" />
      </button>
      <output class="stepper__value" aria-live="polite" data-testid="quantity">{{ model }}</output>
      <button
        type="button"
        class="stepper__btn"
        aria-label="הורדת יחידה"
        :disabled="disabled || model <= 1"
        data-testid="quantity-minus"
        @click="step(-1)"
      >
        <AppIcon name="minus" :size="20" />
      </button>
    </div>
    <DevHeader
      name="QuantityStepper"
      he="בורר כמות 1 עד 99."
      en="Quantity stepper, 1 to 99."
      links="used by: /product/:id"
    />
  </div>
</template>

<style scoped lang="scss">
.stepper {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-sm);
}

.stepper__label {
  font-size: var(--font-size-label-lg);
  font-weight: var(--font-weight-semibold);
}

.stepper__controls {
  display: inline-flex;
  align-items: center;
  border: var(--border-input-width) solid var(--color-border-soft);
  border-radius: var(--radius-base);
  background: var(--color-surface);
}

.stepper__btn {
  display: grid;
  place-items: center;
  inline-size: var(--icon-button-size);
  block-size: var(--icon-button-size);
  border: none;
  background: transparent;
  color: var(--color-text-primary);
  cursor: pointer;

  &:disabled {
    color: var(--color-disabled-text);
    cursor: not-allowed;
  }
}

.stepper__value {
  min-inline-size: 2.5rem;
  font-size: var(--font-size-label-lg);
  font-weight: var(--font-weight-semibold);
  text-align: center;
}
</style>
