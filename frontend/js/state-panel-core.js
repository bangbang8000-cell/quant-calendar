// quant-calendar: 状态面板核心元数据 (v3.11 / FR-3.11.5)
// 统一四态（空/加载/错误/离线）的图标、标题、说明、能力标记。
// 纯数据 + 纯函数，node 可 require 单测（tests/test_state_panel.py TC-11.8）。
// 浏览器: window.QuantStatePanel   /   Node: module.exports
(function () {
  const _sc = () => (typeof window !== 'undefined' && window.__quantModules && window.__quantModules.stateCopy)
    ? window.__quantModules.stateCopy
    : ((typeof module !== 'undefined' && module.exports && typeof require === 'function')
      ? require('./state-copy.js') : {});

  const VARIANTS = {
    empty: {icon:'inbox',tone:'neutral',retry: false,skeleton:false},
    loading: {icon:'',tone:'neutral',retry: false,skeleton:true},
    error: {icon:'alert-triangle',tone:'danger',retry: true,skeleton:false},
    offline: {icon:'wifi-off',tone:'danger',retry: true,skeleton:false},
  };
  const KEYS = Object.keys(VARIANTS);

  // 按类型取元数据；未知类型回退 empty，保证四态一致不裸奔
  function resolve(type) {
    const k = VARIANTS[type] ? type : 'empty', sc = _sc();
    return Object.assign({}, VARIANTS[k], { title: sc ? sc.title(k, 'zh-CN') : '', desc: sc ? sc.desc(k, 'zh-CN') : '' });
  }

  // 校验：四态齐全且各自关键字段非空（供单测 TC-11.8 断言）
  function validate() {
    const errors = [];
    for (const key of KEYS) {
      const v = resolve(key);
      if (!v.title) errors.push(key + '.title');
      if (key !== 'loading' && !v.icon) errors.push(key + '.icon');
      if (typeof v.retry !== 'boolean') errors.push(key + '.retry');
      if (typeof v.skeleton !== 'boolean') errors.push(key + '.skeleton');
    }
    return { ok: errors.length === 0, errors };
  }

  const api = { VARIANTS, KEYS, resolve, validate };
  if (typeof window !== 'undefined') window.QuantStatePanel = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
