<!--
Developer Header
HE: הבאנר הראשי בעמוד הבית: משפט שיווקי ושורת הסבר, עם איור בלונים עד שתהיה תמונת פתיחה אמיתית.
HE: אין קריאות API ואין קישורים; מוצג בעמוד הבית (/).
EN: Home page main banner: the marketing line and a subtitle, with a balloon illustration until a
EN: real opening photo exists. No API calls and no links; shown on the home page (/).
-->
<script setup lang="ts">
import BalloonIllustration from '../common/BalloonIllustration.vue'
import DevHeader from '../dev/DevHeader.vue'
</script>

<template>
  <section class="hero" aria-labelledby="hero-title">
    <div class="hero__text">
      <h1 id="hero-title" class="hero__title">בלונים ופרלינים לכל חגיגה</h1>
      <p class="hero__subtitle">בלוני הליום ומארזי פרלינים, באיסוף עצמי או במשלוח עד הבית.</p>
    </div>
    <div class="hero__art">
      <BalloonIllustration cluster />
    </div>
    <DevHeader
      name="HeroBanner"
      he="באנר ראשי עם משפט שיווקי ואיור."
      en="Main banner with the marketing line and an illustration."
      links="route: /"
    />
  </section>
</template>

<style scoped lang="scss">
@use '../../styles/breakpoints' as bp;

.hero {
  display: grid;
  align-items: center;
  gap: var(--space-lg);
  padding: var(--space-lg);
  border: var(--border-hairline);
  border-radius: var(--radius-container);
  background: linear-gradient(135deg, var(--color-surface-tint), var(--color-page-bg));
  box-shadow: var(--shadow-card);

  @include bp.tablet {
    grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
    padding: var(--space-xl);
  }
}

.hero__title {
  color: var(--color-action-primary);
  font-size: var(--font-size-headline-xl);
  font-weight: var(--font-weight-bold);
  line-height: var(--line-height-headline-xl);
}

.hero__subtitle {
  margin-block-start: var(--space-sm);
  color: var(--color-text-secondary);
  font-size: var(--font-size-body-lg);
  line-height: var(--line-height-body-lg);
}

.hero__art {
  justify-self: center;
  inline-size: min(12rem, 60%);
  aspect-ratio: 1;

  @include bp.tablet {
    inline-size: min(16rem, 100%);
  }
}
</style>
