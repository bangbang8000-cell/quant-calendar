// v7.40 (DEV&TEST-PLAN TC-740-U-06/U-08): 形态标注层 Node 断言
// 校验：方向箭头 + 缩写、同根合并、实心/空心、越界丢弃、涨跌配色取自入参。
'use strict';
const assert = require('assert');
const path = require('path');

const charts = require(path.join(__dirname, '..', 'frontend', 'js', 'charts.js'));
const { attachPatternEvents, clearPatternEvents, buildPatternMarks } = charts;

const colors = { up: '#ff0000', down: '#00ff00' };   // 涨红跌绿（占位值，仅验传递）

// 三根 K 线：2026-01-05 / 06 / 07
const data = [
  ['2026-01-05', 10, 10.5, 9.8, 10.6, 1000],
  ['2026-01-06', 10.5, 10.2, 10.0, 10.7, 1100],
  ['2026-01-07', 10.2, 10.8, 10.1, 11.0, 1200],
];
const dates = data.map(d => d[0]);

// 1) 空事件 → 无标注
clearPatternEvents();
assert.deepStrictEqual(buildPatternMarks(dates, data, colors), [], '空事件不应产出标注');

// 2) 同根多形态合并为 1 个标记，取等级最高者决定实心
attachPatternEvents([
  { date: '20260105', pattern_id: 'hammer', name: '锤子线', abbr: '锤子', direction: 1, ctx_level: 1 },
  { date: '20260105', pattern_id: 'engulfing', name: '吞没形态', abbr: '吞没', direction: 1, ctx_level: 3 },
  { date: '20260107', pattern_id: 'shootingstar', name: '射击之星', abbr: '射击', direction: -1, ctx_level: 0 },
]);
const marks = buildPatternMarks(dates, data, colors);
assert.strictEqual(marks.length, 2, '同根应合并为 1 个标记，共 2 个日期有标注');

const first = marks.find(m => m.value[0] === '2026-01-05');
assert.ok(first, '01-05 应有标注');
assert.strictEqual(first.label.formatter, '▲吞没', '应取等级最高的形态作为标签：' + first.label.formatter);
assert.strictEqual(first.symbol, 'circle', 'level>=3 应为实心');
assert.strictEqual(first.itemStyle.color, colors.up, '看涨用涨色');
assert.ok(first.value[1] > 10.6, '看涨标注应位于最高价上方（极值外扩）');
assert.strictEqual(first._events.length, 2, 'tooltip 应保留全部 2 条');

const third = marks.find(m => m.value[0] === '2026-01-07');
assert.ok(third, '01-07 应有标注');
assert.strictEqual(third.label.formatter, '▼射击', '看跌应带向下箭头');
assert.strictEqual(third.symbol, 'emptyCircle', 'level<3 应为空心');
assert.strictEqual(third.itemStyle.color, colors.down, '看跌用跌色');
assert.ok(third.value[1] < 10.1, '看跌标注应位于最低价下方');

// 3) 越界事件（不在当前返回区间）必须丢弃，不得错位
attachPatternEvents([{ date: '20250101', pattern_id: 'hammer', abbr: '锤子', direction: 1, ctx_level: 0 }]);
assert.deepStrictEqual(buildPatternMarks(dates, data, colors), [], '越界事件不得渲染');

// 4) 带横线日期与纯数字日期都能对齐
attachPatternEvents([{ date: '2026-01-06', pattern_id: 'doji', abbr: '十字', direction: 1, ctx_level: 0 }]);
assert.strictEqual(buildPatternMarks(dates, data, colors).length, 1, '带横线日期应能对齐');

console.log('pattern marks: all assertions passed');
