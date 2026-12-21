// quant-calendar v7.54 (FR-754-U02): 四态文案单一来源
// loading / empty / error / offline / degraded × 5 语 (zh-CN/zh-TW/en/ja/ko)
// 语言包通过 flat(locale) 委托本表; 状态面板组件默认值亦取自本表。
// 浏览器: window.__quantModules.stateCopy   /   Node: module.exports
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.__quantModules = root.__quantModules || {};
    var api = root.__quantModules.stateCopy = factory();
    // 动态 import 装载后把 5 语四态文案并入 i18n 语言包 (不占首屏静态闭包)
    var i18n = root.__quantModules.i18n;
    if (i18n && i18n.messages) {
      api.LOCALES.forEach(function (l) {
        Object.assign(i18n.messages[l] || (i18n.messages[l] = {}), api.flat(l));
      });
    }
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const LOCALES = ['zh-CN', 'zh-TW', 'en', 'ja', 'ko'];
  const STATES = ['loading', 'empty', 'error', 'offline', 'degraded'];

  const COPY = {
    'zh-CN': {
      loading: { title: '加载中', desc: '正在获取数据，请稍候' },
      empty: { title: '暂无数据', desc: '当前没有可展示的内容' },
      error: { title: '加载失败', desc: '数据获取出错，请稍后重试' },
      offline: { title: '网络不可用', desc: '请检查网络连接后重试' },
      degraded: { title: '降级展示', desc: '数据可能不是最新的，请核对来源与截至时间' },
    },
    'zh-TW': {
      loading: { title: '載入中', desc: '正在取得資料，請稍候' },
      empty: { title: '暫無資料', desc: '目前沒有可顯示的內容' },
      error: { title: '載入失敗', desc: '資料取得失敗，請稍後重試' },
      offline: { title: '網路不可用', desc: '請檢查網路連線後重試' },
      degraded: { title: '降級顯示', desc: '資料可能不是最新的，請核對來源與截至時間' },
    },
    'en': {
      loading: { title: 'Loading', desc: 'Fetching data, please wait' },
      empty: { title: 'No data', desc: 'There is nothing to show right now' },
      error: { title: 'Load failed', desc: 'Could not load data, please retry later' },
      offline: { title: 'Network unavailable', desc: 'Check your connection and retry' },
      degraded: { title: 'Degraded view', desc: 'Data may be stale, check the source and as-of time' },
    },
    'ja': {
      loading: { title: '読み込み中', desc: 'データを取得しています。しばらくお待ちください' },
      empty: { title: 'データがありません', desc: '表示できる内容がありません' },
      error: { title: '読み込み失敗', desc: 'データ取得に失敗しました。しばらくしてから再試行してください' },
      offline: { title: 'ネットワーク利用不可', desc: '接続を確認して再試行してください' },
      degraded: { title: '縮退表示', desc: 'データが古い可能性があります。出典と基準時刻を確認してください' },
    },
    'ko': {
      loading: { title: '불러오는 중', desc: '데이터를 가져오고 있습니다. 잠시 기다려 주세요' },
      empty: { title: '데이터 없음', desc: '표시할 내용이 없습니다' },
      error: { title: '불러오기 실패', desc: '데이터를 가져오지 못했습니다. 잠시 후 다시 시도하세요' },
      offline: { title: '네트워크 사용 불가', desc: '연결을 확인한 후 다시 시도하세요' },
      degraded: { title: '축소 표시', desc: '데이터가 오래되었을 수 있습니다. 출처와 기준 시각을 확인하세요' },
    },
  };

  function flat(locale) {
    const lang = LOCALES.indexOf(locale) === -1 ? 'zh-CN' : locale;
    const table = COPY[lang];
    const out = {};
    STATES.forEach(function (state) {
      out['state.' + state] = table[state].title;
      out['state.' + state + '.desc'] = table[state].desc;
    });
    return out;
  }

  function title(state, locale) {
    const lang = LOCALES.indexOf(locale) === -1 ? 'zh-CN' : locale;
    return (COPY[lang][state] || COPY['zh-CN'].empty).title;
  }

  function desc(state, locale) {
    const lang = LOCALES.indexOf(locale) === -1 ? 'zh-CN' : locale;
    return (COPY[lang][state] || COPY['zh-CN'].empty).desc;
  }

  // v7.36 (R3 / PAG-07): 表格空值统一走灰「—」的格式化契约（非文案覆盖，供页面直接复用）
  function emptyText(v) {
    return (v === null || v === undefined || v === '') ? '—' : v;
  }

  function validate() {
    const errors = [];
    LOCALES.forEach(function (lang) {
      STATES.forEach(function (state) {
        const v = COPY[lang][state];
        if (!v || !v.title || !v.desc) errors.push(lang + '.' + state);
      });
    });
    return { ok: errors.length === 0, errors: errors };
  }

  const api = { LOCALES: LOCALES, STATES: STATES, COPY: COPY, flat: flat, title: title, desc: desc, emptyText: emptyText, validate: validate };
  return api;
});
