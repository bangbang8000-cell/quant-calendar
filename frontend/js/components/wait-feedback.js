// quant-calendar v7.51 (FR-751-U01) — 长等待分档反馈组件 qc-wait-feedback
// 只读 wait-feedback-core 的视图模型 + __quantWait 全局注册表，自身不拼文案。
// 【致命坑】setup 必须 return 模板引用的每一个标识符：漏一个 → Vue 静默丢弃整棵子树
//          （v7.40 两次 P0 事故根因）。本组件的 return 由 test_wait_feedback_751 锁死。
(function () {
  const { computed } = Vue;
  const CORE = window.QuantWaitFeedback || {};

  window.__quantComponents = window.__quantComponents || {};

  window.__quantComponents.WaitFeedback = {
    name: 'qc-wait-feedback',
    props: {
      waitKey: { type: String, default: '' },
    },
    emits: ['cancel'],
    setup(props, ctx) {
      // 从全局等待注册表取当前等待状态（由 wait-feedback-ui 维护）
      const view = computed(() => {
        const S = window.__quantWait || {};
        const key = props.waitKey || '';
        const elapsedMs = (typeof S.elapsedFor === 'function') ? S.elapsedFor(key) : 0;
        const hasStale = (typeof S.hasStaleFor === 'function') ? S.hasStaleFor(key) : false;
        const staleAsOf = (typeof S.asOfFor === 'function') ? S.asOfFor(key) : '';
        if (typeof CORE.buildWaitView === 'function') {
          return CORE.buildWaitView({ elapsedMs: elapsedMs, hasStale: hasStale, staleAsOf: staleAsOf });
        }
        // 兜底：核心未加载时至少不崩（brief 空态）
        return { tier: 'brief', ariaBusy: 'false', showWaited: false, waitedText: '',
                 showStatus: false, statusText: '', showStale: false, staleText: '',
                 showCancel: false, cancelText: '', cancelDisabled: true,
                 showAfterDone: false, afterDoneText: '' };
      });

      function onCancel() {
        const key = props.waitKey || '';
        try {
          const S = window.__quantWait || {};
          if (typeof S.cancel === 'function') S.cancel(key);
        } catch (e) {
          console.warn('[wait-feedback] 取消等待失败', e);
        }
        ctx.emit('cancel', { key: key });
      }

      return {
        view, onCancel,
      };
    },
    template: `
      <div class="qc-wait-feedback" data-role="wait-feedback" role="status"
           :data-tier="view.tier" :aria-busy="view.ariaBusy">
        <span v-if="view.showStale" class="qc-wait-stale" data-role="stale">{{ view.staleText }}</span>
        <span v-if="view.showWaited" class="qc-wait-elapsed" data-role="elapsed">{{ view.waitedText }}</span>
        <span v-if="view.showStatus" class="qc-wait-status" data-role="status">{{ view.statusText }}</span>
        <button v-if="view.showCancel" type="button" class="qc-wait-cancel" data-role="cancel"
                :disabled="view.cancelDisabled" @click="onCancel">{{ view.cancelText }}</button>
        <span v-if="view.showAfterDone" class="qc-wait-afterdone" data-role="afterdone">{{ view.afterDoneText }}</span>
      </div>
    `,
  };
})();
