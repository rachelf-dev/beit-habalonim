<!--
Developer Header
HE: כרטיס מוצר בגריד הקטלוג: תמונה (או איור כשאין), שם ומחיר "החל מ"; מוצר בלי אפשרויות נוסף לסל
HE: ישירות, ומוצר עם אפשרויות מוביל לבחירה בעמוד המוצר. אין קריאות API; מקשר ל-/product/:id ולמאגר העגלה.
EN: Product card in the catalog grid: image (or an illustration), name and "from" price; a product
EN: with no options is added to the cart directly, one with options links to its page to choose.
EN: No API calls; links to /product/:id and uses the cart store.
-->
<script setup lang="ts">
import { computed, ref } from 'vue'

import type { ProductCard } from '../../api/catalog'
import { formatPrice } from '../../lib/price'
import { useCartStore } from '../../stores/cart'
import AppIcon from '../common/AppIcon.vue'
import BalloonIllustration from '../common/BalloonIllustration.vue'
import DevHeader from '../dev/DevHeader.vue'

const props = defineProps<{ product: ProductCard; index: number }>()

const cart = useCartStore()
const added = ref(false)
const link = computed(() => `/product/${props.product.id}`)
const priceLabel = computed(() =>
  props.product.has_options
    ? `החל מ-${formatPrice(props.product.from_price)}`
    : formatPrice(props.product.from_price),
)

function quickAdd(): void {
  cart.addLine({
    productId: props.product.id,
    productName: props.product.name,
    optionIds: [],
    optionLabels: [],
    customText: null,
    quantity: 1,
  })
  added.value = true
}
</script>

<template>
  <article class="card" data-testid="product-card">
    <RouterLink :to="link" class="card__link">
      <div class="card__media">
        <img
          v-if="product.image_url"
          :src="product.image_url"
          alt=""
          loading="lazy"
          class="card__img"
        />
        <BalloonIllustration v-else :variant="index" class="card__placeholder" />
      </div>
      <h3 class="card__name">{{ product.name }}</h3>
    </RouterLink>
    <div class="card__footer">
      <span class="card__price" data-testid="card-price">{{ priceLabel }}</span>
      <RouterLink
        v-if="product.has_options"
        :to="link"
        class="btn btn--ghost card__action"
        :aria-label="`בחירת אפשרויות עבור ${product.name}`"
      >
        בחירה
      </RouterLink>
      <button
        v-else
        type="button"
        class="btn btn--primary card__action"
        :aria-label="`הוספת ${product.name} לסל`"
        data-testid="quick-add"
        @click="quickAdd"
      >
        <AppIcon :name="added ? 'check' : 'cart'" :size="20" />
        {{ added ? 'נוסף' : 'הוספה' }}
      </button>
    </div>
    <p v-if="added" class="visually-hidden" role="status">{{ product.name }} נוסף לסל.</p>
    <DevHeader
      name="ProductCard"
      he="כרטיס מוצר: מעבר לעמוד המוצר או הוספה ישירה לסל למוצר בלי אפשרויות."
      en="Product card: opens the product page, or adds a product with no options to the cart."
      links="route: /product/:id | store: cart"
    />
  </article>
</template>

<style scoped lang="scss">
.card {
  display: flex;
  flex-direction: column;
  block-size: 100%;
  overflow: hidden;
  border: var(--border-hairline);
  border-radius: var(--radius-container);
  background: var(--color-surface);
  box-shadow: var(--shadow-card);
  transition:
    box-shadow var(--transition-fast),
    transform var(--transition-fast);

  &:hover {
    box-shadow: var(--shadow-hover);
    transform: var(--lift-hover);
  }
}

.card__link {
  display: flex;
  flex: 1;
  flex-direction: column;
  color: var(--color-text-primary);
  text-decoration: none;
}

.card__media {
  display: grid;
  place-items: center;
  aspect-ratio: 1;
  background: var(--color-page-bg);
}

.card__img {
  inline-size: 100%;
  block-size: 100%;
  object-fit: cover;
}

.card__placeholder {
  inline-size: 60%;
  block-size: 60%;
}

.card__name {
  margin: 0;
  padding: var(--space-sm) var(--space-md) 0;
  font-size: var(--font-size-headline-sm);
  font-weight: var(--font-weight-semibold);
  line-height: var(--line-height-headline-sm);
}

.card__footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-md) var(--space-md);
}

.card__price {
  color: var(--color-text-primary);
  font-size: var(--font-size-label-lg);
  font-weight: var(--font-weight-semibold);
  line-height: var(--line-height-label-lg);
}

.card__action {
  padding-inline: var(--space-md);
}
</style>
