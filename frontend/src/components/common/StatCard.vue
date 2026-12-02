<template>
  <div class="qc-stat" :class="[sizeClass, toneClass]">
    <span v-if="showIcon" class="qc-stat__icon">
      <qc-icon :name="icon" :size="18" />
    </span>
    <div class="qc-stat__content">
      <span class="qc-stat__value">{{ displayValue }}</span>
      <span v-if="hasDelta" class="qc-stat__delta" :class="deltaClass">{{ deltaText }}</span>
      <span class="qc-stat__label" :title="label">{{ label }}</span>
    </div>
  </div>
</template>

<script>
export default {
  name: 'qc-stat-card',
  props: {
    label: { type: String, default: '' },
    value: { type: [String, Number], default: '' },
    delta: { type: [String, Number], default: null },
    deltaType: { type: String, default: 'flat' }, // up | down | flat
    icon: { type: String, default: '' },
    tone: { type: String, default: '' }, // info | success | warning | danger | brand
    // compact: 无图标 / 值标签同排 / 两行 <= 96px; standard 默认; hero 大数值
    size: { type: String, default: 'standard' },
    placeholder: { type: String, default: '—' },
  },
  computed: {
    sizeClass() { return 'is-' + (this.size || 'standard'); },
    toneClass() { return this.tone ? ('is-tone-' + this.tone) : ''; },
    showIcon() { return !!this.icon && this.size !== 'compact'; },
    displayValue() {
      const v = this.value;
      if (v === null || v === undefined || v === '') return this.placeholder;
      return v;
    },
    hasDelta() { return this.delta !== null && this.delta !== undefined && this.delta !== ''; },
    // 涨跌语义固定: 上涨用 +/- 符号 + 红, 下跌用符号 + 绿, 不只靠颜色
    deltaClass() {
      const t = this.deltaType;
      return t === 'up' ? 'is-up' : (t === 'down' ? 'is-down' : 'is-flat');
    },
    deltaText() {
      const v = this.delta;
      if (typeof v === 'string' && /^[+-]/.test(v)) return v;
      if (this.deltaType === 'up') return '+' + v;
      if (this.deltaType === 'down') return '-' + String(v).replace(/^-/, '');
      return v;
    },
  },
};
</script>
