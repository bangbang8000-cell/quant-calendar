// quant-calendar: charts module v3.2.0
// K线图表渲染 (从 index.html 提取, 保持签名兼容)
// renderKlineChart(chart, data, period, isIndex, isMobile)
// v3.17.9 (FR-3.17.9): 大样本降采样(桶式 min/max, 纯函数) + echarts 懒加载
(function() {
  // 降采样阈值: 超过该点数先压缩再送 ECharts, 保证 5000 点不卡顿
  const KLINE_MAX_RENDER_POINTS = 2000;

  // v3.17.9 (FR-3.17.9): 桶式 min/max 降采样 — 纯函数 (浏览器/Node 均可 require 测试)
  // 每桶保留「最低价最低」与「最高价最高」两根K线 (最多2点/桶, 保留价格包络极值),
  // 桶数为 maxPoints/2, 保证输出点数 ≤ maxPoints。
  // data 行格式: [date, open, close, low, high, vol, ma5, ma10, ma20, ma60, vol_ma5]
  // 返回新数组 (不修改入参); 少于/等于 maxPoints 时原样返回。
  function downsampleSeries(data, maxPoints) {
    if (!Array.isArray(data)) return data;
    if (data.length <= maxPoints) return data;
    const out = [];
    // 每桶最多产出 2 点 (minLow + maxHigh), 故桶数 = maxPoints / 2 → 输出 ≤ maxPoints
    const bucketSize = (data.length / maxPoints) * 2;
    for (let i = 0; i < data.length; i += bucketSize) {
      const start = Math.floor(i);
      const end = Math.min(data.length, Math.ceil(i + bucketSize));
      let minLow = Infinity, minLowIdx = -1;
      let maxHigh = -Infinity, maxHighIdx = -1;
      for (let j = start; j < end; j++) {
        const row = data[j];
        if (!row) continue;
        const low = (row[3] != null) ? Number(row[3]) : Infinity;
        const high = (row[4] != null) ? Number(row[4]) : -Infinity;
        if (low < minLow) { minLow = low; minLowIdx = j; }
        if (high > maxHigh) { maxHigh = high; maxHighIdx = j; }
      }
      if (minLowIdx >= 0) out.push(data[minLowIdx]);
      if (maxHighIdx >= 0 && maxHighIdx !== minLowIdx) out.push(data[maxHighIdx]);
    }
    return out;
  }

  // v3.17.9 (FR-3.17.9): echarts 懒加载 — 非首屏按需注入, 首次进入图表时经动态 script 加载
  // CSP script-src 含 'self', 同源 /static/lib/echarts.min.js 可被动态加载。
  let _echartsPromise = null;
  function ensureEcharts() {
    if (typeof echarts !== 'undefined') return Promise.resolve();
    if (!_echartsPromise) {
      _echartsPromise = new Promise(function (resolve, reject) {
        const s = document.createElement('script');
        s.src = '/static/lib/echarts.min.js';
        s.async = true;
        s.onload = function () {
          if (typeof echarts !== 'undefined') resolve();
          else reject(new Error('echarts 加载后未定义'));
        };
        s.onerror = function () { reject(new Error('echarts.min.js 加载失败')); };
        document.head.appendChild(s);
      });
    }
    return _echartsPromise;
  }

  function getThemeColors() {
    const rootStyle = getComputedStyle(document.documentElement);
    return {
      primary: rootStyle.getPropertyValue('--primary-color').trim() || '#2563eb',
      up: rootStyle.getPropertyValue('--color-up').trim() || '#43e97b',
      down: rootStyle.getPropertyValue('--color-down').trim() || '#fa709a',
      textSecondary: rootStyle.getPropertyValue('--text-secondary').trim() || '#6b7280',
      borderLight: rootStyle.getPropertyValue('--border-light').trim() || '#e5e7eb',
    };
  }

  // v3.15 (15.4): 单令牌运行时读取 — ECharts canvas 无法解析 CSS var(), 令牌优先, 字面量兜底
  // V6.10 (D): 纯函数构建器会在 Node 下被测试直接调用 —— 无 DOM 时必须优雅降级为空串,
  // 由调用点的 `|| 兜底色` 接管, 而不是抛 ReferenceError。
  const getCSSVar = (n) => {
    try {
      if (typeof getComputedStyle !== 'function' || typeof document === 'undefined') return '';
      return (getComputedStyle(document.documentElement).getPropertyValue(n) || '').trim();
    } catch (e) { return ''; }
  };

  // V5.0.5 (T-5.0.54): 图表语义配色 palette — 语义角色 → 令牌 (令牌优先, 显式字面量兜底)
  // 语义角色: up/down(涨跌) neutral(中性) accent(强调) risk(风险) warn(警示)
  //           success(成功) grid/axis(网格/轴线) bg(画布) series(8 序列色)
  function chartPalette() {
    return {
      up: getCSSVar('--color-up') || '#E63946',
      down: getCSSVar('--color-down') || '#2E7D32',
      neutral: getCSSVar('--color-neutral') || '#43a047',
      accent: getCSSVar('--color-accent') || '#F59E0B',
      risk: getCSSVar('--color-danger') || '#C62828',
      warn: getCSSVar('--color-warning') || '#FF9800',
      success: getCSSVar('--color-success') || '#4CAF50',
      primary: getCSSVar('--qc-primary-600') || '#b8922a',
      grid: getCSSVar('--chart-split') || '#e2e8f0',
      axis: getCSSVar('--chart-axis') || '#cbd5e1',
      bg: getCSSVar('--chart-bg') || 'transparent',
      // V6.0 (DS-6.0 §2.6): 序列色板金化 — 金色系 + 辅助灰, 涨跌语义色置后由显式引用使用
      series: [
        getCSSVar('--qc-primary-600') || '#b8922a',
        getCSSVar('--qc-primary-500') || '#c49b2e',
        getCSSVar('--qc-primary-700') || '#8f6f1f',
        getCSSVar('--qc-primary-400') || '#d4b352',
        getCSSVar('--color-up') || '#E63946',
        getCSSVar('--color-down') || '#2E7D32',
        getCSSVar('--color-accent') || '#F59E0B',
        getCSSVar('--qc-neutral-400') || '#b8ae9f',
      ],
    };
  }

  // 6.6 (T-6.6.28, PRD FR-6.6.5): 第 6 参 summary = 行情摘要(总市值/多周期涨跌幅),
  // 由图表 tooltip 展示 —— 用户要求「鼠标悬浮后信息也要展示」。可空, 空了不影响原行为。
  // ===== v7.40 形态标注层（FR-PS-U02/U07/U08/U09/U10/U11）=====
  // 独立于价格序列：按 date 对齐，不参与降采样，不改原 K 线接口结构。
  let _patternEvents = [];
  let _patternSet = 'core';
  let _patternCode = null;
  let _patternPeriod = 'daily';
  let _patternPanel = null;

  function attachPatternEvents(events) {
    _patternEvents = Array.isArray(events) ? events.slice() : [];
  }

  function clearPatternEvents() {
    _patternEvents = [];
  }

  // 形态事件 → scatter 数据点：方向箭头 + 2 字缩写，极值外扩，同根合并
  function buildPatternMarks(dates, data, colors) {
    if (!_patternEvents.length || !data || !data.length) return [];
    const idxByDate = new Map();
    for (let i = 0; i < data.length; i++) {
      const raw = String(data[i][0]).replace(/-/g, '').slice(0, 8);
      idxByDate.set(raw, i);
    }
    const merged = new Map();
    for (const e of _patternEvents) {
      const key = String(e.date).replace(/-/g, '').slice(0, 8);
      if (!idxByDate.has(key)) continue;   // 不在当前可视/返回区间内
      if (!merged.has(key)) merged.set(key, []);
      merged.get(key).push(e);
    }
    const out = [];
    for (const entry of merged) {
      const key = entry[0], evs = entry[1];
      const row = data[idxByDate.get(key)];
      const high = Number(row[4]), low = Number(row[3]);
      if (!isFinite(high) || !isFinite(low)) continue;
      const pad = Math.max(high - low, high * 0.004) * 0.6;   // 极值外扩（0.3×ATR 的等价近似）
      const bull = evs.some(e => Number(e.direction) > 0);
      const top = evs.slice().sort((a, b) => (Number(b.ctx_level) || 0) - (Number(a.ctx_level) || 0))[0];
      const solid = (Number(top.ctx_level) || 0) >= 3;        // 三级过滤全过 = 实心
      const text = (bull ? '▲' : '▼') + (top.abbr || '');
      out.push({
        value: [dates[idxByDate.get(key)], bull ? high + pad : low - pad],
        symbol: solid ? 'circle' : 'emptyCircle',
        symbolSize: 7,
        itemStyle: { color: bull ? colors.up : colors.down, borderColor: bull ? colors.up : colors.down },
        label: {
          show: true, formatter: text, position: bull ? 'top' : 'bottom',
          color: bull ? colors.up : colors.down, fontSize: 10, fontWeight: 600,
        },
        _events: evs,
      });
    }
    return out;
  }

  function _patternTooltip(evs) {
    return evs.map(function (e) {
      const dir = Number(e.direction) > 0 ? '看涨' : '看跌';
      const c = e.ctx || {};
      const mark = function (v) { return v ? '✓' : '✗'; };
      return '<div style="margin-top:2px">' + (e.name || e.pattern_id) + ' · ' + dir +
        '<br/><span style="opacity:.7">位置' + mark(c.L1) + ' 趋势' + mark(c.L2) + ' 量能' + mark(c.L3) +
        ' · 等级' + (e.ctx_level || 0) + '/3</span></div>';
    }).join('');
  }

  // 形态开关面板：右上角悬浮胶囊（FR-PS-U10）
  function ensurePatternPanel(chart, onToggle) {
    if (!chart || typeof document === 'undefined') return null;
    if (_patternPanel) return _patternPanel;
    const host = chart.getDom && chart.getDom();
    if (!host || !host.parentElement) return null;
    const wrap = document.createElement('div');
    wrap.className = 'qc-pattern-panel';
    wrap.style.cssText = 'position:absolute;top:8px;right:8px;z-index:20;font-size:12px;';
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'qc-pattern-chip';
    btn.style.cssText = 'padding:3px 8px;border-radius:999px;border:1px solid var(--border-light);' +
      'background:var(--bg-card);color:var(--text-secondary);cursor:pointer;';
    const panel = document.createElement('div');
    panel.style.cssText = 'display:none;margin-top:6px;padding:8px;border-radius:8px;border:1px solid var(--border-light);' +
      'background:var(--bg-card);box-shadow:0 4px 12px rgba(0,0,0,.12);min-width:150px;';
    panel.innerHTML =
      '<label style="display:block;cursor:pointer"><input type="radio" name="qcPatSet" value="core" checked/> 核心 8 种</label>' +
      '<label style="display:block;cursor:pointer"><input type="radio" name="qcPatSet" value="all"/> 全部候选 61 种</label>' +
      '<div style="margin-top:6px;opacity:.6;font-size:11px">实心＝三级过滤全过</div>';
    btn.onclick = function () {
      panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
    };
    panel.querySelectorAll('input[name="qcPatSet"]').forEach(function (r) {
      r.onchange = function () { onToggle && onToggle(r.value); };
    });
    wrap.appendChild(btn);
    wrap.appendChild(panel);
    host.parentElement.style.position = host.parentElement.style.position || 'relative';
    host.parentElement.appendChild(wrap);
    _patternPanel = { wrap: wrap, btn: btn, panel: panel };
    return _patternPanel;
  }

  async function loadPatterns(tsCode, period, opts) {
    const set = (opts && opts.set) || _patternSet;
    _patternCode = tsCode;
    _patternPeriod = period || 'daily';
    _patternSet = set;
    try {
      const token = (window.__qcAuth && window.__qcAuth.token) || localStorage.getItem('token') || '';
      const resp = await fetch('/api/market/patterns/' + encodeURIComponent(tsCode) +
        '?period=' + encodeURIComponent(_patternPeriod) + '&set=' + encodeURIComponent(set),
        { headers: token ? { Authorization: 'Bearer ' + token } : {} });
      const body = await resp.json();
      attachPatternEvents(body && body.events ? body.events : []);
      if (body && body.meta && body.meta.degraded) {
        console.warn('[patterns] 降级:', body.meta.reason);
      }
      if (_patternPanel) {
        _patternPanel.btn.textContent = '形态 · ' + _patternEvents.length +
          (set === 'all' ? ' / 61' : ' / 8');
      }
      return body;
    } catch (e) {
      console.warn('[patterns] 加载失败', e);
      attachPatternEvents([]);
      return null;
    }
  }

  function renderKlineChart(chart, data, period, isIndex = false, isMobile = false, summary = null) {
    if (!data || data.length === 0) return;

    // v3.17.9 (FR-3.17.9): 大样本降采样 — 超过阈值先做桶式 min/max, 保证 5000 点渲染不卡顿
    if (data.length > KLINE_MAX_RENDER_POINTS) {
      data = downsampleSeries(data, KLINE_MAX_RENDER_POINTS);
    }

    // V4.0 bugfix: 兼容 YYYYMMDD 与 YYYY-MM-DD 两种日期格式(akshare 源返回带横线)
    const dates = data.map(d => (typeof d[0] === 'string' && d[0].indexOf('-') >= 0)
      ? d[0]
      : d[0].slice(0, 4) + '-' + d[0].slice(4, 6) + '-' + d[0].slice(6, 8));
    const colors = getThemeColors();
    // v3.15 (15.4): MA 均线色随主题重绘 — 渲染时读令牌, 硬编码兜底显式标注
    /* qc-allow-hardcode: ECharts canvas 无法解析 CSS 变量, 此处为显式运行时兜底字面量 */
    const maColors = {
      ma5: getCSSVar('--color-accent') || '#F59E0B',
      ma10: getCSSVar('--color-primary') || '#3B82F6',
      ma20: getCSSVar('--color-warning') || '#8B5CF6',
      ma60: getCSSVar('--color-success') || '#10B981',
    };

    // K线数据: [open, close, low, high]
    const klineData = data.map(d => [d[1], d[2], d[3], d[4]]);
    const volData = data.map(d => d[5]);
    const ma5Data = data.map(d => d[6]);
    const ma10Data = data.map(d => d[7]);
    const ma20Data = data.map(d => d[8]);
    const ma60Data = data.map(d => d[9]);
    const volMa5Data = data.map(d => d[10]);

    const isDark = getComputedStyle(document.documentElement).getPropertyValue('--bg-card').trim().match(/^#[0-9a-fA-F]{6}$/) ?
      parseInt(getComputedStyle(document.documentElement).getPropertyValue('--bg-card').trim().slice(1, 3), 16) < 80 : false;
    const tooltipBg = isDark ? 'rgba(30,41,59,0.96)' : 'rgba(255,255,255,0.96)';
    const gridColor = colors.borderLight;

    const option = {
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        // v3.11 (FR-3.11.8): 十字线读价 — 双盘(价格/成交量)联动, 点击锁定读价, 悬停实时跟读
        triggerOn: 'mousemove|click',
        confine: true,
        axisPointer: {
          type: 'cross',
          snap: true,
          z: 100,
          link: [{ xAxisIndex: 'all' }],
          label: { backgroundColor: colors.primary, color: '#ffffff', fontWeight: 600, fontSize: 11 },  /* qc-allow-hardcode: 令牌底色上的对比文字, 由对比度门禁覆盖 */
        },
        backgroundColor: tooltipBg,
        borderColor: gridColor,
        textStyle: { color: colors.textSecondary, fontSize: 12 },
        formatter: function (params) {
          if (!params || !params.length) return '';
          const idx = params[0].dataIndex;
          const d = data[idx];
          if (!d) return '';
          // v3.11 (FR-3.11.8): MA 图例开关联动 — 仅展示图例中开启的均线
          const cur = chart.getOption();
          const legendSelected = (cur.legend && cur.legend[0] && cur.legend[0].selected) || {};
          const showMA = (name) => legendSelected[name] !== false;
          const fmt = (v) => (v == null || isNaN(v)) ? '--' : Number(v).toFixed(2);
          const fmtVol = (v) => (v == null || isNaN(v)) ? '--' : (Number(v) / 10000).toFixed(2) + '万手';
          const lines = ['<div style="font-weight:600;color:' + colors.textSecondary + ';">' + dates[idx] + '</div>'];
          lines.push('开: ' + fmt(d[1]) + '　收: ' + fmt(d[2]));
          lines.push('低: ' + fmt(d[3]) + '　高: ' + fmt(d[4]));
          lines.push('成交量: ' + fmtVol(d[5]));
          if (d[6] != null && showMA('MA5')) lines.push('MA5: ' + fmt(d[6]));
          if (d[7] != null && showMA('MA10')) lines.push('MA10: ' + fmt(d[7]));
          if (d[8] != null && showMA('MA20')) lines.push('MA20: ' + fmt(d[8]));
          if (d[9] != null && showMA('MA60')) lines.push('MA60: ' + fmt(d[9]));
          if (d[10] != null) lines.push('VOL_MA5: ' + fmtVol(d[10]));
          // 6.6 (T-6.6.28): 悬浮补充总市值与日/周/月/季/年涨跌幅（≤2 位小数）
          if (summary) {
            // v7.36 (R3 / PAG-05): 指数无总市值概念时不把「不适用」原样塞进 tooltip
            const mv = summary.total_mv_text;
            if (mv && String(mv).indexOf('不适用') < 0) lines.push('总市值: ' + mv);
            const chg = summary.changes_text || {};
            const parts = [];
            [['day', '当日'], ['week', '周'], ['month', '月'], ['quarter', '季'], ['year', '年']]
              .forEach(function (p) { if (chg[p[0]] && chg[p[0]] !== '—') parts.push(p[1] + ' ' + chg[p[0]]); });
            if (parts.length) lines.push('涨跌幅: ' + parts.join('　'));
          }
          return lines.join('<br/>');
        },
      },
      legend: {
        data: ['K线', 'MA5', 'MA10', 'MA20', 'MA60'],
        // v3.11 (FR-3.11.8): MA 图例开关 — 点击图例项即可开关对应均线/K线
        type: 'scroll',
        selectedMode: 'multiple',
        icon: 'roundRect',
        itemWidth: 14,
        itemHeight: 8,
        selected: { 'K线': true, 'MA5': true, 'MA10': true, 'MA20': true, 'MA60': true },
        top: isMobile ? 0 : 8,
        textStyle: { color: colors.textSecondary, fontSize: 11 },
      },
      grid: [
        { left: 56, right: 16, top: isMobile ? 30 : 40, height: isMobile ? '48%' : '52%' },
        { left: 56, right: 16, top: isMobile ? '62%' : '68%', height: '18%' },
      ],
      xAxis: [
        { type: 'category', data: dates, boundaryGap: true, axisLine: { lineStyle: { color: gridColor } }, axisLabel: { color: colors.textSecondary, fontSize: 11 }, splitLine: { show: false } },
        { type: 'category', gridIndex: 1, data: dates, axisLabel: { show: false }, axisLine: { lineStyle: { color: gridColor } } },
      ],
      yAxis: [
        { scale: true, axisLine: { lineStyle: { color: gridColor } }, axisLabel: { color: colors.textSecondary, fontSize: 11, formatter: function (v) { const r = Math.round(v * 100) / 100; return (r % 1 === 0) ? String(Math.round(r)) : r.toFixed(2); } }, splitLine: { lineStyle: { color: gridColor, type: 'dashed' } } },
        { gridIndex: 1, axisLabel: { show: false }, splitLine: { show: false }, axisLine: { lineStyle: { color: gridColor } } },
      ],
      dataZoom: [
        { type: 'inside', xAxisIndex: [0, 1], start: Math.max(0, 100 - Math.min(120, data.length) * 3), end: 100 },
        { type: 'slider', xAxisIndex: [0, 1], bottom: 0, height: 18, borderColor: gridColor, textStyle: { color: colors.textSecondary, fontSize: 10 } },
      ],
      series: [
        {
          name: 'K线', type: 'candlestick', data: klineData,
          itemStyle: { color: colors.up, color0: colors.down, borderColor: colors.up, borderColor0: colors.down },
        },
        { name: 'MA5', type: 'line', data: ma5Data, smooth: true, symbol: 'none', lineStyle: { width: 1.2, color: maColors.ma5 } },
        { name: 'MA10', type: 'line', data: ma10Data, smooth: true, symbol: 'none', lineStyle: { width: 1.2, color: maColors.ma10 } },
        { name: 'MA20', type: 'line', data: ma20Data, smooth: true, symbol: 'none', lineStyle: { width: 1.2, color: maColors.ma20 } },
        { name: 'MA60', type: 'line', data: ma60Data, smooth: true, symbol: 'none', lineStyle: { width: 1.2, color: maColors.ma60 } },
        {
          name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: volData,
          itemStyle: { color: function(p) { const i = p.dataIndex; return data[i][1] >= data[i][2] ? colors.up : colors.down; } },
        },
        { name: 'VOL_MA5', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: volMa5Data, smooth: true, symbol: 'none', lineStyle: { width: 1, color: maColors.ma5, type: 'dashed' } },
      ],
    };

    // v7.40: 形态标注层（独立 series，不参与降采样、不遮挡价格主图）
    const _marks = buildPatternMarks(dates, data, colors);
    if (_marks.length) {
      option.series.push({
        name: '形态标注',
        type: 'scatter',
        z: 20,
        data: _marks,
        tooltip: { formatter: function (p) { return _patternTooltip(p.data._events || []); } },
      });
      ensurePatternPanel(chart, function (set) {
        const code = _patternCode;
        const period0 = _patternPeriod;
        if (!code) return;
        loadPatterns(code, period0, { set: set }).then(function () {
          const inst = chart;
          if (inst && inst.getOption) {
            const opt = inst.getOption();
            if (opt && opt.series) {
              const idx = opt.series.findIndex(function (s) { return s.name === '形态标注'; });
              if (idx >= 0) {
                const fresh = buildPatternMarks(dates, data, colors);
                inst.setOption({ series: [{ name: '形态标注', data: fresh }] });
              }
            }
          }
        });
      });
    }
    chart.setOption(option, true);
  }

  // ─── v3.16 (16.4): K线实例生命周期 — 从 app-logic 下沉，统一按 containerId 管理 ───
  // 实例 init/reuse/dispose、主题注入、图例联动、渲染缓存(主题重绘)、缩放、resize 全部收敛于此。
  const _klineRegistry = new Map();  // containerId -> { chart, cache }

  function _klineRec(containerId) {
    if (!_klineRegistry.has(containerId)) _klineRegistry.set(containerId, { chart: null, cache: null });
    return _klineRegistry.get(containerId);
  }

  // 渲染到指定容器（实例懒创建 + 主题注入 + 图例联动 + 缓存）
  // opts: { onLegend:(selected)=>void, isMobile:bool }
  async function renderKlineTo(containerId, data, period, isIndex = false, opts = {}) {
    await ensureEcharts();  // v3.17.9: 懒加载 echarts（非首屏按需）
    const rec = _klineRec(containerId);
    // v3.22-kline-fix: 容器 v-if 渲染有时序竞态(弹窗刚打开/tab切换) — 轮询等待容器就绪,
    //   最多 ~800ms; 替代原先立即抛错导致 loadStockKline catch → "K线加载失败"
    let el = document.getElementById(containerId);
    if (!el) {
      for (let i = 0; i < 16; i++) {
        await new Promise((r) => setTimeout(r, 50));
        el = document.getElementById(containerId);
        if (el) break;
      }
    }
    if (!el) throw new Error('无法找到图表容器: ' + containerId);
    if (el.offsetWidth < 50) { el.style.minWidth = '600px'; el.style.minHeight = '300px'; }
    // v3.17.7 (bugfix): 容器 DOM 可能被 v-if 销毁重建(tab 切换) — 旧实例仍绑定已移除的 DOM,
    //   必须检测 getDom() 不一致后 dispose 重建, 否则图表画到不可见元素上, 新容器永远空白
    if (!rec.chart || rec.chart.isDisposed() || rec.chart.getDom() !== el) {
      if (rec.chart) { try { rec.chart.dispose(); } catch (e) { /* ignore */ } }
      rec.chart = echarts.init(el);
      rec.chart.setOption(window.__quantModules.echartsTheme.getEChartsTheme());
      const onLegend = opts.onLegend;
      if (typeof onLegend === 'function') {
        rec.chart.on('legendselectchanged', (p) => { if (p && p.selected) onLegend(p.selected); });
      }
    }
    renderKlineChart(rec.chart, data, period, isIndex, !!opts.isMobile, opts.summary || null);
    rec.cache = { data, period, isIndex, isMobile: !!opts.isMobile, summary: opts.summary || null };
    return rec.chart;
  }

  function disposeKline(containerId) {
    const rec = _klineRegistry.get(containerId);
    if (rec && rec.chart) { rec.chart.dispose(); rec.chart = null; rec.cache = null; }
  }

  function resizeKline(containerId) {
    const rec = _klineRegistry.get(containerId);
    if (rec && rec.chart) rec.chart.resize();
  }

  function zoomKline(containerId, tradingDays) {
    const rec = _klineRegistry.get(containerId);
    const chart = rec && rec.chart;
    if (!chart) return;
    if (tradingDays <= 0) {
      chart.dispatchAction({ type: 'dataZoom', start: 0, end: 100 });
    } else {
      const total = 60; // 总数据点数
      const end = 100;
      const start = Math.max(0, ((total - tradingDays) / total) * 100);
      chart.dispatchAction({ type: 'dataZoom', start: Math.round(start), end });
    }
  }

  // 主题切换 → 用缓存数据按新色重建，保留 MA 图例选择
  function redrawKline(containerId) {
    const rec = _klineRegistry.get(containerId);
    if (!rec || !rec.chart || !rec.cache || rec.chart.isDisposed()) return;
    const prevSel = rec.chart.getOption()?.legend?.[0]?.selected || null;
    renderKlineChart(rec.chart, rec.cache.data, rec.cache.period, rec.cache.isIndex, rec.cache.isMobile, rec.cache.summary || null);
    if (prevSel) rec.chart.setOption({ legend: { selected: prevSel } });
  }

  function getKlineChart(containerId) {
    const rec = _klineRegistry.get(containerId);
    return rec && rec.chart;
  }

  // ─── v3.17.4 (FR-3.17.4): 回测净值/对比图实例生命周期 — 与 K线同模式管理 ───
  // 渲染净值对比图（多线 + 图例联动 + 最大回撤 markArea）。
  // buildOption: () => ECharts option 工厂（渲染时读 CSS 令牌，主题切换重绘时重跑）。
  const _backtestRegistry = new Map();  // containerId -> { chart, cache }
  function _backtestRec(containerId) {
    if (!_backtestRegistry.has(containerId)) _backtestRegistry.set(containerId, { chart: null, cache: null });
    return _backtestRegistry.get(containerId);
  }

  function renderBacktestTo(containerId, buildOption, opts = {}) {
    return ensureEcharts().then(function () {  // v3.17.9: 懒加载 echarts（非首屏按需）
    const rec = _backtestRec(containerId);
    const el = document.getElementById(containerId);
    if (!el) throw new Error('无法找到图表容器: ' + containerId);
    if (el.offsetWidth < 50) { el.style.minWidth = '600px'; el.style.minHeight = '300px'; }
    // v3.17.4: KeepAlive 子页切换后旧实例可能绑定到已脱离 DOM 的容器 → 重建
    if (rec.chart && rec.chart.getDom && rec.chart.getDom() !== el) {
      try { rec.chart.dispose(); } catch (e) { /* ignore */ }
      rec.chart = null;
    }
    if (!rec.chart) {
      rec.chart = echarts.init(el);
      rec.chart.setOption(window.__quantModules.echartsTheme.getEChartsTheme());
      if (!rec.resizeBound) {
        rec.resizeBound = true;
        window.addEventListener('resize', function () {
          if (rec.chart && !rec.chart.isDisposed()) rec.chart.resize();
        });
      }
    }
    const option = typeof buildOption === 'function' ? buildOption() : buildOption;
    rec.chart.setOption(option, true);
    rec.cache = { buildOption, key: opts.key || '' };
    return rec.chart;
    });
  }

  // 主题切换 → 用缓存 option 工厂重跑（新色重建，保留图例选中）
  function redrawBacktest(containerId) {
    const rec = _backtestRegistry.get(containerId);
    if (!rec || !rec.chart || !rec.cache || rec.chart.isDisposed()) return;
    const prevSel = rec.chart.getOption()?.legend?.[0]?.selected || null;
    const option = typeof rec.cache.buildOption === 'function' ? rec.cache.buildOption() : rec.cache.buildOption;
    rec.chart.setOption(option, true);
    if (prevSel && option && option.legend && option.legend.selected) {
      rec.chart.setOption({ legend: { selected: prevSel } });
    }
  }

  function disposeBacktest(containerId) {
    const rec = _backtestRegistry.get(containerId);
    if (rec && rec.chart) { rec.chart.dispose(); rec.chart = null; rec.cache = null; }
  }

  function resizeBacktest(containerId) {
    const rec = _backtestRegistry.get(containerId);
    if (rec && rec.chart) rec.chart.resize();
  }

  // ─── v3.17.8 (FR-3.17.5): 组合收益曲线 — 与回测图同模式管理 (option 工厂缓存, 主题切换重绘) ───
  const _portfolioRegistry = new Map();
  function _portfolioRec(containerId) {
    if (!_portfolioRegistry.has(containerId)) _portfolioRegistry.set(containerId, { chart: null, cache: null });
    return _portfolioRegistry.get(containerId);
  }

  function renderPortfolioTo(containerId, buildOption, opts = {}) {
    return ensureEcharts().then(function () {  // v3.17.9: 懒加载 echarts（非首屏按需）
    const rec = _portfolioRec(containerId);
    const el = document.getElementById(containerId);
    if (!el) return null;
    if (el.offsetWidth < 50) { el.style.minWidth = '600px'; el.style.minHeight = '300px'; }
    if (rec.chart && rec.chart.getDom && rec.chart.getDom() !== el) {
      try { rec.chart.dispose(); } catch (e) { /* ignore */ }
      rec.chart = null;
    }
    if (!rec.chart) {
      rec.chart = echarts.init(el);
      rec.chart.setOption(window.__quantModules.echartsTheme.getEChartsTheme());
      if (!rec.resizeBound) {
        rec.resizeBound = true;
        window.addEventListener('resize', function () {
          if (rec.chart && !rec.chart.isDisposed()) rec.chart.resize();
        });
      }
    }
    const option = typeof buildOption === 'function' ? buildOption() : buildOption;
    rec.chart.setOption(option, true);
    rec.cache = { buildOption, key: opts.key || '' };
    return rec.chart;
    });
  }

  function redrawPortfolio(containerId) {
    const rec = _portfolioRegistry.get(containerId);
    if (!rec || !rec.chart || !rec.cache || rec.chart.isDisposed()) return;
    const option = typeof rec.cache.buildOption === 'function' ? rec.cache.buildOption() : rec.cache.buildOption;
    rec.chart.setOption(option, true);
  }

  function disposePortfolio(containerId) {
    const rec = _portfolioRegistry.get(containerId);
    if (rec && rec.chart) { rec.chart.dispose(); rec.chart = null; rec.cache = null; }
  }

  function resizePortfolio(containerId) {
    const rec = _portfolioRegistry.get(containerId);
    if (rec && rec.chart) rec.chart.resize();
  }

  // ─── V5.2.0 (FR-5.2.0.7): 通用简单图(柱状/折线) — 复用 portfolio 注册表模式
  // 任意 option 工厂; 懒加载 echarts + 主题注入 + resize 与 K线/回测同模式管理。
  const renderSimpleChartTo = renderPortfolioTo;
  const redrawSimpleChart = redrawPortfolio;
  const disposeSimpleChart = disposePortfolio;
  const resizeSimpleChart = resizePortfolio;

  // ─── V5.3.0 (T-5.3.2.3 / FR-5.3.2.3): 专业图表 option 工厂 (纯函数, node 可测) ───
  // 组合净值 + 回撤双轴: 主轴净值(折线) + 副轴回撤(面积, 0% 基准以下)。
  // nav 与 drawdown 数组等长; drawdown 以 % 计 (负值向下)。
  function buildNavDrawdownOption(nav, drawdown, dates, opts) {
    opts = opts || {};
    const ddColor = opts.drawdownColor || getCSSVar('--state-danger-solid') || '#C62828';  /* qc-allow-hardcode: Node 无 DOM 兜底 */
    return {
      tooltip: { trigger: 'axis' },
      legend: { data: [opts.navLabel || '净值', opts.ddLabel || '回撤'] },
      grid: { left: 48, right: 48, top: 32, bottom: 28 },
      xAxis: { type: 'category', data: dates || [], boundaryGap: false },
      yAxis: [
        { type: 'value', scale: true, name: opts.navName || '净值', axisLabel: { formatter: '{value}' } },
        { type: 'value', name: opts.ddName || '回撤%', axisLabel: { formatter: '{value}%' } },
      ],
      series: [
        { name: opts.navLabel || '净值', type: 'line', data: nav || [], showSymbol: false,
          smooth: true, lineStyle: { width: 2 } },
        { name: opts.ddLabel || '回撤', type: 'line', yAxisIndex: 1, data: drawdown || [],
          showSymbol: false, areaStyle: { opacity: 0.25, color: ddColor },
          lineStyle: { color: ddColor, type: 'solid', width: 1.5 } },
      ],
    };
  }

  // 因子 IC 分位区间带: 中位线 + 25/75 分位上下界 (两线围成 band)。
  // data: { dates, median[], q25[], q75[] }
  function buildIcBandOption(data, opts) {
    opts = opts || {};
    const bandColor = opts.bandColor || getCSSVar('--state-info-solid') || '#1976d2';  /* qc-allow-hardcode: Node 无 DOM 兜底 */
    const dates = (data && data.dates) || [];
    const median = (data && data.median) || [];
    const q25 = (data && data.q25) || [];
    const q75 = (data && data.q75) || [];
    // ECharts 分位带: 用 q25 为下沿 + q75-q25 为 band (stack)。
    return {
      tooltip: { trigger: 'axis' },
      legend: { data: [opts.medianLabel || '中位IC', opts.bandLabel || '25–75分位'] },
      grid: { left: 48, right: 32, top: 32, bottom: 28 },
      xAxis: { type: 'category', data: dates, boundaryGap: false },
      yAxis: { type: 'value', name: 'IC', axisLabel: { formatter: '{value}' } },
      series: [
        { name: opts.medianLabel || '中位IC', type: 'line', data: median,
          showSymbol: false, lineStyle: { width: 2, color: bandColor } },
        { name: opts.bandLabel || '25–75分位', type: 'line', data: q25,
          showSymbol: false, lineStyle: { opacity: 0 }, stack: 'ic-band',
          areaStyle: { color: bandColor, opacity: 0.12 } },
        { name: '_bandH', type: 'line', data: q75.map(function (v, i) { return v - (q25[i] || 0); }),
          showSymbol: false, lineStyle: { opacity: 0 }, stack: 'ic-band',
          areaStyle: { color: bandColor, opacity: 0.12 } },
      ],
    };
  }

  // 情绪周期趋势带: 情绪值中轴 + 上/下界 (band), markLine 标过热/冰点分界。
  // data: { dates, value[], upper[], lower[] }
  function buildSentimentBandOption(data, opts) {
    opts = opts || {};
    const color = opts.color || getCSSVar('--color-ai') || '#7c3aed';  /* qc-allow-hardcode: Node 无 DOM 兜底 */
    const dates = (data && data.dates) || [];
    const value = (data && data.value) || [];
    const upper = (data && data.upper) || [];
    const lower = (data && data.lower) || [];
    return {
      tooltip: { trigger: 'axis' },
      legend: { data: [opts.valueLabel || '情绪', opts.bandLabel || '过热/冰点带'] },
      grid: { left: 48, right: 32, top: 32, bottom: 28 },
      xAxis: { type: 'category', data: dates, boundaryGap: false },
      yAxis: { type: 'value', min: 0, max: 100, axisLabel: { formatter: '{value}' } },
      series: [
        { name: opts.valueLabel || '情绪', type: 'line', data: value,
          showSymbol: false, smooth: true, lineStyle: { width: 2.5, color: color } },
        { name: opts.bandLabel || '过热/冰点带', type: 'line', data: upper,
          showSymbol: false, lineStyle: { opacity: 0 }, stack: 'senti-band',
          areaStyle: { color: color, opacity: 0.1 } },
        { name: '_bandL', type: 'line', data: lower.map(function (v, i) { return (upper[i] || 0) - v; }),
          showSymbol: false, lineStyle: { opacity: 0 }, stack: 'senti-band',
          areaStyle: { color: color, opacity: 0.1 } },
      ],
    };
  }

  const chartsApi = {
    renderKlineChart,
    renderKlineTo, disposeKline, resizeKline, zoomKline, redrawKline, getKlineChart,
    renderBacktestTo, redrawBacktest, disposeBacktest, resizeBacktest,
    renderPortfolioTo, redrawPortfolio, disposePortfolio, resizePortfolio,
    renderSimpleChartTo, redrawSimpleChart, disposeSimpleChart, resizeSimpleChart,
    buildNavDrawdownOption, buildIcBandOption, buildSentimentBandOption,
    downsampleSeries, ensureEcharts, KLINE_MAX_RENDER_POINTS, chartPalette,
    // v7.40 形态标注层
    attachPatternEvents, clearPatternEvents, loadPatterns, buildPatternMarks, ensurePatternPanel,
    init() { return { renderKlineChart, renderKlineTo, disposeKline, resizeKline, zoomKline, redrawKline, getKlineChart, renderBacktestTo, redrawBacktest, disposeBacktest, resizeBacktest, renderPortfolioTo, redrawPortfolio, disposePortfolio, resizePortfolio, renderSimpleChartTo, redrawSimpleChart, disposeSimpleChart, resizeSimpleChart, buildNavDrawdownOption, buildIcBandOption, buildSentimentBandOption, downsampleSeries, ensureEcharts, KLINE_MAX_RENDER_POINTS, chartPalette }; },
  };
  if (typeof window !== 'undefined') {
    if (!window.__quantModules) window.__quantModules = {};
    window.__quantModules.charts = chartsApi;
  }
  // v3.17.9: 降采样纯函数供 Node/pytest 单测（tests/test_performance.py）
  // V5.3.0 (T-5.3.2.3): 专业图表 option 工厂亦导出供 node 单测
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { downsampleSeries, KLINE_MAX_RENDER_POINTS,
                       buildNavDrawdownOption, buildIcBandOption, buildSentimentBandOption,
                       buildPatternMarks, attachPatternEvents, clearPatternEvents };
  }
})();
