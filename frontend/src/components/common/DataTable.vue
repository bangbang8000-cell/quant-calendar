<template>
  <div class="qc-table-wrap">
    <div v-if="title || $slots.toolbar || $slots.head" class="qc-table-toolbar">
      <div class="qc-table-head">
        <span v-if="title" class="qc-table__title">{{ title }}</span>
        <slot name="head"></slot>
        <slot name="toolbar"></slot>
      </div>
      <div v-if="$slots.actions" class="qc-table-actions">
        <slot name="actions"></slot>
      </div>
    </div>

    <el-table
      v-if="!loading && !error && rows && rows.length"
      ref="table"
      v-bind="$attrs"
      :data="rows"
      size="small"
      :row-style="rowStyle"
    >
      <slot></slot>
    </el-table>

    <qc-state-panel v-else-if="loading" type="loading" :size="'lg'"></qc-state-panel>
    <qc-state-panel v-else-if="error" type="error" :title="error" action-text="重试" @retry="$emit('retry')" @action="$emit('retry')"></qc-state-panel>
    <qc-state-panel v-else type="empty" :title="emptyText"></qc-state-panel>

    <div v-if="$slots.pager" class="qc-table-pager">
      <slot name="pager"></slot>
    </div>
  </div>
</template>

<script>
export default {
  name: 'qc-data-table',
  inheritAttrs: false,
  props: {
    title: { type: String, default: '' },
    rows: { type: Array, default: () => [] },
    loading: { type: Boolean, default: false },
    error: { type: String, default: '' },
    emptyText: { type: String, default: '暂无数据' },
  },
  emits: ['retry'],
  computed: {
    rowStyle() {
      return { height: 'var(--qc-row-height)' };
    },
  },
};
</script>
