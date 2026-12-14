// v7.40.1 (回归锁): 形态标注层必须真的取数并注入 series。
//
// 事故背景：v7.40 的标注层只提供了 buildMarks/loadPatterns 等零件，**没有任何调用方触发取数**，
// 后端算好 38 个事件，前端 events 恒为空，图上永远无标注；面板也只在有数据时才建，用户连开关都看不到。
// 本断言从 mount() 入口验证「取数 → 注入 series(id=qcPatternMarks) → 建面板」全链路。
const assert = require('assert');
const path = require('path');

// ---- 最小假 DOM（ensurePanel 会 createElement / appendChild / querySelectorAll）----
function fakeEl(tag) {
  const el = {
    tagName: tag || 'div',
    style: {},
    children: [],
    className: '',
    textContent: '',
    innerHTML: '',
    onclick: null,
    appendChild(c) { this.children.push(c); return c; },
    querySelectorAll() { return []; },
  };
  return el;
}
global.document = { createElement: (t) => fakeEl(t) };
global.localStorage = { getItem: () => 'test-token' };
global.window = global;

// ---- 假 fetch：记录请求、返回两条形态事件 ----
const calls = [];
const EVENTS = [
  { date: '20251205', pattern_id: 'engulfing', name: '吞没形态', abbr: '吞没', direction: 1, ctx_level: 1, ctx: { L1: true, L2: false, L3: false } },
  { date: '20251222', pattern_id: 'hammer', name: '锤子线', abbr: '锤子', direction: 1, ctx_level: 3, ctx: { L1: true, L2: true, L3: true } },
];
global.fetch = async (url) => {
  calls.push(url);
  return { json: async () => ({ success: true, events: EVENTS, meta: { degraded: false } }) };
};

const api = require(path.join(__dirname, '..', 'frontend', 'js', 'pattern-marks.js'));

// ---- 假 chart ----
const chart = {
  _options: [],
  getDom() {
    const host = fakeEl('div');
    host.parentElement = fakeEl('div');
    return host;
  },
  setOption(o) { this._options.push(o); },
};

const DATES = ['2025-12-01', '2025-12-05', '2025-12-12', '2025-12-22'];
const DATA = DATES.map((d, i) => [d.replace(/-/g, ''), 10 + i, 10.5 + i, 9.5 + i, 11 + i, 1e6]);
const COLORS = { up: '#e5484d', down: '#30a46c' };

(async () => {
  const body = await api.mount(chart, '600519.SH', 'daily', { dates: DATES, data: DATA, colors: COLORS });

  // 1) 必须真的发起了取数请求，且带上 ts_code 与 limit
  assert.strictEqual(calls.length, 1, 'mount 应发起 1 次取数，实际 ' + calls.length);
  assert.ok(calls[0].indexOf('/api/market/patterns/600519.SH') === 0, '请求路径应含 ts_code: ' + calls[0]);
  assert.ok(calls[0].indexOf('limit=4') > 0, '请求应带 limit=K线根数: ' + calls[0]);
  assert.ok(calls[0].indexOf('set=core') > 0, '请求应带 set=core: ' + calls[0]);

  // 2) 事件被接收
  assert.strictEqual(api.getEvents().length, 2, 'events 应有 2 条');
  assert.strictEqual(body.events.length, 2);

  // 3) 必须注入了 series，且带固定 id（重绘按 id 合并，不叠加）
  const withSeries = chart._options.filter((o) => o.series && o.series.length);
  assert.strictEqual(withSeries.length, 1, '应恰好注入 1 次 series');
  const s = withSeries[0].series[0];
  assert.strictEqual(s.id, 'qcPatternMarks', 'series 必须有固定 id');
  assert.strictEqual(s.type, 'scatter');
  assert.strictEqual(s.data.length, 2, '两条事件都落在 K 线区间内，应有 2 个标注点');

  // 4) 标注点形态：涨=向上箭头+缩写、三级全过=实心
  const first = s.data[0];
  const second = s.data[1];
  assert.strictEqual(first.label.formatter, '▲吞没', '箭头+缩写: ' + first.label.formatter);
  assert.strictEqual(first.symbol, 'emptyCircle', 'ctx_level=1 应为空心');
  assert.strictEqual(second.symbol, 'circle', 'ctx_level=3 应为实心');
  assert.strictEqual(first.label.color, COLORS.up, '涨用 up 色');

  // 5) 面板必须被创建（即使没有形态也要能看到开关）
  const panel = api.ensurePanel(chart, () => {});
  assert.ok(panel && panel.btn, '面板应已创建');
  assert.ok(panel.btn.textContent.indexOf('形态 · 2') === 0, '胶囊文案应显示条数: ' + panel.btn.textContent);

  // 6) 二次 mount 命中缓存，不再重复请求
  await api.mount(chart, '600519.SH', 'daily', { dates: DATES, data: DATA, colors: COLORS });
  assert.strictEqual(calls.length, 1, '同标的同周期同档位应命中缓存，不重复请求');

  // 7) 不在区间内的形态必须被丢弃
  api.attachEvents([{ date: '19990101', abbr: '噪声', direction: 1, ctx_level: 0 }]);
  const marks = api.buildMarks(DATES, DATA, COLORS);
  assert.strictEqual(marks.length, 0, '区间外事件应被丢弃');

  console.log('all assertions passed');
})().catch((e) => {
  console.error(e && e.stack ? e.stack : e);
  process.exitCode = 1;
});
