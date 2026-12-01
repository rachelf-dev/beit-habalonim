<!--
Developer Header
HE: התחתית: פרטי החנות (שם, כתובת וטלפון), שעות הפתיחה, קישורים למדיניות הפרטיות ולתקנון, והקרדיט
HE: "by Created RACHEL". הנתונים מ-GET /api/store דרך מאגר site; מקשר ל-/privacy ול-/terms.
EN: Footer: store details (name, address and phone), opening hours, links to the privacy policy and
EN: terms, and the "by Created RACHEL" credit. Data from GET /api/store through the site store;
EN: links to /privacy and /terms.
-->
<script setup lang="ts">
import { computed, onMounted } from 'vue'

import { formatOpeningHours } from '../../lib/openingHours'
import { useSiteStore } from '../../stores/site'
import DevHeader from '../dev/DevHeader.vue'

const site = useSiteStore()
onMounted(() => site.loadStore())

const hours = computed(() => (site.store ? formatOpeningHours(site.store.opening_hours) : []))
const phoneHref = computed(() => `tel:${site.store?.phone.replace(/[^\d+]/g, '') ?? ''}`)
</script>

<template>
  <footer class="site-footer">
    <div class="container columns">
      <section class="column" aria-labelledby="footer-store">
        <h2 id="footer-store" class="column__title">{{ site.store?.name ?? 'בית הבלונים' }}</h2>
        <p class="muted">בלוני הליום ופרלינים לכל חגיגה.</p>
        <address v-if="site.store" class="contact">
          <span>{{ site.store.address }}</span>
          <a :href="phoneHref" dir="ltr">{{ site.store.phone }}</a>
        </address>
      </section>

      <section v-if="hours.length" class="column" aria-labelledby="footer-hours">
        <h2 id="footer-hours" class="column__title">שעות פתיחה</h2>
        <dl class="hours">
          <div v-for="line in hours" :key="line.days" class="hours__row">
            <dt>{{ line.days }}</dt>
            <dd>{{ line.hours }}</dd>
          </div>
        </dl>
      </section>

      <nav class="column" aria-labelledby="footer-links">
        <h2 id="footer-links" class="column__title">מידע</h2>
        <ul class="links">
          <li><RouterLink to="/privacy">מדיניות פרטיות</RouterLink></li>
          <li><RouterLink to="/terms">תקנון האתר</RouterLink></li>
        </ul>
      </nav>
    </div>
    <div class="container credit">
      <p dir="ltr">by Created RACHEL</p>
    </div>
    <DevHeader
      name="AppFooter"
      he="תחתית: פרטי חנות ושעות פתיחה מהשרת, קישורים משפטיים וקרדיט."
      en="Footer: store details and hours from the server, legal links and credit."
      links="API: GET /api/store | routes: /privacy, /terms"
    />
  </footer>
</template>

<style scoped lang="scss">
@use '../../styles/breakpoints' as bp;

.site-footer {
  margin-block-start: var(--space-xl);
  padding-block: var(--space-xl) var(--space-lg);
  border-block-start: var(--border-hairline);
  background: var(--color-surface-tint);
}

.columns {
  display: grid;
  gap: var(--space-lg);

  @include bp.tablet {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--gutter);
  }
}

.column__title {
  margin-block-end: var(--space-sm);
  color: var(--color-action-primary);
  font-size: var(--font-size-headline-sm);
  font-weight: var(--font-weight-semibold);
  line-height: var(--line-height-headline-sm);
}

.muted {
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-sm);
  line-height: var(--line-height-body-sm);
}

.contact {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-xs);
  margin-block-start: var(--space-sm);
  font-size: var(--font-size-body-sm);
  font-style: normal;

  a {
    display: inline-flex;
    align-items: center;
    min-block-size: var(--icon-button-size);
    color: var(--color-text-gold);
    font-weight: var(--font-weight-medium);
  }
}

.hours {
  margin: 0;
  font-size: var(--font-size-body-sm);
  line-height: var(--line-height-body-sm);
}

.hours__row {
  display: flex;
  gap: var(--space-md);
  padding-block: var(--space-xs);

  dt {
    min-inline-size: 4.5rem;
    font-weight: var(--font-weight-medium);
  }

  dd {
    margin: 0;
    color: var(--color-text-secondary);
  }
}

.links {
  margin: 0;
  padding: 0;
  list-style: none;

  a {
    display: inline-flex;
    align-items: center;
    min-block-size: var(--icon-button-size);
    color: var(--color-text-primary);
    font-size: var(--font-size-body-sm);
  }
}

.credit {
  margin-block-start: var(--space-lg);
  padding-block-start: var(--space-md);
  border-block-start: var(--border-hairline);
  color: var(--color-text-secondary);
  font-size: var(--font-size-label-md);
  text-align: center;
}
</style>
