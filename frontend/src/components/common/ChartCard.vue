<template>
  <section class="qc-chart-card" :aria-label="ariaLabel || title">
    <header class="qc-chart-card__head">
      <div>
        <span class="qc-chart-card__title">{{ title }}</span>
        <span v-if="unit" class="qc-chart-card__unit">（{{ unit }}）</span>
      </div>
      <div v-if="$slots.actions" class="qc-chart-card__actions">
        <slot name="actions"></slot>
      </div>
    </header>
    <div class="qc-chart-card__body" :style="bodyStyle" role="img" :aria-label="ariaLabel || title">
      <qc-state-panel v-if="loading" type="loading" size="sm"></qc-state-panel>
      <qc-state-panel v-else-if="error" type="error" :title="error" @retry="$emit('retry')" @action="$emit('retry')"></qc-state-panel>
      <qc-state-panel v-else-if="empty" type="empty" :title="emptyText"></qc-state-panel>
      <slot v-else></slot>
    </div>
    <div v-if="$slots.footer || note" class="qc-chart-card__foot">
      <slot name="footer">{{ note }}</slot>
    </div>
  </section>
</template>

<script>
export default {
  name: 'qc-chart-card',
  props: {
    title: { type: String, default: '' },
    unit: { type: String, default: '' },
    ariaLabel: { type: String, default: '' },
    note: { type: String, default: '' },
    loading: { type: Boolean, default: false },
    error: { type: String, default: '' },
    empty: { type: Boolean, default: false },
    emptyText: { type: String, default: '暂无数据' },
    aspect: { type: String, default: '16 / 9' },
  },
  emits: ['retry'],
  computed: {
    // 高度随宽度按比例变化；aspect='auto' 时交给内部容器自身高度（如固定 240px 的 ECharts 画布）
    bodyStyle() {
      if (!this.aspect || this.aspect === 'auto') return {};
      return { aspectRatio: this.aspect };
    },
  },
};
</script>
