<template>
  <!--
    v7.31 (FR-B2): StatCard 契约组件
    - 默认插槽存在时渲染自定义内容（承接历史手写 .stat-card 结构，避免"为了契约而重写业务"）
    - #meta 具名插槽: 渲染在数值同一行的短内容(趋势胶囊/状态点)，不新增行高
    - tone 统一映射语义令牌: info/success/warning/danger/brand(+兼容 gold/info-border 等历史自由类名)
    - 根元素自动继承 $attrs，class/@click/tabindex 等原生能力不受影响
  -->
  <div
    class="qc-stat"
    :class="[sizeClass, toneClass, { 'is-clickable': clickable, 'is-textual': variant === 'textual' }]"
    :role="clickable ? 'button' : null"
    :tabindex="clickable ? 0 : null"
  >
    <span v-if="showIcon" class="qc-stat__icon">
      <qc-icon :name="icon" :size="18" />
    </span>
    <div class="qc-stat__content">
      <!--
        渲染顺序固定: (数值 + 涨跌 + meta 插槽) 同排 → 标签 → 默认插槽。
        v7.31 B2 修订: 早期实现用插槽整体替换内容，导致「有插槽就吞掉 value/label」，
        迁移后出现「有数字没标签」。现改为属性优先 + 插槽追加。
        v7.31.4 修订: 涨跌/角标改与数值同排 —— 原来它们是独立 flex 行, 谁带了角标
        谁就比同排指标卡高一行(实测 79px vs 104px), 栅格 align-items:start 下肉眼可见。
        需要「与数值同一行」的短内容(趋势胶囊/状态点)走 #meta 具名插槽, 不再占用新行。
      -->
      <span v-if="hasValue || hasDelta || $slots.meta" class="qc-stat__main">
        <span v-if="hasValue" class="qc-stat__value">{{ displayValue }}</span>
        <span v-if="hasDelta" class="qc-stat__delta" :class="deltaClass">{{ deltaText }}</span>
        <slot name="meta"></slot>
      </span>
      <span v-if="label" class="qc-stat__label" :title="label">{{ label }}</span>
      <slot></slot>
    </div>
  </div>
</template>

<script>
// tone 别名 → 契约语义令牌（历史代码写过 gold / info-border 等自由类名）
const TONE_ALIAS = {
  gold: 'brand',
  primary: 'brand',
  'info-border': 'info',
  rise: 'danger',   // 中国市场: 涨 = 红
  fall: 'success',  // 中国市场: 跌 = 绿
};

export default {
  name: 'qc-stat-card',
  props: {
    label: { type: String, default: '' },
    value: { type: [String, Number], default: '' },
    delta: { type: [String, Number], default: null },
    deltaType: { type: String, default: 'flat' }, // up | down | flat
    icon: { type: String, default: '' },
    tone: { type: String, default: '' }, // info | success | warning | danger | brand | gold(别名)
    // compact: 无图标 / 值标签同排 / 两行 <= 96px; standard 默认; hero 大数值
    size: { type: String, default: 'standard' },
    // textual: 纯文本型（倒计时、状态词），数值不加 tabular 大字重
    variant: { type: String, default: '' },
    clickable: { type: Boolean, default: false },
    placeholder: { type: String, default: '—' },
  },
  computed: {
    sizeClass() { return 'is-' + (this.size || 'standard'); },
    toneClass() {
      const t = (this.tone || '').trim();
      if (!t) return '';
      return 'is-tone-' + (TONE_ALIAS[t] || t);
    },
    showIcon() { return !!this.icon && this.size !== 'compact'; },
    hasValue() {
      const v = this.value;
      return !(v === null || v === undefined || v === '');
    },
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
