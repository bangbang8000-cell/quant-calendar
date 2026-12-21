// FR-751-U01 · 长等待分档反馈 Node 探针 (CI 稳定, 无浏览器)
// 证据形态: 真实 Vue 组件 SSR 出 HTML + 真实 request-core guard 的取消/在途断言。
// 只 mock 外部边界: 时钟(NOW) 与 网络(fakeFetch)。不 mock 被测函数自身。
'use strict';

const fs = require('fs');
const path = require('path');
const { createRequire } = require('module');

const FRONTEND = path.resolve(__dirname, '..', 'frontend');
const REPORTS = path.resolve(__dirname, '..', 'reports', 'ux-wait');
// 用 createRequire 锚定到 frontend/package.json：无论 pytest 从哪个 cwd 调用本探针，
// 依赖解析始终基于 frontend/node_modules，绝不回退到 tests/ 的默认解析。
const frontRequire = createRequire(path.join(FRONTEND, 'package.json'));
let Vue, renderToString;
try {
  Vue = frontRequire('vue');
  ({ renderToString } = frontRequire('@vue/server-renderer'));
} catch (e) {
  console.error('PROBE_DEP_ERROR=frontend 依赖缺失（vue/@vue/server-renderer）。' +
    '先 `cd frontend && npm install` 恢复 node_modules 再跑探针。' + String(e && e.message));
  process.exit(2);
}

// ── 注入浏览器全局壳（组件是 IIFE + window 全局）──
global.window = global;
global.Vue = Vue;
global.__quantComponents = global.__quantComponents || {};
global.__quantModules = global.__quantModules || {};
global.localStorage = { getItem: function () { return null; }, setItem: function () {}, removeItem: function () {} };

// ── 可控时钟（外部边界）──
let NOW = 0;
function setNow(ms) { NOW = ms; }

// ── 等待注册表：组件从这里读取当前等待（由 core 的 tracker 写入）──
const registry = Object.create(null);
const store = {
  now: function () { return NOW; },
  elapsedFor: function (key) {
    const e = registry[key] || registry['*'];
    return e ? Math.max(0, NOW - e.startedAt) : 0;
  },
  hasStaleFor: function (key) {
    const e = registry[key] || registry['*'];
    return !!(e && e.hasStale);
  },
  asOfFor: function (key) {
    const e = registry[key] || registry['*'];
    return e ? e.staleAsOf : '';
  },
  activeCount: function () {
    let n = 0;
    for (const k in registry) { if (Object.prototype.hasOwnProperty.call(registry, k)) n++; }
    return n;
  },
};
global.__quantWait = store;

// ── 被测模块 ──
const CORE = require(path.join(FRONTEND, 'js', 'wait-feedback-core.js'));
const REQ = require(path.join(FRONTEND, 'js', 'request-core.js'));
// UMD 在 node 下走 module.exports，不写 window；手动挂全局模拟浏览器加载顺序
global.QuantWaitFeedback = CORE;
global.QuantRequestCore = REQ;
require(path.join(FRONTEND, 'js', 'components', 'wait-feedback.js'));
const COMP = global.__quantComponents.WaitFeedback;

function mountRegistry(key, meta) {
  registry[key] = Object.assign({ startedAt: NOW, hasStale: false, staleAsOf: '' }, meta || {});
}
function clearRegistry() { for (const k in registry) delete registry[k]; }

// ── SSR 真实组件为 HTML ──
async function render(props) {
  const app = Vue.createSSRApp({
    render: function () {
      return Vue.h(COMP, props);
    },
  });
  return await renderToString(app);
}

function tierHtml(tierMs, key, meta) {
  clearRegistry();
  setNow(0);
  mountRegistry(key, meta);
  setNow(tierMs);
  store.tick = tierMs;
  return render({ waitKey: key }).then(function (html) {
    return { html: html, view: CORE.buildWaitView({ elapsedMs: tierMs, hasStale: !!(meta && meta.hasStale), staleAsOf: (meta && meta.staleAsOf) || '' }) };
  });
}

// ── 取消链路：真实 guard + 注入网络边界 ──
function cancelScenario() {
  clearRegistry();
  setNow(0);
  const guard = REQ.createRequestGuard();
  const tracker = CORE.createWaitTracker({ guard: guard, now: function () { return NOW; } });
  const calls = [];
  const fakeFetch = function (url, opts) {
    calls.push({ url: url, signal: opts && opts.signal });
    return new Promise(function () { /* 永不 resolve：模拟 8s 仍未完成 */ });
  };
  const key = 'portfolio/network/preview';
  const started = tracker.begin(key, { hasStale: true, staleAsOf: '14:05' });
  setNow(8000);
  tracker.fetch(key, '/api/portfolio/network/preview', { method: 'POST' }, fakeFetch);
  const before = tracker.activeCount();
  const controller = started.controller;
  const cancelled = tracker.cancel(key, started.id);
  return {
    pendingBefore: before,
    pendingAfter: tracker.activeCount(),
    guardPendingAfter: guard.activeCount(),
    signalAborted: !!(controller && controller.signal.aborted),
    cancelled: cancelled,
    fetchCalls: calls.length,
    fetchGotSignal: !!(calls[0] && calls[0].signal),
  };
}

(async function () {
  const out = { tiers: {}, cancel: null, meta: {}, endpoints: CORE.ENDPOINTS.slice(), thresholds: CORE.THRESHOLDS, copy: CORE.COPY };
  const KEY = 'market/overview';
  const metaWithStale = { hasStale: true, staleAsOf: '14:05' };

  for (const ms of [1000, 4000, 8000]) {
    const r = await tierHtml(ms, KEY, ms === 4000 ? metaWithStale : null);
    out.tiers[String(ms)] = r;
  }

  // qc-state-panel 加载态（含 wait-feedback 插槽）SSR
  clearRegistry(); setNow(0);
  mountRegistry(KEY, metaWithStale); setNow(8000);
  require(path.join(FRONTEND, 'js', 'state-panel-core.js'));
  require(path.join(FRONTEND, 'js', 'components', 'state-panel.js'));
  const PANEL = global.__quantComponents.StatePanel;
  const papp = Vue.createSSRApp({ render: function () { return Vue.h(PANEL, { type: 'loading', size: 'md', waitKey: KEY }); } });
  // state-panel 模板以自定义元素名引用子组件，SSR 需显式注册（浏览器由 main.js 全局注册覆盖）
  papp.component('qc-wait-feedback', COMP);
  out.panelHtml = await renderToString(papp);

  out.cancel = cancelScenario();
  out.meta.tierFor = {
    t1000: CORE.tierFor(1000), t1499: CORE.tierFor(1499), t1500: CORE.tierFor(1500),
    t5000: CORE.tierFor(5000), t5001: CORE.tierFor(5001), t8000: CORE.tierFor(8000),
  };
  out.meta.asOf = CORE.formatAsOf('2026-12-18T14:05:20');

  // 落盘 HTML 证据（供本地截图 + 人工复核）
  try {
    fs.mkdirSync(REPORTS, { recursive: true });
    for (const ms of [1000, 4000, 8000]) {
      fs.writeFileSync(path.join(REPORTS, 'wait-' + ms + 'ms.html'),
        '<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="../../frontend/css/app.css"><div class="qc-state-panel qc-state-loading">' + out.tiers[String(ms)].html + '</div>', 'utf8');
    }
    fs.writeFileSync(path.join(REPORTS, 'panel-loading.html'),
      '<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="../../frontend/css/app.css">' + out.panelHtml, 'utf8');
  } catch (e) { out.writeError = String(e && e.message); }

  console.log('PROBE=' + JSON.stringify(out));
})().catch(function (e) {
  console.error('PROBE_ERROR=' + (e && e.stack ? e.stack : e));
  process.exitCode = 1;
});
