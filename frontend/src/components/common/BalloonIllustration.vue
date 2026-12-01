<!--
Developer Header
HE: איור בלונים בסגנון האתר, למקום שאין בו תמונה (קטגוריה או מוצר בלי צילום, ובבאנר הראשי), לפי SPEC 2.
HE: אין קריאות API; משמש את כרטיס הקטגוריה ואת הבאנר. רכיב עלה בתוך קישורים, ולכן בלי DevHeader.
EN: Site-style balloon illustration for places with no photo (a category or product without an
EN: image, and the main banner), per SPEC 2. No API calls; used by the category card and the
EN: banner. A leaf inside links, so it keeps only this comment header.
-->
<script setup lang="ts">
withDefaults(defineProps<{ variant?: number; cluster?: boolean }>(), {
  variant: 0,
  cluster: false,
})
</script>

<template>
  <svg
    class="balloons"
    :class="`balloons--v${variant % 3}`"
    viewBox="0 0 120 120"
    aria-hidden="true"
    focusable="false"
  >
    <g v-if="cluster">
      <path class="string" d="M44 70 C48 88 56 96 60 112 M76 66 C72 86 64 96 60 112 M60 60 V112" />
      <ellipse class="b2" cx="40" cy="48" rx="20" ry="23" />
      <ellipse class="b3" cx="80" cy="44" rx="20" ry="23" />
      <ellipse class="b1" cx="60" cy="36" rx="22" ry="25" />
      <ellipse class="shine" cx="52" cy="26" rx="5" ry="8" />
    </g>
    <g v-else>
      <path class="string" d="M60 84 C56 96 64 104 60 114" />
      <path class="b1" d="M60 84 L55 90 H65 Z" />
      <ellipse class="b1" cx="60" cy="50" rx="27" ry="33" />
      <ellipse class="shine" cx="50" cy="36" rx="6" ry="10" />
    </g>
  </svg>
</template>

<style scoped lang="scss">
.balloons {
  inline-size: 100%;
  block-size: 100%;
}

.string {
  fill: none;
  stroke: var(--color-accent-gold);
  stroke-width: 1.5;
}

.shine {
  fill: var(--color-surface);
  opacity: 0.55;
}

// Three palettes so neighbouring placeholder cards do not look identical.
.balloons--v0 {
  .b1 {
    fill: var(--color-accent-coral);
  }

  .b2 {
    fill: var(--color-accent-gold);
  }

  .b3 {
    fill: var(--color-action-primary);
  }
}

.balloons--v1 {
  .b1 {
    fill: var(--color-accent-gold);
  }

  .b2 {
    fill: var(--color-action-primary);
  }

  .b3 {
    fill: var(--color-accent-coral);
  }
}

.balloons--v2 {
  .b1 {
    fill: var(--color-action-primary);
  }

  .b2 {
    fill: var(--color-accent-coral);
  }

  .b3 {
    fill: var(--color-accent-gold);
  }
}
</style>
