<!--
Developer Header
HE: עמוד מוצר: תמונות (או איור), תיאור, בחירת אפשרויות לפי הקבוצות שהמנהלת הגדירה (ספרה, צבע, גודל, גופן,
HE: צבע אותיות), כיתוב אישי עם מגבלת מילים, כמות, מחיר שמחושב בשרת והוספה לסל כשורה נפרדת; מוצר שאזל מסומן.
HE: קורא ל-GET /api/products/{id} ול-POST /api/products/{id}/quote; מקשר ל-/, ל-/category/:id ול-/cart.
EN: Product page: images (or an illustration), description, choosing options by the groups the admin
EN: set (digit, color, size, font, letter color), custom text with a word limit, quantity, the
EN: server-computed price, and adding to the cart as its own line; a sold-out product is marked.
EN: Calls GET /api/products/{id} and POST /api/products/{id}/quote; links to /, /category/:id, /cart.
-->
<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import { catalogApi, type ProductDetail, type Quote } from '../api/catalog'
import { ApiError, GENERIC_ERROR } from '../api/client'
import AppIcon from '../components/common/AppIcon.vue'
import DevHeader from '../components/dev/DevHeader.vue'
import OptionGroupPicker from '../components/product/OptionGroupPicker.vue'
import ProductGallery from '../components/product/ProductGallery.vue'
import QuantityStepper from '../components/product/QuantityStepper.vue'
import { countWords, normalizeCustomText } from '../lib/customText'
import { formatPrice } from '../lib/price'
import {
  blockingReason,
  customTextError,
  selectedLabels,
  selectedOptionIds,
  type Selection,
} from '../lib/selection'
import { useCartStore } from '../stores/cart'

const QUOTE_DELAY_MS = 250
const NOT_FOUND = 'המוצר לא נמצא. ייתכן שהקישור שגוי או שהמוצר הוסר.'

const route = useRoute()
const cart = useCartStore()

const product = ref<ProductDetail | null>(null)
const loadState = ref<'loading' | 'ready' | 'not-found' | 'error'>('loading')
const loadError = ref('')

const selection = reactive<Selection>({})
const customText = ref('')
const quantity = ref(1)
const attempted = ref(false)

const quote = ref<Quote | null>(null)
const quoteError = ref('')
const adding = ref(false)
const addedMessage = ref('')
let quoteTimer: ReturnType<typeof setTimeout> | undefined
let quoteRequest = 0

const productId = computed(() => Number(route.params.id))
const optionIds = computed(() =>
  product.value ? selectedOptionIds(product.value.option_groups, selection) : [],
)
const normalizedText = computed(() =>
  product.value?.allows_custom_text ? normalizeCustomText(customText.value) : null,
)
const blocked = computed(() =>
  product.value ? blockingReason(product.value, selection, customText.value) : '',
)
const textError = computed(() =>
  product.value ? customTextError(product.value, customText.value) : '',
)
const words = computed(() => countWords(customText.value))

function resetSelection(): void {
  for (const key of Object.keys(selection)) delete selection[Number(key)]
  customText.value = ''
  quantity.value = 1
  attempted.value = false
  quote.value = null
  quoteError.value = ''
  addedMessage.value = ''
}

async function load(): Promise<void> {
  loadState.value = 'loading'
  resetSelection()
  const id = productId.value
  try {
    const result = await catalogApi.product(id)
    if (id !== productId.value) return
    product.value = result
    loadState.value = 'ready'
    document.title = `${result.name} | בית הבלונים`
    requestQuote()
  } catch (error) {
    if (id !== productId.value) return
    product.value = null
    if (error instanceof ApiError && error.status === 404) {
      loadState.value = 'not-found'
    } else {
      loadError.value = error instanceof ApiError ? error.message : GENERIC_ERROR
      loadState.value = 'error'
    }
  }
}

async function fetchQuote(): Promise<Quote | null> {
  if (!product.value) return null
  const current = ++quoteRequest
  try {
    const result = await catalogApi.quote(product.value.id, {
      option_ids: optionIds.value,
      custom_text: normalizedText.value,
      quantity: quantity.value,
    })
    if (current !== quoteRequest) return null
    quote.value = result
    quoteError.value = ''
    return result
  } catch (error) {
    if (current !== quoteRequest) return null
    quote.value = null
    quoteError.value = error instanceof ApiError ? error.message : GENERIC_ERROR
    return null
  }
}

/** Ask the server for the price once the selection is complete; never compute it here. */
function requestQuote(): void {
  clearTimeout(quoteTimer)
  quoteRequest++ // Any answer still on its way is for an older selection.
  quote.value = null
  quoteError.value = ''
  if (!product.value || blocked.value) return
  quoteTimer = setTimeout(fetchQuote, QUOTE_DELAY_MS)
}

async function addToCart(): Promise<void> {
  const current = product.value
  if (!current || adding.value) return
  addedMessage.value = ''
  if (blocked.value) {
    attempted.value = true
    await nextTick()
    document.querySelector<HTMLElement>('[aria-invalid="true"], .field__error')?.scrollIntoView({
      block: 'center',
    })
    return
  }
  adding.value = true
  clearTimeout(quoteTimer)
  const confirmed = await fetchQuote() // The server validates the line before it enters the cart.
  adding.value = false
  if (!confirmed) return
  cart.addLine({
    productId: current.id,
    productName: current.name,
    optionIds: confirmed.option_ids,
    optionLabels: selectedLabels(current.option_groups, selection),
    customText: confirmed.custom_text,
    quantity: confirmed.quantity,
  })
  addedMessage.value = `${current.name} נוסף לסל.`
}

watch(productId, load, { immediate: true })
watch([optionIds, normalizedText, quantity, blocked], () => {
  addedMessage.value = ''
  requestQuote()
})
onBeforeUnmount(() => clearTimeout(quoteTimer))
</script>

<template>
  <div class="container product-page">
    <DevHeader
      name="ProductPage"
      he="עמוד מוצר: בחירת אפשרויות, כיתוב, כמות, מחיר מהשרת והוספה לסל."
      en="Product page: options, custom text, quantity, server price and add to cart."
      links="API: GET /api/products/{id}, POST /api/products/{id}/quote | routes: /, /category/:id, /cart"
    />

    <p v-if="loadState === 'loading'" class="state" aria-busy="true">טוען את המוצר…</p>

    <div v-else-if="loadState === 'not-found'" class="state">
      <h1 class="state__title">המוצר לא נמצא</h1>
      <p>{{ NOT_FOUND }}</p>
      <RouterLink to="/" class="btn btn--primary">חזרה לעמוד הבית</RouterLink>
    </div>

    <div v-else-if="loadState === 'error'" class="state" role="alert">
      <p>{{ loadError }}</p>
      <button type="button" class="btn btn--ghost" @click="load">לנסות שוב</button>
    </div>

    <template v-else-if="product">
      <nav class="crumbs" aria-label="מיקום באתר">
        <RouterLink to="/">ראשי</RouterLink>
        <span aria-hidden="true">›</span>
        <RouterLink :to="`/category/${product.category_id}`">
          {{ product.category_name }}
        </RouterLink>
        <span aria-hidden="true">›</span>
        <span aria-current="page">{{ product.name }}</span>
      </nav>

      <div class="layout">
        <ProductGallery
          :images="product.images"
          :name="product.name"
          :sold-out="!product.in_stock"
        />

        <section class="panel" aria-labelledby="product-title">
          <h1 id="product-title" class="panel__title">{{ product.name }}</h1>
          <p v-if="product.description" class="panel__description">{{ product.description }}</p>

          <p class="price" data-testid="price">
            <template v-if="quote">
              <span class="price__amount">{{ formatPrice(quote.unit_price) }}</span>
              <span v-if="quote.quantity > 1" class="price__note">ליחידה</span>
            </template>
            <template v-else>
              <span v-if="product.option_groups.length" class="price__note">החל מ-</span>
              <span class="price__amount">{{ formatPrice(product.from_price) }}</span>
            </template>
          </p>

          <p v-if="!product.in_stock" class="sold-out" data-testid="sold-out">
            המוצר אזל מהמלאי כרגע ולא ניתן להוסיף אותו לסל.
          </p>

          <form v-else class="choices" novalidate @submit.prevent="addToCart">
            <OptionGroupPicker
              v-for="group in product.option_groups"
              :key="group.id"
              v-model="selection[group.id]"
              :group="group"
              :show-error="attempted"
            />

            <div v-if="product.allows_custom_text && product.max_text_words" class="field">
              <label for="custom-text" class="field__label">
                כיתוב אישי <span class="optional">(רשות)</span>
              </label>
              <textarea
                id="custom-text"
                v-model="customText"
                class="field__input custom-text"
                rows="2"
                maxlength="500"
                :aria-invalid="textError ? 'true' : undefined"
                aria-describedby="custom-text-help"
                data-testid="custom-text"
              ></textarea>
              <p id="custom-text-help" class="field__help text-help">
                <span>עד {{ product.max_text_words }} מילים.</span>
                <span :class="{ 'text-help__count--over': textError }" data-testid="word-count">
                  {{ words }}/{{ product.max_text_words }} מילים
                </span>
              </p>
              <p v-if="textError" class="field__error" role="alert">{{ textError }}</p>
            </div>

            <div class="summary">
              <QuantityStepper v-model="quantity" />
              <p v-if="quote" class="summary__total" data-testid="line-total">
                סה"כ: <strong>{{ formatPrice(quote.line_total) }}</strong>
              </p>
            </div>

            <p v-if="quoteError" class="field__error" role="alert">{{ quoteError }}</p>
            <p v-else-if="attempted && blocked" class="field__error" role="alert">{{ blocked }}</p>

            <button
              type="submit"
              class="btn btn--primary btn--block"
              :disabled="adding"
              data-testid="add-to-cart"
            >
              <AppIcon name="cart" :size="20" />
              {{ adding ? 'מוסיפים…' : 'הוספה לסל' }}
            </button>
            <p v-if="addedMessage" class="added" role="status" data-testid="added">
              <AppIcon name="check" :size="20" /> {{ addedMessage }}
              <RouterLink to="/cart">לעגלה</RouterLink>
            </p>
          </form>
        </section>
      </div>
    </template>
  </div>
</template>

<style scoped lang="scss">
@use '../styles/breakpoints' as bp;

.product-page {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding-block: var(--space-md) var(--space-xl);
}

.state {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-md);
  padding-block: var(--space-xl);
  color: var(--color-text-secondary);
}

.state__title {
  color: var(--color-text-primary);
  font-size: var(--font-size-headline-lg);
  font-weight: var(--font-weight-semibold);
}

.crumbs {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-xs);
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-sm);

  a {
    color: var(--color-text-secondary);
  }

  [aria-current='page'] {
    color: var(--color-text-primary);
    font-weight: var(--font-weight-semibold);
  }
}

.layout {
  display: grid;
  gap: var(--space-lg);

  @include bp.desktop {
    grid-template-columns: minmax(0, 5fr) minmax(0, 6fr);
    align-items: start;
  }
}

.panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding: var(--space-md);
  border: var(--border-hairline);
  border-radius: var(--radius-container);
  background: var(--color-surface);
  box-shadow: var(--shadow-card);

  @include bp.tablet {
    padding: var(--space-lg);
  }
}

.panel__title {
  font-size: var(--font-size-headline-lg);
  font-weight: var(--font-weight-bold);
  line-height: var(--line-height-headline-lg);
}

.panel__description {
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-lg);
  line-height: var(--line-height-body-lg);
}

.price {
  display: flex;
  align-items: baseline;
  gap: var(--space-sm);
  padding-block-end: var(--space-md);
  border-block-end: var(--border-hairline);
}

.price__amount {
  color: var(--color-action-primary);
  font-size: var(--font-size-headline-xl);
  font-weight: var(--font-weight-bold);
  line-height: var(--line-height-headline-xl);
}

.price__note {
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-md);
}

.sold-out {
  padding: var(--space-md);
  border-radius: var(--radius-base);
  background: var(--color-disabled-bg);
  color: var(--color-out-of-stock-text);
  font-weight: var(--font-weight-semibold);
}

.choices {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
}

.optional {
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-sm);
  font-weight: var(--font-weight-regular);
}

.custom-text {
  border-style: dashed;
  border-color: var(--color-accent-gold);
  background: var(--color-page-bg);
  resize: vertical;
}

.text-help {
  display: flex;
  justify-content: space-between;
  gap: var(--space-sm);
}

.text-help__count--over {
  color: var(--color-error);
  font-weight: var(--font-weight-semibold);
}

.summary {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-md);
  padding: var(--space-md);
  border-radius: var(--radius-container);
  background: var(--color-surface-tint);
}

.summary__total {
  font-size: var(--font-size-body-lg);

  strong {
    color: var(--color-action-primary);
    font-size: var(--font-size-headline-md);
  }
}

.added {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-xs);
  color: var(--color-success);
  font-weight: var(--font-weight-medium);

  a {
    color: var(--color-text-gold);
  }
}
</style>
