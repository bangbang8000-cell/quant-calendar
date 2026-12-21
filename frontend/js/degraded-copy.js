// quant-calendar v7.54 (FR-754-U01): 降级态文案单一来源
// 实时行情回退 / 数据陈旧 / 模拟标识统一走本表; 提示必须同时含 reason code / 来源 / 截至时间。
// 浏览器: window.__quantModules.degradedCopy   /   Node: module.exports
// 纯数据 + 纯函数, 必须早于 core.js 装配 (见 src/main.js)。
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.__quantModules = root.__quantModules || {};
    root.__quantModules.degradedCopy = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const LOCALES = ['zh-CN', 'zh-TW', 'en', 'ja', 'ko'];

  // reason code → 五语提示文案 (code 本身是给用户可查的稳定标识, 不翻译)
  const REASONS = {
    upstream_unreachable: {
      code: 'UPSTREAM_UNREACHABLE',
      text: {
        'zh-CN': '上游数据源不可达',
        'zh-TW': '上游資料來源無法連線',
        'en': 'Upstream data source unreachable',
        'ja': '上流データソースに接続できません',
        'ko': '상위 데이터 소스에 연결할 수 없습니다',
      },
    },
    non_trading_hours: {
      code: 'NON_TRADING_HOURS',
      text: {
        'zh-CN': '非交易时段，暂不推送',
        'zh-TW': '非交易時段，暫不推送',
        'en': 'Outside trading hours, no live push',
        'ja': '取引時間外のため配信しません',
        'ko': '거래 시간 외에는 실시간 푸시가 없습니다',
      },
    },
    stale_data: {
      code: 'STALE_DATA',
      text: {
        'zh-CN': '数据陈旧，仅供参考',
        'zh-TW': '資料過舊，僅供參考',
        'en': 'Stale data, for reference only',
        'ja': 'データが古いため参考用です',
        'ko': '오래된 데이터이므로 참고용입니다',
      },
    },
    simulated_data: {
      code: 'SIMULATED_DATA',
      text: {
        'zh-CN': '模拟数据，不作为实盘依据',
        'zh-TW': '模擬資料，不作為實盤依據',
        'en': 'Simulated data, not for live trading',
        'ja': '模擬データのため実取引の根拠になりません',
        'ko': '모의 데이터이며 실전 매매 근거가 아닙니다',
      },
    },
    unknown: {
      code: 'UNKNOWN',
      text: {
        'zh-CN': '数据不可达',
        'zh-TW': '資料無法取得',
        'en': 'Data unavailable',
        'ja': 'データを取得できません',
        'ko': '데이터를 사용할 수 없습니다',
      },
    },
  };

  // 抽样 5 个降级端点 (判据②), 来源/截至时间由后端契约 source/as_of 提供
  const ENDPOINTS = {
    '/api/market/indices': {
      reason: 'upstream_unreachable', source: 'akshare', as_of: '2026-10-20 15:00:00',
    },
    '/api/market/quotes': {
      reason: 'upstream_unreachable', source: 'tushare', as_of: '2026-10-20 15:00:05',
    },
    '/api/watchlist/quotes': {
      reason: 'non_trading_hours', source: '本地缓存', as_of: '2026-10-20 11:30:00',
    },
    '/api/market/ws/quotes': {
      reason: 'stale_data', source: '本地缓存', as_of: '2026-10-20 14:55:00',
    },
    '/api/strategies/consensus': {
      reason: 'simulated_data', source: '模拟数据', as_of: '2026-10-20 15:00:00',
    },
  };

  // mock 两级失败: akshare → tushare 均失败, 最终降级到 tushare 快照
  const TWO_LEVEL_FAILURE = {
    reason: 'upstream_unreachable', source: 'tushare', as_of: '2026-10-20 15:00:05',
  };

  function formatDegradedNotice(payload, locale) {
    const p = payload || {};
    const lang = LOCALES.indexOf(locale) === -1 ? 'zh-CN' : locale;
    const key = REASONS[p.reason] ? p.reason : 'unknown';
    const r = REASONS[key];
    const reason = p.code || r.code;
    const source = p.source || '未知来源';
    const asOf = p.as_of || p.asOf || '未知时间';
    return '降级提示：reason=' + reason + ' · 来源=' + source + ' · 截至=' + asOf + ' · ' + r.text[lang];
  }

  function degradedForEndpoint(path, locale) {
    return formatDegradedNotice(ENDPOINTS[path] || {}, locale);
  }

  function twoLevelFailure(locale) {
    return formatDegradedNotice(TWO_LEVEL_FAILURE, locale);
  }

  // v7.54 (FR-754-D01 ↔ U01): 与后端数据新鲜度契约同源, 字段名不得另造。
  // GET /api/view/status/{date} 顶层 freshness; GET /api/focus/results 的 data.freshness。
  // holdings: stale / as_of / reason; timing_signal: stale / as_of / reason / empty / code。
  function fromFreshness(freshness, section) {
    const f = freshness || {};
    const part = (section === 'timing_signal') ? f.timing_signal : f.holdings;
    if (!part) return null;
    const stale = part.stale === true;
    const reason = part.reason || (stale ? 'stale_data' : '');
    return {
      reason: reason,
      source: (section === 'timing_signal') ? '择时信号' : '策略持仓',
      as_of: part.as_of || '',
      empty: part.empty === true,
      code: part.code || '',
      stale: stale,
    };
  }

  function textFor(reason, fallback) {
    const r = REASONS[reason];
    return r ? r.text['zh-CN'] : fallback;
  }

  function notice(reason, meta, fallback) {
    const m = meta || {};
    return formatDegradedNotice({ reason: reason, source: m.source, as_of: m.as_of }) || fallback;
  }

  // WS 帧解析 (source/as_of/reason + freshness 契约) 收口在动态模块, 首屏不背解析代码
  function fromMessage(msg) {
    const m = (msg && msg.payload) || {};
    const meta = {
      source: (msg && (msg.source || m.source)) || '',
      as_of: (msg && (msg.as_of || msg.asOf || m.as_of)) || '',
      reason: (msg && msg.reason) || '',
    };
    if (msg && msg.freshness) {
      const fh = fromFreshness(msg.freshness, 'holdings');
      if (fh) {
        if (!meta.as_of) meta.as_of = fh.as_of || '';
        if (!meta.reason) meta.reason = fh.reason || '';
      }
    }
    return meta;
  }

  function validate() {
    const errors = [];
    LOCALES.forEach(function (lang) {
      Object.keys(REASONS).forEach(function (key) {
        if (!REASONS[key].text[lang]) errors.push(key + '.' + lang);
      });
    });
    Object.keys(ENDPOINTS).forEach(function (path) {
      const e = ENDPOINTS[path];
      if (!REASONS[e.reason]) errors.push('endpoint.' + path + '.reason');
      if (!e.source || !e.as_of) errors.push('endpoint.' + path + '.meta');
    });
    return { ok: errors.length === 0, errors: errors };
  }

  // 唯一来源: core.js / realtime-lifecycle-core.js 不再持有裸字符串
  const REALTIME_DEGRADED_TEXT = REASONS.unknown.text['zh-CN'];
  const REALTIME_FALLBACK_TEXT = '实时不可用，不刷新';

  const api = {
    LOCALES: LOCALES,
    REASONS: REASONS,
    ENDPOINTS: ENDPOINTS,
    TWO_LEVEL_FAILURE: TWO_LEVEL_FAILURE,
    REALTIME_DEGRADED_TEXT: REALTIME_DEGRADED_TEXT,
    REALTIME_FALLBACK_TEXT: REALTIME_FALLBACK_TEXT,
    formatDegradedNotice: formatDegradedNotice,
    fromFreshness: fromFreshness,
    fromMessage: fromMessage,
    textFor: textFor,
    notice: notice,
    degradedForEndpoint: degradedForEndpoint,
    twoLevelFailure: twoLevelFailure,
    validate: validate,
  };
  return api;
});
