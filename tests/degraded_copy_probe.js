/**
 * FR-754-U01: 降级文案探针 (Node, 无浏览器)
 * 加载 frontend/js/degraded-copy.js 单一来源, 输出 5 端点 + 两级失败的可判定 JSON。
 */
'use strict';
const path = require('path');
const copy = require(path.join(__dirname, '..', 'frontend', 'js', 'degraded-copy.js'));

const endpoints = {};
Object.keys(copy.ENDPOINTS).forEach(function (p) {
  endpoints[p] = copy.degradedForEndpoint(p, 'zh-CN');
});

process.stdout.write(JSON.stringify({
  validate: copy.validate(),
  endpoints: endpoints,
  twoLevelFailure: copy.twoLevelFailure('zh-CN'),
  realtimeDegradedText: copy.REALTIME_DEGRADED_TEXT,
  freshness: {
    holdings: copy.fromFreshness({
      holdings: { stale: true, as_of: '2026-10-20', reason: '最近数据 2026-10-20 早于期望日期' },
    }, 'holdings'),
    timingSignal: copy.fromFreshness({
      timing_signal: {
        stale: true, as_of: '2026-10-20', reason: '期望日期缺数据',
        empty: true, code: 'TIMING_SIGNAL_MISSING',
      },
    }, 'timing_signal'),
  },
}));
