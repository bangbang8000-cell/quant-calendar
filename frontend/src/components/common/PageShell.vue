<template>
  <section class="qc-page-shell" :class="densityClass">
    <header class="qc-page-head">
      <div>
        <h1 class="qc-page-title">{{ title }}</h1>
        <p v-if="subtitle" class="qc-page-subtitle">{{ subtitle }}</p>
      </div>
      <div v-if="$slots.actions" class="qc-page-actions">
        <slot name="actions"></slot>
      </div>
    </header>
    <div v-if="$slots.filters" class="qc-page-filters">
      <slot name="filters"></slot>
    </div>
    <div class="qc-page-body">
      <slot></slot>
    </div>
  </section>
</template>

<script>
export default {
  name: 'qc-page-shell',
  props: {
    title: { type: String, default: '' },
    subtitle: { type: String, default: '' },
    density: { type: String, default: 'standard' }, // compact | standard | comfortable
  },
  computed: {
    densityClass() {
      return 'qc-density-' + (this.density || 'standard');
    },
  },
};
</script>
