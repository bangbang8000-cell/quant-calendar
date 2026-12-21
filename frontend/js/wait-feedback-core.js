// quant-calendar v7.51 (FR-751-U01) — 长等待分档反馈核心（纯逻辑，node 可测）
// 判据来源: PRD-7.50-7.57 §5.2 FR-751-U01 / DEV&TEST-PLAN §3 TC-751-U-01/U-02。
//
// 三档: <1.5s(brief) / 1.5–5s(elevated) / >5s(long)
//   · elevated 起：显示「已等待 X 秒」+「仍在加载」+ aria-busy="true"
//   · long 起：追加「取消」按钮 + 「完成后提示」
//   · 有旧数据：显示「数据截至 HH:MM」角标
//
// 单一来源：本文件集中定义阈值、文案表、端点清单（登记于 DEV-HANDOVER.md §11.1）。
// 纯逻辑无副作用；只 mock 时钟/网络边界即可由 node 探针稳定取证，绕开不可用的浏览器 CI。
// 浏览器: window.QuantWaitFeedback / Node: module.exports
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.QuantWaitFeedback = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // ── 单一来源：分档阈值（ms）───────────────────────────
  // 边界口径与判据一致：1500ms 进 elevated；5000ms 仍 elevated；>5000ms 进 long。
  var THRESHOLDS = Object.freeze({ elevatedMs: 1500, longMs: 5000 });

  // ── 单一来源：文案表（禁止页面级裸字符串）──────────────
  var COPY = Object.freeze({
    waitedPrefix: '已等待 ',
    secondsUnit: ' 秒',
    stillLoading: '仍在加载',
    stillLoadingLong: '仍在加载，可继续等待或取消',
    cancel: '取消',
    afterDone: '完成后将自动提示',
    stalePrefix: '数据截至 ',
  });

  // ── 单一来源：判据 §5.1 E01 清单的三条真实慢端点 ────────
  var ENDPOINTS = Object.freeze([
    'merrill-clock/correction',
    'network/preview',
    'market/overview',
  ]);

  function tierFor(elapsedMs) {
    var ms = Math.max(0, Number(elapsedMs) || 0);
    if (ms > THRESHOLDS.longMs) return 'long';
    if (ms >= THRESHOLDS.elevatedMs) return 'elevated';
    return 'brief';
  }

  function elapsedSeconds(elapsedMs) {
    return Math.floor(Math.max(0, Number(elapsedMs) || 0) / 1000);
  }

  // 把 Date / ISO 字符串 / 'HH:MM' 统一成 'HH:MM'（陈旧角标用）
  function formatAsOf(input) {
    if (input === null || input === undefined || input === '') return '';
    if (input instanceof Date) {
      if (isNaN(input.getTime())) return '';
      return _pad(input.getHours()) + ':' + _pad(input.getMinutes());
    }
    var str = String(input);
    var m = str.match(/T(\d{1,2}):(\d{2})/);       // ISO datetime
    if (m) return _pad(m[1]) + ':' + m[2];
    m = str.match(/(\d{1,2}):(\d{2})/);             // 已经是 HH:MM
    if (m) return _pad(m[1]) + ':' + m[2];
    return str;                                     // 纯日期串原样透出，不伪造时间
  }

  function _pad(n) { return (Number(n) < 10 ? '0' : '') + n; }

  // 由「已等待毫秒 + 陈旧信息」构建视图模型；组件只读它渲染，不自行拼文案。
  function buildWaitView(opts) {
    var o = opts || {};
    var elapsedMs = Number(o.elapsedMs) || 0;
    var tier = tierFor(elapsedMs);
    var hasStale = !!o.hasStale;
    var asOf = formatAsOf(o.staleAsOf);
    var waited = tier !== 'brief';
    return {
      tier: tier,
      ariaBusy: waited ? 'true' : 'false',
      showWaited: waited,
      waitedText: waited ? (COPY.waitedPrefix + elapsedSeconds(elapsedMs) + COPY.secondsUnit) : '',
      showStatus: waited,
      statusText: tier === 'long' ? COPY.stillLoadingLong : COPY.stillLoading,
      showStale: hasStale,
      staleText: hasStale ? (COPY.stalePrefix + asOf) : '',
      showCancel: tier === 'long',
      cancelText: COPY.cancel,
      cancelDisabled: false,          // long 档取消恒可点击（判据硬要求）
      showAfterDone: tier === 'long',
      afterDoneText: COPY.afterDone,
    };
  }

  // ── 请求追踪器：组合真实 request-core guard（stale guard / dedupe / abort）──
  // 不重复实现竞态治理，只把 begin/finish/abort 串成等待生命周期。
  function createWaitTracker(options) {
    var opts = options || {};
    var guard = opts.guard || _fallbackGuard();
    var now = (typeof opts.now === 'function') ? opts.now : Date.now;
    var entries = Object.create(null);

    function begin(key, meta) {
      var b = guard.begin(key);
      var m = meta || {};
      entries[key] = {
        id: b.id,
        controller: b.controller,
        startedAt: now(),
        hasStale: !!m.hasStale,
        staleAsOf: m.staleAsOf || '',
      };
      return { id: b.id, controller: b.controller, deduped: !!b.deduped };
    }

    function snapshot(key) {
      var e = entries[key] || entries['*'];
      if (!e) return null;
      return {
        elapsedMs: Math.max(0, now() - e.startedAt),
        hasStale: e.hasStale,
        staleAsOf: e.staleAsOf,
        id: e.id,
      };
    }

    // 发起真实网络请求（fetchImpl 为可注入的外部边界），自动带 signal 供取消
    function fetch(key, url, options2, fetchImpl) {
      var e = entries[key] || entries['*'];
      var o = Object.assign({}, options2 || {});
      if (e && e.controller && e.controller.signal) o.signal = e.controller.signal;
      var impl = fetchImpl || root.fetch;
      return impl(url, o);
    }

    function finish(key, id) {
      guard.finish(key, id);
      delete entries[key];
    }

    // 取消 = abort 底层请求 + 清 in-flight；判据要求「点击后无 pending 请求」
    function cancel(key, id) {
      var e = entries[key] || entries['*'];
      if (!e) return false;
      guard.abort(key);
      guard.finish(key, (typeof id === 'number') ? id : e.id);
      delete entries[key];
      return true;
    }

    function activeCount() { return guard.activeCount(); }
    function has(key) { return !!(entries[key] || entries['*']); }

    return {
      begin: begin, fetch: fetch, finish: finish, cancel: cancel,
      snapshot: snapshot, activeCount: activeCount, has: has, entries: entries,
    };
  }

  // 无 request-core 时的最小兜底（仅用于独立 node require）
  function _fallbackGuard() {
    var seq = 0, inflight = Object.create(null);
    return {
      begin: function (key) {
        var id = ++seq;
        var controller = (typeof AbortController !== 'undefined') ? new AbortController() : null;
        inflight[key] = { id: id, controller: controller };
        return { id: id, controller: controller, deduped: false };
      },
      abort: function (key) {
        var e = inflight[key];
        if (e && e.controller) { try { e.controller.abort(); } catch (_err) {} }
      },
      finish: function (key, id) {
        var e = inflight[key];
        if (e && e.id === id) delete inflight[key];
      },
      activeCount: function () { return Object.keys(inflight).length; },
    };
  }

  return {
    THRESHOLDS: THRESHOLDS,
    COPY: COPY,
    ENDPOINTS: ENDPOINTS,
    tierFor: tierFor,
    elapsedSeconds: elapsedSeconds,
    formatAsOf: formatAsOf,
    buildWaitView: buildWaitView,
    createWaitTracker: createWaitTracker,
  };
});
