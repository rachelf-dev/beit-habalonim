<!--
Developer Header
HE: בחירת אפשרות אחת מתוך קבוצה (צבע, גודל, ספרה, גופן, צבע אותיות) כשבבים עם תוספת המחיר; לקבוצת רשות
HE: יש גם "ללא". אין קריאות API; מקבל קבוצה מ-GET /api/products/{id} ומחזיר לעמוד המוצר את הבחירה.
EN: Picks one option of a group (color, size, digit, font, letter color) as chips with their price
EN: delta; an optional group also has "none". No API calls; gets a group from
EN: GET /api/products/{id} and returns the choice to the product page.
-->
<script setup lang="ts">
import { computed } from 'vue'

import type { OptionGroup } from '../../api/catalog'
import { formatDelta } from '../../lib/price'
import DevHeader from '../dev/DevHeader.vue'

const props = defineProps<{ group: OptionGroup; showError: boolean }>()
const model = defineModel<number | null>({ default: null })

const inputName = computed(() => `option-group-${props.group.id}`)
const errorId = computed(() => `${inputName.value}-error`)
const invalid = computed(() => props.showError && props.group.is_required && !model.value)
const chosenLabel = computed(
  () => props.group.options.find((o) => o.id === model.value)?.value ?? '',
)
</script>

<template>
  <fieldset
    class="group"
    :aria-describedby="invalid ? errorId : undefined"
    data-testid="option-group"
  >
    <legend class="group__legend">
      {{ group.name }}
      <span v-if="!group.is_required" class="group__optional">(רשות)</span>
      <span v-if="chosenLabel" class="group__chosen">{{ chosenLabel }}</span>
    </legend>
    <div class="chips">
      <label v-if="!group.is_required" class="chip">
        <input v-model="model" type="radio" class="chip__input" :name="inputName" :value="null" />
        <span class="chip__text">ללא</span>
      </label>
      <label v-for="option in group.options" :key="option.id" class="chip">
        <input
          v-model="model"
          type="radio"
          class="chip__input"
          :name="inputName"
          :value="option.id"
          :required="group.is_required"
        />
        <span class="chip__text">{{ option.value }}</span>
        <span v-if="formatDelta(option.price_delta)" class="chip__delta" dir="ltr">
          {{ formatDelta(option.price_delta) }}
        </span>
      </label>
    </div>
    <p v-if="invalid" :id="errorId" class="field__error">נא לבחור {{ group.name }}.</p>
    <DevHeader
      name="OptionGroupPicker"
      he="שבבי בחירה לקבוצת אפשרויות אחת, עם תוספת המחיר."
      en="Choice chips for one option group, with the price delta."
      links="data: GET /api/products/{id} (option_groups)"
    />
  </fieldset>
</template>

<style scoped lang="scss">
.group {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  margin: 0;
  padding: 0;
  border: none;
}

.group__legend {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--space-xs) var(--space-sm);
  margin-block-end: var(--space-sm);
  padding: 0;
  font-size: var(--font-size-label-lg);
  font-weight: var(--font-weight-semibold);
}

.group__optional {
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-sm);
  font-weight: var(--font-weight-regular);
}

.group__chosen {
  color: var(--color-action-primary);
  font-weight: var(--font-weight-medium);
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
}

.chip {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  min-inline-size: var(--icon-button-size);
  min-block-size: var(--icon-button-size);
  justify-content: center;
  padding-inline: var(--space-md);
  border: var(--border-hairline);
  border-radius: var(--radius-base);
  background: var(--color-surface);
  box-shadow: var(--shadow-card);
  cursor: pointer;
  transition:
    border-color var(--transition-fast),
    background-color var(--transition-fast);

  &:hover {
    background: var(--color-surface-tint);
  }

  &:has(.chip__input:checked) {
    border-color: var(--color-action-primary);
    background: var(--color-surface-tint);
    color: var(--color-action-primary);
  }

  &:has(.chip__input:focus-visible) {
    outline: var(--focus-outline);
    outline-offset: var(--focus-outline-offset);
  }
}

.chip__input {
  position: absolute;
  opacity: 0;
  pointer-events: none;
}

.chip__text {
  font-size: var(--font-size-label-lg);
  font-weight: var(--font-weight-medium);
}

.chip__delta {
  color: var(--color-text-gold);
  font-size: var(--font-size-label-sm);
  font-weight: var(--font-weight-semibold);
}
</style>
