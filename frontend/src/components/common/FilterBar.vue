<template>
  <div class="qc-filter-bar" :class="{ 'is-collapsed': collapsed }">
    <div v-for="field in fields" :key="field.key" class="qc-filter-field">
      <label :for="'qc-filter-' + field.key">{{ field.label }}</label>
      <slot :name="field.key" :field="field"></slot>
    </div>
    <slot></slot>
    <div class="qc-filter-actions">
      <slot name="actions"></slot>
      <button v-if="collapsible" type="button" class="qc-filter-clear" @click="$emit('toggle')">
        {{ collapsed ? '展开' : '收起' }}
      </button>
    </div>
  </div>
</template>

<script>
export default {
  name: 'qc-filter-bar',
  props: {
    // [{ key, label }] — 字段标签宽度与对齐由契约统一
    fields: { type: Array, default: () => [] },
    collapsible: { type: Boolean, default: false },
    collapsed: { type: Boolean, default: false },
  },
  emits: ['toggle'],
};
</script>
