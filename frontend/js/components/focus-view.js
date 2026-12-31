// quant-calendar: FocusView 组件 (v5.4.0 T-5.4.0.7/8 / FR-5.4.4)
// 重点跟踪视图: 今日概览 / 当日多时点结果 / 历史记录 / 效果块
// V5.4.2 (FR): ① 默认加载最近一次评估(/api/focus/latest) ② 按推荐档位(level)排序+归类渲染
//              ③ 入池状态徽标: 新入池/在池/已出池/从未入池 (后端 pool_state 派生)
// 数据: /api/focus/results|history|latest|stock/{code} + /api/ai/track (效果块)
// 动作已由后端按当前用户持仓派生 (5 档: 买入/持有/观望/减仓/卖出)
(function () {
  const { ref, computed, onMounted, onUnmounted, watch, inject } = Vue;
  window.__quantComponents = window.__quantComponents || {};

  const ACTION_ORDER = ['买入', '持有', '观望', '减仓', '卖出'];
  // V6.6: 动作档位语义色 (qc-status-dot 渲染, 与图例 .focus-action-* 同色)
  const ACTION_DOT = { '买入': 'is-success', '持有': 'is-warning', '观望': 'is-info', '减仓': 'is-danger', '卖出': 'is-danger' };
  // V6.6: 推荐档位语义色 (qc-status-dot 渲染)
  const TIER_DOT = { '强烈推荐': 'is-danger', '推荐': 'is-success', '谨慎推荐': 'is-warning', '中性': 'is-info', '观望': 'is-running' };
  const SESSIONS = [
    { v: 'pre_open', l: '盘前 09:00' },
    { v: 'intraday_1', l: '盘中 10:30' },
    { v: 'intraday_2', l: '盘中 14:00' },
    { v: 'after_close', l: '盘后 20:00' },
  ];
  const SESSION_LABELS = { pre_open: '盘前', intraday_1: '盘中', intraday_2: '盘中', after_close: '盘后' };
  const TRACK_WINDOWS = [
    { key: 'n5', label: '5 日命中' },
    { key: 'n10', label: '10 日命中' },
    { key: 'n20', label: '20 日命中' },
  ];

  function apiFetch(url) {
    const core = (window.__quantModules && window.__quantModules.core) || {};
    const fn = core.apiFetch || window.fetch;
    return fn(url).then((r) => (r.json ? r.json() : r));
  }

  function toLocalDate() {
    const d = new Date();
    const p = (n) => (n < 10 ? '0' + n : '' + n);
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  }

  window.__quantComponents.FocusView = {
    name: 'qc-focus-view',
    // 6.3.1 (T-6.3.1.3): 向页面侧上报四态 (取数失败/无数据), 由统一状态面板承接
    emits: ['load-state'],
    template: `
      <div>
        <!-- 今日概览卡 -->
        <div class="card mb-4">
          <div class="card-title"><qc-icon name="target" :size="14" /> 今日概览
            <span class="card-title-hint" v-if="latestNote">{{ latestNote }}</span>
            <span class="card-title-hint" v-if="baseNote">{{ baseNote }}</span>
          </div>
          <div class="flex-between mb-8">
            <div class="flex-gap-8">
              <el-date-picker v-model="curDate" type="date" size="small"
                value-format="YYYY-MM-DD" placeholder="选择日期" @change="loadAll"></el-date-picker>
              <el-radio-group v-model="session" size="small" @change="loadResults">
                <el-radio-button v-for="s in SESSIONS" :key="s.v" :value="s.v">{{ s.l }}</el-radio-button>
              </el-radio-group>
            </div>
            <div class="color-secondary">共 {{ results.total }} 只 · 按当前登记持仓派生</div>
          </div>
          <!-- V5.4.1 (R3): 5档动作分布可视化 — 堆叠条 + 图例 (主题令牌色) -->
          <div v-if="results.total > 0" class="focus-action-bar-wrap">
            <div class="focus-action-bar">
              <div v-for="a in ACTION_ORDER" :key="a"
                   class="focus-action-seg" :class="'focus-action-' + a"
                   :style="{ width: actionPct(a) }"
                   :title="a + ': ' + (results.actions[a] || 0)"></div>
            </div>
            <div class="focus-action-legend">
              <span v-for="a in ACTION_ORDER" :key="a" class="focus-action-legend-item">
                <span class="focus-action-dot" :class="'focus-action-' + a"></span>
                {{ a }} <b>{{ results.actions[a] || 0 }}</b>
              </span>
            </div>
          </div>
          <div v-else class="flex-gap-8">
            <el-tag v-for="a in ACTION_ORDER" :key="a" :type="tagType(a)" size="small" effect="light">
              <span class="qc-status-dot" :class="ACTION_DOT[a]"></span> {{ a }}: 0
            </el-tag>
          </div>
        </div>

        <!-- 当日多时点结果 -->
        <div class="card mb-4">
          <div class="card-title"><qc-icon name="bar-chart-3" :size="14" /> 当日多时点结果
            <span class="card-title-hint">时段: {{ sessionLabel }} · 点击行查看右栏详情</span>
          </div>
          <qc-state-panel v-if="loading" type="loading"></qc-state-panel>
          <div v-else-if="results.rows.length === 0" class="color-secondary">
            该日期/时段暂无评估结果（多时点评估由调度执行, 盘前 09:00 / 盘后 20:00 必做）
          </div>
          <div v-else>
            <!-- V5.19 (F6): 中栏档位分组列表 + 右栏详情工作区 (弹窗模式时仅列表全宽, 面板不渲染) -->
            <qc-detail-split :enabled="detailSplitEnabled">
            <template #list>
            <!-- V5.4.2 (FR): 按推荐档位归类 (强烈推荐→观望), 组内评分降序 — 后端 results.groups 已就绪 -->
            <template v-for="(rows, lv) in displayGroups" :key="lv">
              <div class="focus-tier-header">
                <span class="focus-tier-emoji"><span class="qc-status-dot" :class="TIER_DOT[lv] || 'is-info'"></span></span>
                <span class="focus-tier-name">{{ lv }}</span>
                <span class="color-secondary">({{ rows.length }})</span>
              </div>
              <div v-for="row in rows" :key="row.stock_code" class="focus-row"
                :class="{ 'is-active': detailSplitEnabled && stockDetail && stockDetail.stock === row.stock_code }"
                @click="openStockDetail(row.stock_code)" tabindex="0" role="button"
                @keydown.enter.prevent="openStockDetail(row.stock_code)">
                <!-- V5.15 (F5): 行结构对齐「关注」风格 — 状态点|名称(含入池徽章)|档位|评分|方向|操作 分列 -->
                <span class="focus-row-status"><span class="qc-status-dot" :class="ACTION_DOT[row.action] || 'is-info'"></span></span>
                <span class="focus-row-name">{{ row.stock_name }}
                  <span class="color-secondary">({{ row.stock_code }})</span>
                  <!-- V5.4.2 (FR): 入池状态徽标 — 新入池/在池/已出池 + 自选/持仓 -->
                  <span v-if="poolStatus[row.stock_code]" class="focus-row-badges">
                    <el-tag v-if="poolStatus[row.stock_code].source === 'both' || poolStatus[row.stock_code].source === 'watchlist'"
                      size="small" type="warning" effect="light" class="focus-badge"><qc-icon name="star" :size="14" /> 自选</el-tag>
                    <el-tag v-if="poolStatus[row.stock_code].pool_state === 'new_pool'"
                      size="small" type="success" effect="light" class="focus-badge"><qc-icon name="sparkles" :size="14" /> 新入池</el-tag>
                    <el-tag v-else-if="poolStatus[row.stock_code].pool_state === 'in_pool'"
                      size="small" type="primary" effect="light" class="focus-badge"><qc-icon name="map-pin" :size="14" /> 在池</el-tag>
                    <el-tag v-else-if="poolStatus[row.stock_code].pool_state === 'exited'"
                      size="small" type="warning" effect="light" class="focus-badge"><qc-icon name="log-out" :size="14" /> 已出池</el-tag>
                    <el-tag v-if="poolStatus[row.stock_code].holding" size="small" type="danger" effect="light" class="focus-badge">持仓</el-tag>
                  </span>
                </span>
                <span class="focus-row-tier"><el-tag :type="tagType(row.action)" size="small">{{ row.action }}</el-tag></span>
                <!-- v7.58.1 (FR-7581-U01): 评分 + 实时报价收进 .focus-row-metrics ——
                     .focus-row 是「子项显式占格」的 grid；竞价块若作直属子项会落到 28px 状态列并溢出压住评分 -->
                <span class="focus-row-metrics">
                  <span class="focus-row-score">评分 {{ fmtScore(row.total_score) }}</span>
                  <!-- v7.58 (FR-759-U10): 实时价 / 涨跌幅 / 信号 (无报价不显示, 不塌陷) -->
                  <span v-if="rtRow(row.stock_code)" class="rt-row-quote" :title="rtRowTitle(row.stock_code)">
                    <span :class="rtRow(row.stock_code).up ? 'is-up' : 'is-down'">{{ rtRow(row.stock_code).priceText }}</span>
                    <span :class="rtRow(row.stock_code).up ? 'is-up' : 'is-down'">{{ rtRow(row.stock_code).pctText }}</span>
                    <span v-if="rtRow(row.stock_code).signal" class="rt-warn-tag">{{ rtRow(row.stock_code).signal }}</span>
                  </span>
                </span>
                <span class="focus-row-dir">{{ row.direction || '震荡' }}</span>
                <!-- V5.26: 行尾圆形「打开详情」按钮已移除 —— 整行点击即打开,
                     且右栏 (qc-detail-split #pane) 默认已展示详情, 该按钮是重复入口 -->
              </div>
            </template>
            </template>
            <template #pane>
              <qc-stock-detail-dialog :embedded="true"></qc-stock-detail-dialog>
            </template>
            </qc-detail-split>
          </div>
        </div>

        <!-- 历史记录 -->
        <div class="card mb-4">
          <div class="card-title"><qc-icon name="history" :size="14" /> 历史记录 <span class="card-title-hint">当日时段分组</span></div>
          <div v-if="Object.keys(history.sessions || {}).length === 0" class="color-secondary">
            该日期暂无历史评估记录
          </div>
          <div v-else class="flex-gap-8">
            <el-tag v-for="(cnt, s) in history.sessions" :key="s" size="small" type="info">
              {{ SESSION_LABELS[s] || s }}: {{ cnt }} 只
            </el-tag>
          </div>
          <div class="mt-8">
            <div class="color-secondary mb-4">单股历史对比（不同时点/日期变化）</div>
            <div class="flex-gap-8">
              <el-input v-model="stockCode" size="small" placeholder="输入代码, 如 601985.SH"
                style="width:220px" @keyup.enter="loadStockHistory"></el-input>
              <el-button size="small" @click="loadStockHistory">查询</el-button>
            </div>
            <div v-if="stockHistory && stockHistory.length" class="mt-8">
              <div v-for="h in stockHistory" :key="h.trade_date + h.session" class="focus-row-sm">
                {{ h.trade_date }} · {{ SESSION_LABELS[h.session] || h.session }} ·
                {{ h.level || '—' }} · 评分 {{ fmtScore(h.total_score) }} ·
                {{ h.direction || '震荡' }}
                <span class="color-secondary">({{ h.model_provider }})</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 效果块 -->
        <div class="card">
          <div class="card-title"><qc-icon name="trending-up" :size="14" /> 评估效果 <span class="card-title-hint">历史命中率（决策复盘）</span></div>
          <qc-state-panel v-if="trackLoading" type="loading"></qc-state-panel>
          <div v-else class="flex-gap-8">
            <el-tag v-for="w in TRACK_WINDOWS" :key="w.key" size="small" :type="rateTagType(w.key)">
              {{ w.label }}: {{ fmtRate(w.key) }}
            </el-tag>
          </div>
          <div v-if="trackNote" class="color-secondary mt-8">{{ trackNote }}</div>
        </div>
      </div>`,
    setup(props, { emit }) {
      const state = inject('qcState');
      const curDate = ref(toLocalDate());
      const session = ref('after_close');
      const results = ref({ rows: [], actions: {}, total: 0, groups: {} });
      const history = ref({ sessions: {}, total: 0 });
      const track = ref(null);
      const trackLoading = ref(false);
      const trackNote = ref('');
      const loading = ref(false);
      // 6.3.1 (T-6.3.1.3): 取数失败 / 无数据 (真实判定, 上报页面侧统一面板)
      const hasError = ref(false);
      const isEmpty = ref(false);
      const expanded = ref([]);
      const stockCode = ref('');
      const stockHistory = ref(null);
      const detailCache = {};
      // V5.4.0 (FR-5.4.9): 自选/入池状态缓存 (code -> poolStatus)
      const poolStatus = ref({});
      let poolLoadSeq = 0;
      // V5.4.2 (FR): 最近一次评估信息 (/api/focus/latest) — 默认加载最近的一次
      const latestInfo = ref(null);

      // V5.4.2: 按推荐档位归类的展示分组 (后端 groups 已排序; 兼容旧返回回退单组)
      const displayGroups = computed(function () {
        const g = (results.value && results.value.groups) || {};
        if (Object.keys(g).length) return g;
        if (results.value && results.value.rows && results.value.rows.length) {
          return { '全部': results.value.rows };
        }
        return {};
      });
      // V5.4.2: 当前展示是否为最近一次评估 (提示文案)
      const latestNote = computed(function () {
        const li = latestInfo.value;
        if (!li || !li.date) return '';
        if (li.date !== curDate.value) return '';
        return '已加载最近一次评估: ' + li.date + ' · ' + (SESSION_LABELS[li.session] || li.session);
      });
      // V5.4.3 (FR-5.4.3): 说明"本次评分纳入的新入池范围" —
      // 盘前 = 前一交易日 20:00 算好的池 (昨晚算好); 盘后 = 当天收盘池。
      const baseNote = computed(function () {
        const d = results.value && results.value.base_date;
        if (!d) return '';
        if (d === curDate.value) {
          return '评分范围: ' + d + ' 收盘池 + 自选';
        }
        return '评分范围: ' + d + ' 收盘池(前一交易日算好) + 自选';
      });

      // 6.3.1 (T-6.3.1.3): 汇总四态并上报 (无数据 = 结果空且历史空且无错误)
      function emitState() {
        isEmpty.value = !hasError.value
          && ((results.value.rows || []).length === 0)
          && (Object.keys(history.value.sessions || {}).length === 0);
        emit('load-state', { error: hasError.value, empty: isEmpty.value });
      }

      function fmtScore(s) {
        if (s === null || s === undefined) return '—';
        const f = Number(s);
        return f === Math.floor(f) ? String(f) : f.toFixed(1);
      }
      // V5.4.1 (R3): 动作分布堆叠条宽度百分比
      function actionPct(a) {
        const total = results.value.total || 0;
        const n = (results.value.actions || {})[a] || 0;
        if (!total) return '0%';
        const pct = (n / total) * 100;
        return pct > 0 && pct < 4 ? '4%' : pct.toFixed(1) + '%';  // 保底 4% 使小份额可见
      }
      function tagType(a) {
        return { '买入': 'success', '持有': 'warning', '观望': 'info', '减仓': 'danger', '卖出': 'danger' }[a] || 'info';
      }
      function rateTagType(k) {
        const st = (track.value && track.value.overall && track.value.overall[k]) || null;
        if (!st || st.total === 0 || st.rate === null || st.rate === undefined) return 'info';
        return st.rate >= 60 ? 'success' : (st.rate >= 40 ? 'warning' : 'danger');
      }
      function fmtRate(k) {
        const st = (track.value && track.value.overall && track.value.overall[k]) || null;
        if (!st || st.total === 0 || st.rate === null || st.rate === undefined) return '样本不足';
        return st.rate.toFixed(1) + '% (' + st.total + ' 样本)';
      }
      // v7.17 (FR-101 / D-01): 原为普通函数, 模板 {{ sessionLabel }} 插值会 String(fn) 把函数源码渲染到界面。
      // 改为 computed: 模板无需加括号 (自动解包), 且随 session 变化自动更新。
      const sessionLabel = computed(function () {
        return SESSION_LABELS[session.value] || session.value;
      });
      function toggle(code) {
        const i = expanded.value.indexOf(code);
        if (i >= 0) expanded.value.splice(i, 1);
        else expanded.value.push(code);
      }
      function detailOf(row) {
        if (!row || !row.raw_json) return {};
        if (detailCache[row.stock_code + row.session + row.trade_date]) {
          return detailCache[row.stock_code + row.session + row.trade_date];
        }
        let d = {};
        try { d = JSON.parse(row.raw_json) || {}; } catch (e) { d = {}; }
        detailCache[row.stock_code + row.session + row.trade_date] = d;
        return d;
      }
      // V5.4.2 (FR): 解析最近一次评估 (日期+时段) — 默认加载最近的一次
      async function resolveLatest() {
        try {
          const res = await apiFetch('/api/focus/latest');
          const d = res && res.success && res.data;
          if (d && d.date) {
            latestInfo.value = d;
            curDate.value = d.date;
            if (d.session) session.value = d.session;
          }
        } catch (e) {
          console.warn('[focus] 最近一次评估解析失败:', e);
        }
      }
      async function loadResults() {
        loading.value = true;
        hasError.value = false;
        try {
          const res = await apiFetch('/api/focus/results?date=' + curDate.value + '&session=' + session.value);
          results.value = (res && res.success && res.data) || { rows: [], actions: {}, total: 0, groups: {} };
          loadPoolStatuses((results.value.rows || []).map(function (r) { return r.stock_code; }));
        } catch (e) {
          console.warn('[focus] 结果加载失败:', e);
          results.value = { rows: [], actions: {}, total: 0, groups: {} };
          hasError.value = true;
        } finally {
          loading.value = false;
          emitState();
        }
      }
      // V5.4.0 (FR-5.4.9) + FR-759-U01: 批量入池状态（单请求替代逐股 N+1，单股端点保留供弹窗）
      async function loadPoolStatuses(codes) {
        const seen = poolStatus.value || {};
        const pending = (codes || []).filter(function (c) { return c && !seen[c]; });
        if (!pending.length) return;
        const seq = ++poolLoadSeq;
        const unique = Array.from(new Set(pending));
        const fallback = function (code) {
          return { stock_code: code, source: 'none', sources: [],
            holding: false, pool_state: 'never', pool_history: null };
        };
        try {
          const res = await apiFetch('/api/focus/pool-statuses?codes='
            + encodeURIComponent(unique.join(',')) + '&date=' + encodeURIComponent(curDate.value));
          const data = (res && res.success && res.data) || {};
          unique.forEach(function (code) { seen[code] = data[code] || fallback(code); });
        } catch (e) {
          console.warn('[focus] 批量入池状态加载失败:', e);
          unique.forEach(function (code) { seen[code] = fallback(code); });
        }
        if (seq === poolLoadSeq) poolStatus.value = Object.assign({}, seen);
      }
      // V5.4.0 (FR-5.4.9): 打开股票详情弹窗 (K线/评估/问股)
      function openStockDetail(code) {
        const sd = state && state.showStockDetail;
        if (typeof sd === 'function') { sd(code); return; }
        // 兜底: 无弹窗能力时仅提示
        const ep = (window.__quantModules && window.__quantModules.element) || {};
        const msg = ep.Message || (window.ElementPlus && window.ElementPlus.ElMessage);
        if (msg) msg.info('请从其他页面打开股票详情: ' + code);
      }
      async function loadHistory() {
        try {
          const res = await apiFetch('/api/focus/history?date=' + curDate.value);
          history.value = (res && res.success && res.data) || { sessions: {}, total: 0 };
        } catch (e) {
          console.warn('[focus] 历史加载失败:', e);
          history.value = { sessions: {}, total: 0 };
          hasError.value = true;
        }
        emitState();
      }
      async function loadTrack() {
        trackLoading.value = true;
        try {
          const res = await apiFetch('/api/ai/track');
          if (res && res.success && res.data) {
            track.value = res.data;
            trackNote.value = (res.data.note || '').replace(/^免责声明[:：]?\s*/i, '');
          } else {
            track.value = null;
          }
        } catch (e) {
          console.warn('[focus] 效果块加载失败:', e);
          track.value = null;
          hasError.value = true;
        } finally {
          trackLoading.value = false;
          emitState();
        }
      }
      async function loadStockHistory() {
        const code = (stockCode.value || '').trim();
        if (!code) return;
        stockHistory.value = null;
        try {
          const res = await apiFetch('/api/focus/stock/' + encodeURIComponent(code));
          stockHistory.value = (res && res.success && res.data && res.data.rows) || [];
        } catch (e) {
          console.warn('[focus] 单股历史加载失败:', e);
          stockHistory.value = [];
        }
      }
      async function loadAll() {
        // FR-759-U02: 三项并列加载，避免串行叠加
        await Promise.all([loadResults(), loadHistory(), loadTrack()]);
      }
      // v7.58 (FR-759-U10): 重点跟踪行内实时价/信号 — 按当前结果行 codes 订阅 store
      const _rtStore = () => (window.__quantModules && window.__quantModules.realtimeQuotesStore) || null;
      function rtRow(code) {
        const st = _rtStore();
        const q = st && code ? st.quote(code) : null;
        if (!q) return null;
        const pct = Number(q.change_pct);
        const okPct = !isNaN(pct);
        const price = Number(q.price);
        const sig = st.signal(code);
        return {
          priceText: isNaN(price) ? '' : price.toFixed(2),
          pctText: okPct ? ((pct > 0 ? '+' : '') + pct.toFixed(2) + '%') : '',
          up: okPct && pct >= 0,
          signal: sig ? sig.text : '',
        };
      }
      function rtRowTitle(code) {
        const st = _rtStore();
        const q = st && code ? st.quote(code) : null;
        if (!q) return '';
        const ms = q._srv || q.ts || q._at;
        if (!ms) return '实时行情';
        const d = new Date(Number(ms) + 8 * 3600 * 1000);
        const p2 = function (n) { return (n < 10 ? '0' : '') + n; };
        return '实时行情 · 更新 ' + p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()) + ':' + p2(d.getUTCSeconds());
      }
      watch(function () {
        return ((results.value && results.value.rows) || []).map(function (r) { return r.stock_code; }).join(',');
      }, function (joined) {
        const st = _rtStore(); if (!st) return;
        const codes = joined ? joined.split(',') : [];
        if (codes.length) st.subscribe('focus', codes); else st.unsubscribe('focus');
      }, { immediate: true });
      if (typeof onUnmounted === 'function') {
        onUnmounted(function () { const st = _rtStore(); if (st) st.unsubscribe('focus'); });
      }
      // V5.4.2 (FR): 默认加载最近的一次评估 — 先解析 /api/focus/latest, 再拉数据
      onMounted(async function () {
        await resolveLatest();
        await loadAll();
      });
      // V5.4.2 (fix): SESSION_LABELS 需经 setup 暴露, 模板才能访问 (Vue 模板仅见实例绑定)
      return { curDate, session, results, history, track, trackLoading, trackNote,
               // V5.19 (F6): 双栏模式所需 (Vue 模板仅见实例绑定, 故须显式透传)
               detailSplitEnabled: state.detailSplitEnabled, stockDetail: state.stockDetail,
               loading, expanded, stockCode, stockHistory, SESSIONS, ACTION_ORDER,
               TRACK_WINDOWS, ACTION_DOT, TIER_DOT, SESSION_LABELS, displayGroups, latestNote,
               baseNote,
               sessionLabel, fmtScore, tagType, rateTagType,
               fmtRate, toggle, detailOf, loadResults, loadHistory, loadTrack,
               loadStockHistory, loadAll, poolStatus, openStockDetail, actionPct,
               rtRow, rtRowTitle };
    },
  };
})();
