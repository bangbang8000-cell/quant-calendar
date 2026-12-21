// quant-calendar v7.51 (FR-751-U01) — 长等待反馈全局注册表 + fetch 接线
// 依赖顺序: request-core.js → wait-feedback-core.js → 本文件 → components/wait-feedback.js
// 职责：①维护 window.__quantWait（组件只读它）②把慢端点 fetch 包上 signal + 生命周期
// 竞态治理复用 request-core 的 guard（stale/dedupe/abort），本文件不重复实现。
(function () {
  'use strict';
  const { ref } = Vue;
  const CORE = window.QuantWaitFeedback || {};
  const REQ = window.QuantRequestCore || {};

  if (typeof CORE.createWaitTracker !== 'function') {
    console.warn('[wait-feedback-ui] 核心未加载，跳过接线');
    return;
  }

  // 单一 guard 实例：与站内其它调用共享 in-flight 语义
  const guard = (typeof REQ.createRequestGuard === 'function') ? REQ.createRequestGuard() : null;
  const tracker = CORE.createWaitTracker({ guard: guard, now: function () { return Date.now(); } });

  // 响应式心跳：计算属性读取 tick.value 以建立依赖，秒数每 250ms 刷新
  const tick = ref(0);
  let timer = null;
  function ensureTimer() {
    if (timer !== null) return;
    timer = setInterval(function () {
      if (tracker.activeCount() === 0) { clearInterval(timer); timer = null; return; }
      tick.value++;
    }, 250);
  }

  function touch() { tick.value++; }

  function current(key) {
    const s = tracker.snapshot(key || '*');
    return s || tracker.snapshot('*');
  }

  window.__quantWait = {
    tick: tick,
    elapsedFor: function (key) { void tick.value; const s = current(key); return s ? s.elapsedMs : 0; },
    hasStaleFor: function (key) { void tick.value; const s = current(key); return !!(s && s.hasStale); },
    asOfFor: function (key) { void tick.value; const s = current(key); return s ? s.staleAsOf : ''; },
    activeCount: function () { void tick.value; return tracker.activeCount(); },
    begin: function (key, meta) {
      const r = tracker.begin(key, meta);
      ensureTimer(); touch();
      return r;
    },
    finish: function (key, id) { tracker.finish(key, id); touch(); },
    cancel: function (key) {
      const ok = tracker.cancel(key);
      touch();
      return ok;
    },
  };

  // 供慢端点调用：发起请求并绑定 signal，结束时清 in-flight（成功/失败都清）
  // meta: { hasStale: boolean, staleAsOf: Date|string }
  CORE.wrapFetch = function wrapFetch(url, options, key, meta) {
    const started = window.__quantWait.begin(key, meta || {});
    const opts = Object.assign({}, options || {});
    if (started.controller && started.controller.signal) opts.signal = started.controller.signal;
    return window.fetch(url, opts).then(
      function (res) { window.__quantWait.finish(key, started.id); return res; },
      function (err) { window.__quantWait.finish(key, started.id); throw err; }
    );
  };
})();
