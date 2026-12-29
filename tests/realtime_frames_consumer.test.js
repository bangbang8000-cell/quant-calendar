// v7.58 前端帧消费 / 降级 / 重连 / store 行为测试 (TC-758-A/B/C, TC-759-F01/F03)
// 装载真实模块: degraded-copy.js → realtime-lifecycle-core.js → core.js → watchlist/realtime.js
// 运行: node tests/realtime_frames_consumer.test.js
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const JS_DIR = path.join(__dirname, '..', 'frontend', 'js');

function createHarness(opts) {
  opts = opts || {};
  let now = opts.now != null ? opts.now : Date.UTC(2026, 11, 29, 2, 0, 0); // 2026-12-29 10:00 +08 (周二, 交易时段)
  let timerSeq = 1;
  const timers = new Map();
  const listeners = {};
  function setTimeoutFake(fn, ms) {
    const id = timerSeq++;
    timers.set(id, { fn: fn, at: now + Math.max(0, Number(ms) || 0), ms: Number(ms) || 0 });
    return id;
  }
  function clearTimeoutFake(id) { timers.delete(id); }
  function nextDue() {
    let best = null;
    timers.forEach(function (t, id) { if (!best || t.at < best.at || (t.at === best.at && id < best.id)) best = { id: id, at: t.at, fn: t.fn }; });
    return best;
  }
  function tick(ms) {
    const target = now + ms;
    let guard = 0;
    while (guard++ < 10000) {
      const due = nextDue();
      if (!due || due.at > target) break;
      now = due.at;
      const t = timers.get(due.id);
      timers.delete(due.id);
      if (t) t.fn();
    }
    now = target;
  }
  const sockets = [];
  class FakeWebSocket {
    constructor(url) {
      this.url = url; this.readyState = 0; this.sent = []; this.closed = false; this.onopen = this.onmessage = this.onerror = this.onclose = null;
      sockets.push(this);
    }
    send(d) { this.sent.push(d); }
    close() { this.closed = true; this.readyState = 3; }
    _open() { this.readyState = 1; if (this.onopen) this.onopen(); }
    _msg(obj) { if (this.onmessage) this.onmessage({ data: typeof obj === 'string' ? obj : JSON.stringify(obj) }); }
    _serverClose(code) { this.readyState = 3; if (this.onclose) this.onclose({ code: code == null ? 1006 : code }); }
    _subs() {
      const out = [];
      this.sent.forEach(function (s) { try { const m = JSON.parse(s); if (m && m.subscribe) out.push(m.subscribe); } catch (e) {} });
      return out;
    }
    _lastSub() { const a = this._subs(); return a.length ? a[a.length - 1] : null; }
  }
  const docListeners = {};
  const sandbox = {
    console: console, JSON: JSON, Date: Date, Math: Math, Number: Number, Array: Array, Object: Object, String: String, Map: Map, Set: Set,
    Promise: Promise, encodeURIComponent: encodeURIComponent, isNaN: isNaN, parseFloat: parseFloat,
    setTimeout: setTimeoutFake, clearTimeout: clearTimeoutFake,
    localStorage: { _d: { quant_token: 'T' }, getItem: function (k) { return this._d[k] == null ? null : this._d[k]; }, setItem: function (k, v) { this._d[k] = v; }, removeItem: function (k) { delete this._d[k]; } },
    location: { protocol: 'http:', host: '127.0.0.1:8000' },
    WebSocket: FakeWebSocket,
    CustomEvent: function (type, o) { this.type = type; this.detail = o && o.detail; },
    addEventListener: function (name, fn) { (listeners[name] = listeners[name] || []).push(fn); },
    dispatchEvent: function (evt) { (listeners[evt.type] || []).slice().forEach(function (fn) { fn(evt); }); },
    document: {
      visibilityState: 'visible',
      addEventListener: function (name, fn) { (docListeners[name] = docListeners[name] || []).push(fn); },
    },
  };
  sandbox.window = sandbox;
  sandbox.self = sandbox;
  const ctx = vm.createContext(sandbox);
  ['degraded-copy.js', 'realtime-lifecycle-core.js', 'core.js'].forEach(function (rel) {
    vm.runInContext(fs.readFileSync(path.join(JS_DIR, rel), 'utf8'), ctx, { filename: rel });
  });
  sandbox.__quantModules.realtimeLifecycleCore = sandbox.QuantRealtimeLifecycleCore || sandbox.__quantModules.realtimeLifecycleCore;
  vm.runInContext(fs.readFileSync(path.join(JS_DIR, 'watchlist', 'realtime.js'), 'utf8'), ctx, { filename: 'watchlist/realtime.js' });
  sandbox.Math.random = function () { return 0; }; // 抖动确定性: 0 → 退避基数原值

  const watchlist = { value: (opts.codes || []).map(function (c) { return { code: c }; }) };
  const watchers = [];
  const watch = function (src, cb) { watchers.push(cb); };
  const rt = sandbox.__quantModules.watchlist.realtime.create({
    ref: function (v) { return { value: v }; },
    computed: function (fn) { return { get value() { return fn(); } }; },
    watch: watch,
    watchlist: watchlist,
    now: function () { return now; },
    setTimeout: setTimeoutFake,
    clearTimeout: clearTimeoutFake,
    random: function () { return 0; },
  });
  return {
    sandbox: sandbox, rt: rt, sockets: sockets, watchlist: watchlist, timers: timers,
    tick: tick, setNow: function (v) { now = v; }, getNow: function () { return now; },
    fire: function (name, evt) { (listeners[name] || []).slice().forEach(function (fn) { fn(evt || { type: name }); }); },
    fireDoc: function (name) { (docListeners[name] || []).slice().forEach(function (fn) { fn({}); }); },
    changeWatchlist: function (codes) { watchlist.value = (codes || []).map(function (c) { return { code: c }; }); watchers.forEach(function (cb) { cb(); }); },
    listenerCount: function (name) { return (listeners[name] || []).length; },
  };
}

function frame(extra) {
  return Object.assign({ type: 'quotes', seq: 1, full: true, delta: false, server_ts: Date.UTC(2026, 11, 29, 2, 0, 0), quote_ts: Date.UTC(2026, 11, 29, 2, 0, 0), lag_ms: 0, push_interval_ms: 5000, degraded: false, stale: false, reason: null }, extra || {});
}
function q(code, extra) {
  return Object.assign({ code: code, name: code, price: 10, change_pct: 1.5, volume_ratio: 1.2, rise_speed: null, ts: Date.UTC(2026, 11, 29, 2, 0, 0) }, extra || {});
}
const T0 = Date.UTC(2026, 11, 29, 2, 0, 0); // 2026-12-29 10:00 +08
const CODES3 = ['600105.SH', '002049.SZ', '000938.SZ'];

function full3(h, extra) {
  return frame(Object.assign({
    data: [q('600105.SH', { price: 20.97, change_pct: 1.45, volume_ratio: 2.57 }),
           q('002049.SZ', { price: 53.96, change_pct: 6.12, volume_ratio: 2.73 }),
           q('000938.SZ', { price: 24.34, change_pct: 7.51, volume_ratio: 3.63 })],
  }, extra || {}));
}

let passed = 0;
const fails = [];
function it(name, fn) {
  try { fn(); passed++; console.log('  ok   ' + name); }
  catch (e) { fails.push(name + ': ' + e.message); console.error('  FAIL ' + name + '\n       ' + (e && e.stack ? e.stack.split('\n').slice(0, 3).join('\n       ') : e)); process.exitCode = 1; }
}

function boot(codes) {
  const h = createHarness({ codes: codes || CODES3, now: T0 });
  h.tick(100);          // 订阅防抖 100ms → 建连
  const ws = h.sockets[h.sockets.length - 1];
  assert(ws, '应创建 WebSocket');
  ws._open();
  return { h: h, ws: ws };
}

// ── A 组: 帧合并 / 持久显示 ─────────────────────────────────────────
it('A01 全量→单只增量：仍显示 3 只且该只更新', function () {
  const { h, ws } = boot();
  assert.deepStrictEqual(ws._lastSub(), CODES3);
  ws._msg(full3(h));
  assert.strictEqual(Object.keys(h.rt.realtimeQuotes.value).length, 3);
  assert.strictEqual(h.rt.quoteWarningFor('000938.SZ'), '放量预警');
  ws._msg(frame({ delta: true, data: [q('600105.SH', { price: 21.0, change_pct: 1.59, volume_ratio: 2.6 })] }));
  assert.strictEqual(Object.keys(h.rt.realtimeQuotes.value).length, 3);
  assert.strictEqual(h.rt.realtimeQuotes.value['600105.SH'].price, 21.0);
  assert.strictEqual(h.rt.realtimeQuotes.value['000938.SZ'].price, 24.34);
});

it('A02 全量→空增量×4：仍显示 3 只，连接态仍 open', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  for (let i = 0; i < 4; i++) ws._msg(frame({ delta: true, data: [] }));
  assert.strictEqual(Object.keys(h.rt.realtimeQuotes.value).length, 3);
  assert.strictEqual(h.rt.realtimeWsState.value, 'open');
  assert.strictEqual(h.rt.realtimeWsStateText(), '实时已连接');
});

it('A03 自选移除：只删对应 code，其余保留', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  h.changeWatchlist(['600105.SH', '000938.SZ']);
  h.tick(100);
  assert.deepStrictEqual(ws._lastSub(), ['600105.SH', '000938.SZ']);
  const keys = Object.keys(h.rt.realtimeQuotes.value).sort();
  assert.deepStrictEqual(keys, ['000938.SZ', '600105.SH']);
});

it('A04 非法帧容错：坏 JSON / data 非数组 → 不崩不改表', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  ws._msg('{bad json');
  ws._msg({ type: 'quotes', data: { x: 1 } });
  ws._msg({ type: 'quotes' });
  assert.strictEqual(Object.keys(h.rt.realtimeQuotes.value).length, 3);
});

it('A05 合法全量帧替换（自选切换后旧 code 不残留）', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  h.changeWatchlist(['600105.SH']);
  h.tick(100);
  ws._msg(frame({ full: true, data: [q('600105.SH', { price: 22.0 })] }));
  assert.deepStrictEqual(Object.keys(h.rt.realtimeQuotes.value), ['600105.SH']);
});

// ── B 组: 降级 / 时间戳 / 状态文案 ──────────────────────────────────
it('B01 降级帧保留 last-good 且标记 stale + 原因/快照时间', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  ws._msg(frame({ degraded: true, stale: true, reason: 'upstream_unreachable', data: h.rt.realtimeQuotes.value && Object.values(h.rt.realtimeQuotes.value) }));
  assert.strictEqual(Object.keys(h.rt.realtimeQuotes.value).length, 3);
  assert.strictEqual(h.rt.realtimeDegraded.value, true);
  assert.strictEqual(h.rt.realtimeStale.value, true);
  const notice = h.rt.degradedNotice();
  assert(/上游数据源不可达/.test(notice), '降级文案应含原因: ' + notice);
  assert(/截至=\d{2}:\d{2}:\d{2}/.test(notice), '降级文案应含快照时间: ' + notice);
});

it('B02 降级空帧不清空；恢复帧清除 stale', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  ws._msg(frame({ degraded: true, stale: true, reason: 'upstream_unreachable', data: [] }));
  assert.strictEqual(Object.keys(h.rt.realtimeQuotes.value).length, 3);
  ws._msg(frame({ full: true, data: [q('000938.SZ', { price: 24.5 })] }));
  assert.strictEqual(h.rt.realtimeDegraded.value, false);
  assert.strictEqual(h.rt.realtimeStale.value, false);
});

it('B03 从未成功 + 降级帧 → 无报价、不显示假数据', function () {
  const { h, ws } = boot();
  ws._msg(frame({ degraded: true, stale: true, reason: 'upstream_unreachable', data: [] }));
  assert.strictEqual(Object.keys(h.rt.realtimeQuotes.value).length, 0);
  assert.strictEqual(h.rt.realtimeDataStatusText(), '');
  assert(/上游数据源不可达/.test(h.rt.degradedNotice()));
});

it('B04 延迟标识: lag>60s → 延迟；3s → 正常；标题含时间', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  ws._msg(frame({ server_ts: T0, quote_ts: T0 - 65000, lag_ms: 65000, data: [q('000938.SZ', { ts: T0 - 65000 })] }));
  assert.strictEqual(h.rt.realtimeQuoteDelayed('000938.SZ'), true);
  assert(/延迟/.test(h.rt.realtimeQuoteTitle('000938.SZ')));
  ws._msg(frame({ server_ts: T0, quote_ts: T0 - 3000, lag_ms: 3000, data: [q('000938.SZ')] }));
  assert.strictEqual(h.rt.realtimeQuoteDelayed('000938.SZ'), false);
  assert(/^报价 \d{2}:\d{2}:\d{2} · 更新 \d{2}:\d{2}:\d{2}/.test(h.rt.realtimeQuoteTitle('000938.SZ')));
});

it('B05 非交易时段：显示已收盘快照，不标延迟', function () {
  const h = createHarness({ codes: CODES3, now: Date.UTC(2026, 11, 27, 2, 0, 0) }); // 周日 10:00 +08
  h.tick(100);
  const ws = h.sockets[0]; ws._open();
  ws._msg(full3(h, { server_ts: Date.UTC(2026, 11, 27, 2, 0, 0) }));
  assert.strictEqual(h.rt.quoteWarningFor('000938.SZ'), '放量预警'); // 收盘仍有快照
  assert.strictEqual(h.rt.realtimeQuoteClosed(), true);
  assert.strictEqual(h.rt.realtimeQuoteDelayed('000938.SZ'), false);
  assert(/已收盘快照/.test(h.rt.realtimeDataStatusText()), h.rt.realtimeDataStatusText());
  assert(/已收盘快照/.test(h.rt.realtimeQuoteTitle('000938.SZ')));
});

it('B06 数据态文案矩阵 (dataStatusText 纯函数)', function () {
  const LC = createHarness().sandbox.__quantModules.realtimeLifecycleCore;
  assert.strictEqual(LC.dataStatusText({ ws: 'open', hasData: true, snapshotAt: '10:00:05' }), '更新于 10:00:05');
  assert.strictEqual(LC.dataStatusText({ ws: 'open', hasData: false }), '等待行情');
  assert.strictEqual(LC.dataStatusText({ ws: 'open', hasData: true, stale: true, snapshotAt: '10:00:05' }), '数据延迟 · 显示 10:00:05 快照');
  assert.strictEqual(LC.dataStatusText({ ws: 'open', hasData: true, closed: true, snapshotAt: '15:00:00' }), '已收盘快照 15:00:00');
  assert.strictEqual(LC.dataStatusText({ ws: 'offline', hasData: true, snapshotAt: '10:00:05' }), '显示 10:00:05 快照');
  assert.strictEqual(LC.dataStatusText({ ws: 'offline', hasData: false }), '等待行情');
  assert.strictEqual(LC.dataStatusText({ ws: 'open', degraded: true, hasData: true }), '');
  assert.strictEqual(LC.dataStatusText({ ws: 'connecting' }), '');
  assert.deepStrictEqual([LC.frameTimeoutMs(5000, true), LC.frameTimeoutMs(5000, false), LC.frameTimeoutMs(15000, true)], [30000, 300000, 45000]);
  assert.strictEqual(LC.jitterDelay(5000, 0), 5000);
  assert.strictEqual(LC.jitterDelay(5000, 1), 6000);
  assert.strictEqual(LC.jitterDelay(30000, 1), 36000);
});

it('B07 live 数据态: open+有数据 → 更新于 HH:mm:ss; open+无数据 → 等待行情', function () {
  const { h, ws } = boot();
  assert.strictEqual(h.rt.realtimeDataStatusText(), '等待行情');
  ws._msg(full3(h));
  assert(/^更新于 \d{2}:\d{2}:\d{2}$/.test(h.rt.realtimeDataStatusText()), h.rt.realtimeDataStatusText());
});

it('B08 登出清空并断开', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  h.rt.disconnectRealtimeQuotes();
  assert.strictEqual(Object.keys(h.rt.realtimeQuotes.value).length, 0);
  assert.strictEqual(h.rt.realtimeWsState.value, 'idle');
  assert.strictEqual(ws.closed, true);
});

// ── C 组: 连接自愈 ──────────────────────────────────────────────────
it('C01 无限重连：断线 8 次仍持续重连，退避落在 [5s,36s] 抖动区间', function () {
  const { h, ws } = boot();
  let cur = ws;
  for (let i = 0; i < 8; i++) {
    cur._serverClose(1006);
    let retryTimer = null;
    h.timers.forEach(function (t) { if (t.ms >= 5000 && t.ms <= 36000) retryTimer = t; });
    assert(retryTimer, '第 ' + (i + 1) + ' 次断线后应安排重连 (不得重试上限放弃)');
    assert(retryTimer.ms >= 5000 && retryTimer.ms <= 36000, '退避应在 [5s, 36s]: ' + retryTimer.ms);
    const before = h.sockets.length;
    h.tick(retryTimer.ms);
    assert.strictEqual(h.sockets.length, before + 1, '应发起第 ' + (i + 1) + ' 次重连');
    cur = h.sockets[h.sockets.length - 1];
    cur._open();
  }
  assert.strictEqual(h.rt.realtimeWsState.value, 'open');
});

it('C02 online 事件 → 立即重连 (不等退避)', function () {
  const { h, ws } = boot();
  ws._serverClose(1006);
  const before = h.sockets.length;
  h.fire('online');
  assert.strictEqual(h.sockets.length, before + 1);
});

it('C03 存活看门狗: 交易时段 30s 无帧(含 ping) → 判死重连', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  const before = h.sockets.length;
  h.tick(30100);
  assert(h.sockets.length > before, '无帧超 30s 应重连');
  assert.notStrictEqual(h.rt.realtimeWsState.value, 'open');
});

it('C04 ping 刷新存活，不触发重连', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  for (let i = 0; i < 4; i++) { ws._msg({ type: 'ping' }); h.tick(20000); }
  assert.strictEqual(h.sockets.length, 1, 'ping 不应触发重连');
});

it('C05 visibilitychange(visible) + open 但超时 → 强制重连', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  h.setNow(T0 + 31000);
  const before = h.sockets.length;
  h.fireDoc('visibilitychange');
  assert.strictEqual(h.sockets.length, before + 1);
});

it('C06 close(4401) → 不再重连 + 派发 qc:auth-expired', function () {
  const h = createHarness({ codes: CODES3, now: T0 });
  let expired = 0;
  h.sandbox.addEventListener('qc:auth-expired', function () { expired++; });
  h.tick(100);
  const ws = h.sockets[0]; ws._open();
  const before = h.sockets.length;
  ws._serverClose(4401);
  h.tick(60000);
  assert.strictEqual(h.sockets.length, before, '4401 不应重连');
  assert.strictEqual(expired, 1);
});

it('C07 error 帧可见，成功帧清除', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  ws._msg({ type: 'error', code: 'subscribe_limit', message: '订阅数量超过上限（200）' });
  assert.strictEqual(h.rt.status().error.code, 'subscribe_limit');
  assert(/上限/.test(h.rt.status().error.message));
  assert.strictEqual(h.rt.realtimeWsError.value.message, '订阅数量超过上限（200）');
  ws._msg(full3(h));
  assert.strictEqual(h.rt.realtimeWsError.value, null);
});

it('C08 250 只 → 分 2 条连接 (200 + 50)', function () {
  const codes = [];
  for (let i = 0; i < 250; i++) codes.push(String(600000 + i) + '.SH');
  const h = createHarness({ codes: codes, now: T0 });
  h.tick(100);
  assert.strictEqual(h.sockets.length, 2);
  h.sockets.forEach(function (s) { s._open(); });
  assert.strictEqual(h.sockets[0]._lastSub().length, 200);
  assert.strictEqual(h.sockets[1]._lastSub().length, 50);
});

it('C09 无 token → 不连接不报错', function () {
  const h = createHarness({ codes: CODES3, now: T0 });
  h.sandbox.localStorage.removeItem('quant_token');
  h.tick(1000);
  assert.strictEqual(h.sockets.length, 0);
});

// ── F 组: store API / 信号引擎 ──────────────────────────────────────
it('F01 store union 订阅 / 注销 / 重连补订', function () {
  const h = createHarness({ codes: [], now: T0 });
  h.rt.subscribe('a', ['A.SH', 'B.SZ']);
  h.rt.subscribe('b', ['B.SZ', 'C.SZ']);
  h.tick(100);
  const ws = h.sockets[0];
  ws._open();
  assert.deepStrictEqual(ws._lastSub(), ['A.SH', 'B.SZ', 'C.SZ']);
  h.rt.unsubscribe('a');
  h.tick(100);
  assert.deepStrictEqual(ws._lastSub(), ['B.SZ', 'C.SZ']);
  // 断线重连后按当前并集重订阅
  ws._serverClose(1006);
  h.tick(5000);
  const ws2 = h.sockets[1]; ws2._open();
  assert.deepStrictEqual(ws2._lastSub(), ['B.SZ', 'C.SZ']);
});

it('F02 store quote/signal/status 形状与兼容读取', function () {
  const { h, ws } = boot();
  ws._msg(full3(h));
  assert.strictEqual(h.rt.quote('000938.SZ').price, 24.34);
  const sig = h.rt.signal('000938.SZ');
  assert.strictEqual(sig.type, 'volume_spike'); assert.strictEqual(sig.text, '放量预警');
  assert.strictEqual(h.rt.quoteWarningFor('000938.SZ'), '放量预警');
  const st = h.rt.status();
  assert.strictEqual(st.ws, 'open'); assert.strictEqual(st.stale, false);
  assert(st.pushIntervalMs === 5000 && st.lastFrameAt > 0);
  assert.strictEqual(st.subscribed, 3);
  assert.strictEqual(h.rt.signal('600105.SH').type, 'volume_spike');
});

it('F03 signalFor 矩阵 (阈值边界与优先级)', function () {
  const core = createHarness().sandbox.__quantModules.core;
  assert.strictEqual(core.signalFor(null), null);
  assert.strictEqual(core.signalFor({ rise_speed: 1.01 }).type, 'rise_speed');
  assert.strictEqual(core.signalFor({ rise_speed: 1.01 }).text, '涨速预警');
  assert.strictEqual(core.signalFor({ rise_speed: -1.01 }).type, 'fall_speed');
  assert.strictEqual(core.signalFor({ rise_speed: -1.01 }).text, '跌速预警');
  assert.strictEqual(core.signalFor({ rise_speed: 1.0 }), null);
  assert.strictEqual(core.signalFor({ volume_ratio: 2.51 }).type, 'volume_spike');
  assert.strictEqual(core.signalFor({ volume_ratio: 2.5 }), null);
  assert.strictEqual(core.signalFor({ rise_speed: 1.2, volume_ratio: 3 }).type, 'rise_speed');
  assert.strictEqual(core.signalFor({}), null);
  assert.strictEqual(core.checkQuoteWarning({ volume_ratio: 3 }), '放量预警');
});

it('F04 信号聚合条统计', function () {
  const { h, ws } = boot();
  ws._msg(frame({ data: [
    q('600105.SH', { volume_ratio: 3.0 }), q('002049.SZ', { volume_ratio: 2.8 }),
    q('000938.SZ', { rise_speed: 1.5, volume_ratio: 3.0 }),
  ] }));
  const s = h.rt.realtimeSignalSummary();
  assert.deepStrictEqual([s.volume, s.rise, s.fall], [2, 1, 0]);
  assert.strictEqual(s.text, '放量预警 2 · 涨速预警 1');
  ws._msg(frame({ data: [q('600105.SH')] }));
  assert.strictEqual(h.rt.realtimeSignalSummary().text, '暂无预警');
});

it('F05 挂载全局 store (兼容旧字段)', function () {
  const h = createHarness({ codes: CODES3, now: T0 });
  const st = h.sandbox.__quantModules.realtimeQuotesStore;
  assert(typeof st.subscribe === 'function' && typeof st.quote === 'function' && typeof st.signal === 'function' && typeof st.status === 'function');
});

console.log('\n' + passed + ' passed' + (fails.length ? ', ' + fails.length + ' failed' : ''));
if (fails.length) { console.error(fails.join('\n')); process.exitCode = 1; }
