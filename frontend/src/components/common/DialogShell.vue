<template>
  <div class="qc-dialog-shell" :class="'is-' + size">
    <div v-if="$slots.header || title" class="qc-dialog-shell__head">
      <slot name="header">
        <span class="qc-dialog-shell__title">{{ title }}</span>
      </slot>
    </div>
    <div class="qc-dialog-shell__body">
      <slot></slot>
    </div>
    <div v-if="$slots.footer" class="qc-dialog-shell__foot">
      <slot name="footer"></slot>
    </div>
  </div>
</template>

<script>
export default {
  name: 'qc-dialog-shell',
  props: {
    title: { type: String, default: '' },
    // sm 440 / md 520 / lg 640 / xl 800 — 与 --qc-dialog-width-* 同一标尺
    size: { type: String, default: 'md' },
  },
  mounted() {
    // 浮层统一: Esc 关闭由外层 el-dialog 负责; 此处只保证焦点落在内容区。
    this.$nextTick(() => {
      const el = this.$el && this.$el.querySelector('input, button, [tabindex]');
      if (el && typeof el.focus === 'function') el.focus();
    });
  },
};
</script>
