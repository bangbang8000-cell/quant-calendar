<template>
  <div class="qc-task" :class="'is-' + status">
    <div class="qc-task__meta">
      <span class="qc-task__label">{{ label }}</span>
      <span class="qc-task__pct num-tabular">{{ safePercent }}%</span>
    </div>
    <div class="qc-task__bar" role="progressbar" :aria-valuenow="safePercent" aria-valuemin="0" aria-valuemax="100">
      <div class="qc-task__fill" :style="{ width: safePercent + '%' }"></div>
    </div>
    <div class="qc-task__meta">
      <span>{{ detail }}</span>
      <span class="qc-task__actions">
        <el-button v-if="status === 'running' && cancelable" size="small" text @click="$emit('cancel')">取消</el-button>
        <el-button v-else-if="status === 'failed'" size="small" type="primary" plain @click="$emit('retry')">重试</el-button>
        <el-button v-else-if="status === 'done'" size="small" text type="primary" @click="$emit('open')">查看结果</el-button>
      </span>
    </div>
  </div>
</template>

<script>
export default {
  name: 'qc-task-progress',
  props: {
    label: { type: String, default: '任务进行中' },
    detail: { type: String, default: '' },
    percent: { type: Number, default: 0 },
    status: { type: String, default: 'running' }, // running | done | failed | cancelled
    // 无中断能力的场景（如批量评估走请求流）传 false，避免给出无效的「取消」动作
    cancelable: { type: Boolean, default: true },
  },
  emits: ['cancel', 'retry', 'open'],
  computed: {
    safePercent() {
      const n = Number(this.percent) || 0;
      return Math.max(0, Math.min(100, Math.round(n)));
    },
  },
};
</script>
