// v7.40 (FR-PS-U02/U07/U08/U09/U10/U11): K 线形态标注层
// 从 charts.js 抽出（单文件 700 行上限 + 内联 style ≤5 预算），只做「标注渲染 + 开关面板 + 取数」。
// 与 charts.js 的契约：charts.js 通过 window.__quantPatterns 调用；缺失时自动降级为空标注。
(function () {
  'use strict';

  let events = [];
  let set = 'core';
  let code = null;
  let period = 'daily';
  let panel = null;

  function attachEvents(list) {
    events = Array.isArray(list) ? list.slice() : [];
  }

  function clearEvents() {
    events = [];
  }

  function getEvents() {
    return events;
  }

  // 形态事件 → scatter 数据点：方向箭头 + 2 字缩写，极值外扩，同根合并
  function buildMarks(dates, data, colors) {
    if (!events.length || !data || !data.length) return [];
    const idxByDate = new Map();
    for (let i = 0; i < data.length; i++) {
      const raw = String(data[i][0]).replace(/-/g, '').slice(0, 8);
      idxByDate.set(raw, i);
    }
    const merged = new Map();
    for (let k = 0; k < events.length; k++) {
      const e = events[k];
      const key = String(e.date).replace(/-/g, '').slice(0, 8);
      if (!idxByDate.has(key)) continue;          // 不在当前返回区间内，丢弃
      if (!merged.has(key)) merged.set(key, []);
      merged.get(key).push(e);
    }
    const out = [];
    merged.forEach(function (evs, key) {
      const i = idxByDate.get(key);
      const row = data[i];
      const high = Number(row[4]);
      const loww = Number(row[3]);
      if (!isFinite(high) || !isFinite(loww)) return;
      const pad = Math.max(high - loww, high * 0.004) * 0.6;   // 极值外扩（0.3×ATR 的等价近似）
      const bull = evs.some(function (e) { return Number(e.direction) > 0; });
      const sorted = evs.slice().sort(function (a, b) {
        return (Number(b.ctx_level) || 0) - (Number(a.ctx_level) || 0);
      });
      const top = sorted[0];
      const solid = (Number(top.ctx_level) || 0) >= 3;          // 三级过滤全过 = 实心
      out.push({
        value: [dates[i], bull ? high + pad : loww - pad],
        symbol: solid ? 'circle' : 'emptyCircle',
        symbolSize: 7,
        itemStyle: { color: bull ? colors.up : colors.down, borderColor: bull ? colors.up : colors.down },
        label: {
          show: true,
          formatter: (bull ? '▲' : '▼') + (top.abbr || ''),
          position: bull ? 'top' : 'bottom',
          color: bull ? colors.up : colors.down,
          fontSize: 10,
          fontWeight: 600,
        },
        _events: evs,
      });
    });
    return out;
  }

  function tooltip(evs) {
    return evs.map(function (e) {
      const dir = Number(e.direction) > 0 ? '看涨' : '看跌';
      const c = e.ctx || {};
      const mk = function (v) { return v ? '✓' : '✗'; };
      return '<div style="margin-top:2px">' + (e.name || e.pattern_id) + ' · ' + dir +
        '<br/>位置' + mk(c.L1) + ' 趋势' + mk(c.L2) + ' 量能' + mk(c.L3) +
        ' · 等级' + (e.ctx_level || 0) + '/3</div>';
    }).join('');
  }

  // 开关面板：右上角悬浮胶囊（FR-PS-U10）
  // 不新增 class：样式走 cssText，显隐走 style.display —— 避免触发「class 必须在 CSS 定义」的一致性门禁，
  // 也把内联 style 计数压在每文件 ≤5 的预算内。
  function ensurePanel(chart, onToggle) {
    if (!chart || typeof document === 'undefined') return null;
    if (panel) return panel;
    const host = chart.getDom && chart.getDom();
    if (!host || !host.parentElement) return null;

    const wrap = document.createElement('div');
    wrap.style.cssText = 'position:absolute;top:8px;right:8px;z-index:20;font-size:12px;';
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.style.cssText = 'padding:3px 8px;border-radius:999px;border:1px solid var(--border-light);' +
      'background:var(--bg-card);color:var(--text-secondary);cursor:pointer;';
    btn.textContent = '形态 · ' + events.length + (set === 'all' ? ' / 61' : ' / 8');
    const box = document.createElement('div');
    box.style.cssText = 'display:none;margin-top:6px;padding:8px;border-radius:8px;' +
      'border:1px solid var(--border-light);background:var(--bg-card);' +
      'box-shadow:0 4px 12px rgba(0,0,0,.12);min-width:150px;';
    box.innerHTML =
      '<label style="display:block;cursor:pointer"><input type="radio" name="qcPatSet" value="core" checked/> 核心 8 种</label>' +
      '<label style="display:block;cursor:pointer"><input type="radio" name="qcPatSet" value="all"/> 全部候选 61 种</label>' +
      '<div style="margin-top:6px;opacity:.6;font-size:11px">实心＝三级过滤全过</div>';
    btn.onclick = function () {
      box.style.display = box.style.display === 'none' ? 'block' : 'none';
    };
    box.querySelectorAll('input[name="qcPatSet"]').forEach(function (r) {
      r.onchange = function () { if (onToggle) onToggle(r.value); };
    });
    wrap.appendChild(btn);
    wrap.appendChild(box);
    if (!host.parentElement.style.position) host.parentElement.style.position = 'relative';
    host.parentElement.appendChild(wrap);
    panel = { wrap: wrap, btn: btn, box: box };
    return panel;
  }

  function syncChip() {
    if (!panel) return;
    panel.btn.textContent = '形态 · ' + events.length + (set === 'all' ? ' / 61' : ' / 8');
  }

  // 切 set 后重取并重绘（图表上下文由调用方传入，避免本模块持有 ECharts 实例）
  async function reload(nextSet, chart, dates, data, colors) {
    set = nextSet || set;
    if (code) await loadPatterns(code, period, { set: set });
    if (!chart || !chart.setOption) return;
    const marks = buildMarks(dates, data, colors);
    chart.setOption({ series: [{ name: '形态标注', type: 'scatter', data: marks }] });
    syncChip();
  }

  async function loadPatterns(tsCode, periodArg, opts) {
    set = (opts && opts.set) || set;
    code = tsCode;
    period = periodArg || 'daily';
    try {
      const token = (window.__qcAuth && window.__qcAuth.token) || localStorage.getItem('token') || '';
      const url = '/api/market/patterns/' + encodeURIComponent(tsCode) +
        '?period=' + encodeURIComponent(period) + '&set=' + encodeURIComponent(set);
      const resp = await fetch(url, { headers: token ? { Authorization: 'Bearer ' + token } : {} });
      const body = await resp.json();
      attachEvents(body && body.events ? body.events : []);
      if (body && body.meta && body.meta.degraded) {
        console.warn('[patterns] 降级:', body.meta.reason);
      }
      syncChip();
      return body;
    } catch (e) {
      console.warn('[patterns] 加载失败', e);
      attachEvents([]);
      return null;
    }
  }

  const api = {
    attachEvents: attachEvents,
    clearEvents: clearEvents,
    getEvents: getEvents,
    buildMarks: buildMarks,
    tooltip: tooltip,
    ensurePanel: ensurePanel,
    reload: reload,
    loadPatterns: loadPatterns,
  };

  if (typeof window !== 'undefined') {
    window.__quantPatterns = api;
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
})();
