// quant-calendar: ResearchPage 组件 (v3.6.0-T8 / FR-3.6.2)
// 策略研究页: 单根div, 5子页 v-if 链
// v3.17.2 (FR-3.17.2): 研究页新增「市场复盘」子页 (列表 + 详情, 全 CSS 类无内联 style)
(function () {
  const { ref, computed, watch, inject } = Vue;

  window.__quantComponents = window.__quantComponents || {};

  window.__quantComponents.ResearchPage = {
    name: 'qc-research-page',
    template: window.__quantModules.researchPage.view,
    setup() {
      const state = inject('qcState');
      // v7.19 (FR-9): 术语映射层（后端 label 优先，前端表兜底）——模板里统一走 LX.xxx()
      const LX = (window.__quantModules && window.__quantModules.researchLexicon)
        || { sid: function (k) { return k; }, status: function (k) { return k; },
             mode: function (k) { return k; }, engine: function (k) { return k; },
             factor: function (n, l) { return l || n; },
             factorWithCategory: function (n, c, l) { return (l || n) + '（' + (c || '') + '）'; } };
      const savingProfile = Vue.ref(false);
      const variantSaving = Vue.ref(false);
      // V5.2.8 (T-5.2.53): 竞态防护推广 — 页面级请求序号
      // v6.4 (FR-6.4.1): 序号改为**按加载器隔离**。旧实现全页共用一个 { n }：
      //   任一加载器递增后，其它加载器的 `seq === _seq.n` 恒不成立 →
      //   ① 加载态永不复位（研究概览永久骨架屏）；
      //   ② 已返回的数据被丢弃（同页多数据源互相踩）。
      // "最后一次请求胜出"只应作用于同一数据源，不能跨数据源。
      const _seqPool = Object.create(null);
      function seqOf(key) {
        if (!_seqPool[key]) _seqPool[key] = { n: 0 };
        return _seqPool[key];
      }

      // v6.4 (FR-6.4.1): 单次请求 15s 兜底 — 超时后强制退出加载态并给可操作提示，
      // 不让"网络半死不活"表现为"页面永远在加载"。
      const LOADER_TIMEOUT_MS = 15000;
      async function fetchJsonWithTimeout(url, opts, timeoutMs) {
        var ctrl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
        var timer = null;
        var o = Object.assign({}, opts || {});
        if (ctrl) {
          o.signal = ctrl.signal;
          timer = setTimeout(function () { try { ctrl.abort(); } catch (e) {} }, timeoutMs || LOADER_TIMEOUT_MS);
        }
        try {
          var r = await fetch(url, o);
          return await r.json();
        } finally {
          if (timer) clearTimeout(timer);
        }
      }
      function isTimeoutError(e) {
        return !!(e && (e.name === 'AbortError' || e.code === 20));
      }
      if (!state) return {};

      // V6.6.1 (PRD F-6.6.7): 策略管理子页 — 模板编辑/全新创建两态 (原 strategy-write/custom-write 合并)
      const strategyManageMode = ref(localStorage.getItem('quant_strategy_mode') === 'custom' ? 'custom' : 'template');
      // v7.28.2: 策略工作台页内双页签 — 管理(模板/全新) | 回测 (全局态, 深链/命令面板可定位)
      const workbenchTab = state.workbenchTab || ref('manage');
      // v7.28.2: 量化研究页签化 — 策略运行 / 因子研究 / 个股评分 / 参数扫描
      const qrTab = ref('run');
      function openStrategyManage(mode) {
        strategyManageMode.value = mode;
        try { localStorage.setItem('quant_strategy_mode', mode); } catch (e) {}
        workbenchTab.value = 'manage';
        state.currentSubPage.value = 'strategy-workbench';
      }

      // v7.36 (R3 / PAG-07): 本周研究重点 + 快捷入口最近使用 + 空值统一灰「—」
      const researchWeeklyFocus = computed(function () {
        const rows = (researchHistory && researchHistory.value) || [];
        if (rows.length) {
          const r = rows[0] || {};
          const raw = r.name || r.title || '';
          // 交易记录常用股票代码作标题，不适合直接进“本周重点”
          const name = raw && !/^\d{6}(\.|$)/.test(String(raw)) ? raw : '';
          if (name) return '本周研究重点：复盘「' + name + '」，并用跨策略对比检查回撤与夏普是否同步改善。';
        }
        const list = (strategies && strategies.value) || [];
        if (list.length) return '本周研究重点：完成 ' + list.length + ' 个策略的最近一次回测，补齐跨策略对比。';
        return '本周研究重点：先创建或导入一个策略，再运行首次回测。';
      });
      function isRecentEntry(sub) {
        try { return localStorage.getItem('quant_last_subpage') === sub; } catch (e) { return false; }
      }
      // v7.54 (FR-754-U02): 页面级 researchEmptyText 文案覆盖已删除；
      // v7.36 (R3 / PAG-07): 表格空值格式化统一复用 state-copy.emptyText（灰「—」，非文案覆盖）。
      const emptyText = (window.__quantModules && window.__quantModules.stateCopy && window.__quantModules.stateCopy.emptyText)
        || function (v) { return (v === null || v === undefined || v === '') ? '—' : v; };

      // ===== 策略管理 (v3.19 策略研究 P0) =====
      const strategies = ref([]);
      const strategiesLoading = ref(false);
      const strategiesError = ref(false);
      // v7.54 (FR-754-U02): strategiesErrorText 标题覆盖已删除, 错误标题统一走 t('common.errorTitle')（与 state-copy 同文案别名）。
      // v7.51 (U-104): 15s 超时需在诊断条上与普通失败可区分；只承载 detail，不改可见标题。
      const strategiesErrorDetail = ref('');
      const strategiesWarn = ref('');        // V6.9.4 (F6.2): 数据文件缺失提示条
      const activeStrategyId = ref('');
      const paramValues = ref({});
      const strategyRunning = ref(false);
      const runAsOf = ref('');  // v3.21: 手工运行评估日(可选, 默认最近交易日)
      const ptradeCode = ref('');
      const strategyRuns = ref([]);
      const profiles = ref([]);           // v3.21 (P0-3): 已存参数方案
      const profileSelect = ref('');
      const profileName = ref('');
      const govEnabled = ref(true);        // v3.21 (P0-6): 纳管状态
      const govShowCalendar = ref(true);    // V4.0 M3: 完全体闭环 — 引擎持仓是否进日历展示
      const govSchedule = ref('20:00');
      const govUniverse = ref('default');  // v3.21: default=内置池 | all=全市场5530
      const govRunning = ref(false);
      const lastHoldings = ref('');
      const activeStrategy = computed(function () {
        return strategies.value.find(function (s) { return s.id === activeStrategyId.value; }) || null;
      });

      async function withAuth(url, opts) {
        opts = opts || {};
        opts.headers = Object.assign({}, opts.headers || {});
        const token = localStorage.getItem('quant_token') || '';
        if (token) opts.headers['Authorization'] = 'Bearer ' + token;
        return fetch(url, opts);
      }

      async function loadStrategies() {
        const _s = seqOf('strategies');
        const seq = ++_s.n;
        strategiesLoading.value = true;
        strategiesError.value = false;
        strategiesErrorDetail.value = '';
        strategiesWarn.value = '';
        try {
          const res = await fetchJsonWithTimeout('/api/strategies', { headers: _authHeaders() });

          // v6.4: 数据写入仍受"本加载器最新请求"保护
          if (seq !== _s.n) return;
          // V6.9.4 (F6.2): 兼容 { strategies, warn } 结构; 非数组/非策略列表响应视为错误并给出可诊断文案
          let list = null;
          if (Array.isArray(res)) {
            list = res;
          } else if (res && Array.isArray(res.strategies)) {
            list = res.strategies;
            if (res.warn) strategiesWarn.value = String(res.warn);
          } else {
            strategiesError.value = true;
            strategiesErrorDetail.value = (res && res.detail) ? String(res.detail) : '策略列表加载失败（接口返回异常）';
          }
          if (list !== null) {
            strategies.value = list;
            if (strategies.value.length && !activeStrategyId.value) {
              activeStrategyId.value = strategies.value[0].id;
              onStrategyChange();
            }
          }
        } catch (e) {
          if (seq !== _s.n) return;
          console.error('[research] 策略列表加载失败:', e);
          strategiesError.value = true;
          // 请求超时与普通失败分开提示（沿用 error-map 的 9 类口径：timeout.title = 请求超时）
          strategiesErrorDetail.value = isTimeoutError(e)
            ? '请求超时（15s），请检查后端服务后重试'
            : ('策略列表加载失败: ' + ((e && e.message) || '网络错误'));
        } finally {
          // v6.4: 加载态复位**无条件**执行 —— 不能再挂在"序号仍最新"上
          strategiesLoading.value = false;
        }
      }

      function onStrategyChange() {
        const st = activeStrategy.value;
        if (!st) return;
        paramValues.value = {};
        st.schema.forEach(function (f) { paramValues.value[f.key] = f.default; });
        ptradeCode.value = '';
        loadRuns();
        loadProfiles();
        loadGov();
      }

      // ─── v3.21 (P0-3): 参数方案 CRUD ───
      async function loadProfiles() {
        if (!activeStrategyId.value) { profiles.value = []; return; }
        try {
          const res = await withAuth('/api/strategies/' + activeStrategyId.value + '/profiles')
            .then(function (r) { return r.json(); });
          profiles.value = (res && res.data && res.data.profiles) || [];
          profileSelect.value = '';
        } catch (e) {
          console.error('[research] 方案列表加载失败:', e);
          profiles.value = [];
        }
      }

      async function saveProfile() {
        savingProfile.value = true;
        const name = (profileName.value || '').trim();
        if (!name) { window._core && window._core.showToast('请输入方案名称'); return; }
        try {
          const res = await withAuth('/api/strategies/' + activeStrategyId.value + '/profiles', {
            method: 'POST',
            body: JSON.stringify({ name: name, params: paramValues.value }),
          }).then(function (r) { return r.json(); });
          if (res && res.detail) { window._core && window._core.showToast(String(res.detail)); return; }
          profileName.value = '';
          await loadProfiles();
          window._core && window._core.showToast('方案已保存');
        } catch (e) {
          console.error('[research] 方案保存失败:', e);
          window._core && window._core.showToast('方案保存失败');
        }
      }

      function applyProfile() {
        const p = profiles.value.find(function (x) { return x.id === profileSelect.value; });
        if (!p) return;
        Object.keys(p.params || {}).forEach(function (k) { paramValues.value[k] = p.params[k]; });
        window._core && window._core.showToast('已应用方案: ' + p.name);
      }

      async function deleteProfile() {
        if (!profileSelect.value) return;
        try {
          await withAuth('/api/strategies/' + activeStrategyId.value + '/profiles/' + profileSelect.value, {
            method: 'DELETE',
          }).then(function (r) { return r.json(); });
          await loadProfiles();
          window._core && window._core.showToast('方案已删除');
        } catch (e) {
          console.error('[research] 方案删除失败:', e);
        }
      }

      // ─── v3.21 (P0-6): 策略纳管 ───
      async function loadGov() {
        try {
          const res = await withAuth('/api/strategies/governance').then(function (r) { return r.json(); });
          const s = (res && res.data && res.data.strategies) || {};
          const cur = s[activeStrategyId.value] || {};
          govEnabled.value = cur.enabled !== false;
          govSchedule.value = cur.schedule || '20:00';
          govUniverse.value = cur.universe === 'all' ? 'all' : 'default';
          govShowCalendar.value = cur.show_in_calendar !== false;
          lastHoldings.value = cur.last_holdings || '';
        } catch (e) {
          console.error('[research] 纳管状态加载失败:', e);
        }
      }

      async function updateGov() {
        try {
          await withAuth('/api/strategies/governance', {
            method: 'PUT',
            body: JSON.stringify({
              strategies: (function () {
                const o = {};
                o[activeStrategyId.value] = { enabled: govEnabled.value, schedule: govSchedule.value, universe: govUniverse.value, show_in_calendar: govShowCalendar.value };
                return o;
              })(),
            }),
          }).then(function (r) { return r.json(); });
          window._core && window._core.showToast('纳管设置已更新');
        } catch (e) {
          console.error('[research] 纳管更新失败:', e);
        }
      }

      async function runOnceActive() {
        if (!activeStrategyId.value) return;
        govRunning.value = true;
        try {
          const res = await withAuth('/api/strategies/' + activeStrategyId.value + '/run-once', {
            method: 'POST',
            body: JSON.stringify({ as_of: runAsOf.value || undefined }),
          }).then(function (r) { return r.json(); });
          if (res && res.detail) { window._core && window._core.showToast(String(res.detail)); return; }
          window._core && window._core.showToast('持仓已生成');
          await loadGov();
        } catch (e) {
          console.error('[research] run-once 失败:', e);
          window._core && window._core.showToast('持仓生成失败');
        } finally {
          govRunning.value = false;
        }
      }

      function openLastHoldings() {
        if (!lastHoldings.value) return;
        window.open(lastHoldings.value.replace(/\./g, '/').replace(/^\/?home\/evergreen\/dsh-workspace\/quant-calendar-ops\//, '/api/static/'), '_blank');
      }

      function cloneStrategy() {
        const st = activeStrategy.value;
        if (!st) return;
        const name = (profileName.value || '').trim() || (st.name + '-副本');
        saveProfileAs(name, Object.assign({}, paramValues.value));
        window._core && window._core.showToast('已复制为副本方案: ' + name);
      }

      async function saveProfileAs(name, params) {
        try {
          await withAuth('/api/strategies/' + activeStrategyId.value + '/profiles', {
            method: 'POST',
            body: JSON.stringify({ name: name, params: params }),
          }).then(function (r) { return r.json(); });
          await loadProfiles();
        } catch (e) {
          console.error('[research] 副本保存失败:', e);
        }
      }

      async function loadRuns() {
        const _s = seqOf('runs');
        const seq = ++_s.n;
        if (!activeStrategyId.value) return;
        try {
          const res = await fetchJsonWithTimeout('/api/strategies/' + activeStrategyId.value + '/runs?limit=5',
            { headers: _authHeaders() });
          if (seq !== _s.n) return;
          strategyRuns.value = Array.isArray(res) ? res : [];
        } catch (e) {
          if (seq !== _s.n) return;
          console.error('[research] 运行记录加载失败:', e);
          strategyRuns.value = [];
        }
      }

      // v7.14 (FR-7): 手工运行异步化 — 后端立即返回 running, 前端轮询至终态
      const RUN_POLL_INTERVAL_MS = 2000;
      const RUN_POLL_MAX_MS = 120000;
      async function _pollRunUntilDone(sid, rid) {
        const startedAt = Date.now();
        while (Date.now() - startedAt < RUN_POLL_MAX_MS) {
          await new Promise(function (r) { setTimeout(r, RUN_POLL_INTERVAL_MS); });
          try {
            const res = await withAuth('/api/strategies/' + sid + '/runs/' + rid)
              .then(function (r) { return r.json(); });
            if (res && res.status && res.status !== 'running') return res;
          } catch (e) { /* 单次轮询失败不中断, 下轮重试 */ }
        }
        return { status: 'timeout', detail: '运行超时(120s), 请稍后在运行记录中查看结果' };
      }

      // v7.15 (FR-1): 最近一次成功运行的选股代码列表(评分卡预填数据源)
      const lastRunSymbols = ref([]);

      async function runActiveStrategy() {
        if (!activeStrategyId.value) return;
        strategyRunning.value = true;
        try {
          const res = await withAuth('/api/strategies/' + activeStrategyId.value + '/run', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ params: paramValues.value, as_of: runAsOf.value || undefined }),
          }).then(function (r) { return r.json(); });
          if (res && res.detail) {
            ElementPlus.ElMessage.error(state.t('msg.runFailed', { msg: res.detail }));
          } else if (res && res.status === 'running' && res.id) {
            ElementPlus.ElMessage.info('策略运行已启动, 请稍候…');
            const fin = await _pollRunUntilDone(activeStrategyId.value, res.id);
            if (fin.status === 'success') {
              lastRunSymbols.value = ((fin.summary && fin.summary.symbols) || []);  // v7.15 (FR-1)
              ElementPlus.ElMessage.success(state.t('msg.runDone', {
                n: ((fin.summary && fin.summary.symbols && fin.summary.symbols.length) || 0),
              }));
            } else if (fin.status === 'timeout') {
              ElementPlus.ElMessage.warning(fin.detail);
            } else {
              ElementPlus.ElMessage.error(state.t('msg.runFailed', { msg: fin.error || fin.detail || '运行失败' }));
            }
            loadRuns();
          } else if (res && res.status === 'success') {
            loadRuns();
          } else {
            ElementPlus.ElMessage.error(state.t('msg.runFailed', { msg: JSON.stringify(res) }));
          }
        } catch (e) {
          console.error('[research] 策略运行失败:', e);
          ElementPlus.ElMessage.error(state.t('msg.runFailed', { msg: e.message }));
        } finally {
          strategyRunning.value = false;
        }
      }

      // v7.14 (FR-7): 运行记录展开选股明细
      const expandedRunId = ref('');
      function toggleRunDetail(rid) {
        expandedRunId.value = expandedRunId.value === rid ? '' : rid;
      }

      async function exportActivePtradeCode() {
        if (!activeStrategyId.value) return;
        try {
          const qs = Object.keys(paramValues.value).map(function (k) {
            return encodeURIComponent(k) + '=' + encodeURIComponent(paramValues.value[k]);
          }).join('&');
          const res = await withAuth('/api/strategies/' + activeStrategyId.value + '/ptrade-code?' + qs)
            .then(function (r) { return r.json(); });
          if (res && res.code) {
            ptradeCode.value = res.code;
          } else {
            ElementPlus.ElMessage.error(state.t('msg.exportFailed', { msg: res.detail || JSON.stringify(res) }));
          }
        } catch (e) {
          console.error('[research] PTrade 导出失败:', e);
          ElementPlus.ElMessage.error(state.t('msg.exportFailed', { msg: e.message }));
        }
      }

      function copyPtradeCode() {
        if (!ptradeCode.value) return;
        const ta = document.createElement('textarea');
        ta.value = ptradeCode.value;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); } catch (e) { /* noop */ }
        document.body.removeChild(ta);
      }

      // ===== 6.3.0 (T-6.3.0.6): 逻辑域装配 — 取数/状态下沉 components/research/ =====
      // 片段以 create(ctx) 工厂装配（片段须先于本文件加载，见 src/main.js）
      const __marketReview = window.__quantModules.researchPage.marketReview.create({
        ref, seqOf: seqOf, authHeaders: _authHeaders,
      });
      const { marketReviews, marketReviewLoading, marketReviewError, selectedReviewDate, marketReviewDetail, marketReviewDetailLoading } = __marketReview;
      const { marketReviewDetailError, loadMarketReviews, openMarketReview, toggleMarketReviewDate, backToMarketReviewList, loadMarketReviewDetail } = __marketReview;
      const { marketReviewChgClass, marketReviewChgText, marketReviewSrcEntries, fmtPct, fmtEmotion } = __marketReview;
      const __factor = window.__quantModules.researchPage.factor.create({
        ref, seqOf: seqOf, withAuth, authHeaders: _authHeaders, activeStrategyId, paramValues,
        activeStrategy: activeStrategy, lastRunSymbols,  // v7.15 (FR-1) 评分预填数据源
      });
      const { factorKey, factorIcLoading, factorLayerLoading, factorIcReport, factorLayerResult, factorOptions } = __factor;
      const { runFactorIc, runFactorLayer, factorDetail, factorDetailLoading, runFactorDetail, sweepGrid } = __factor;
      const { sweepResult, sweepMessage, sweepLoading, sweepStability, runSweep } = __factor;
      // v7.14: 时间窗口 / 降级透明 / 分组下拉 / 扫描模板
      const { factorRange, factorIcDegraded, factorLayerDegraded, factorDetailDegraded, sweepDegraded } = __factor;
      const { factorGroupedOptions, applySweepTemplate } = __factor;
      const { renderFactorIcChart, renderFactorLayerChart } = __factor;  // v7.28.2: 页签切回重绘
      // v7.12 (FR-7.4-4): 个股评分卡
      const { scoreCode, scoreDims, scoreConfigDims, scoreWeights, scoreVeto, scoreVetoReason } = __factor;
      const { scoreAutoLoading, scoreAutoMsg, prefillFromRun, autoEstimateDims } = __factor;  // v7.15 (FR-1)
      const { scoreLoading, scoreError, scoreResult, scoreTopN, scoreDimLabel, scoreDimRows } = __factor;
      const { scoreRadarAxes, scoreRadarPolygon, loadScoreConfig, runScore, exportScore, factorSelectOptions } = __factor;
      const __history = window.__quantModules.researchPage.history.create({
        seqOf: seqOf, state, workbenchTab,
      });
      const { researchHistory, researchHistoryLoading, researchHistoryError, researchHistoryType, researchHistorySelected, researchDetailId } = __history;
      const { researchCompareRows, researchCompareLoading, researchExportLoading, researchTypeLabel, researchSubjectLabel, goShortterm, openResearchHistory } = __history;
      const { loadResearchHistory, exportResearchHistory, toggleResearchSelect, toggleResearchDetail, runResearchCompare, deleteResearchHistory } = __history;
      // v7.37 (R4 / R4-14): 研究记录分页
      const { researchHistoryPage, researchHistoryPaged, researchHistoryPageCount, setResearchHistoryPage } = __history;
      const { overviewCompareRows, overviewCompareLoading, loadOverviewCompare, goBacktestFor,  // v7.15 (FR-7)
        // v7.19 (T3.2): 策略工作台
        strategyOverview, strategyOverviewLoading, strategyOverviewError, strategyOverviewDegraded,
        overviewKeyword, overviewSortKey, overviewOnlyEnabled, strategyCardRows,
        loadStrategyOverview, strategyStatusText, openStrategyManageFor } = __history;

      watch(
        function () {
          return state.currentPage.value + '/' + state.currentSubPage.value;
        },
        function (key) {
          // V4.9 (P2): 进入研究概览时加载各子页数据
          if (key === 'research/research-overview') {
            loadStrategies();
            loadMarketReviews();
            loadVariants();
            loadCustoms();
            // v7.14 (FR-5): 研究历史计数真实化 — 概览进入即加载
            loadResearchHistory();
            loadOverviewCompare();  // v7.15 (FR-7): 跨策略对比
          }
          // v7.14.1: 进入研究历史页时加载实验列表 (此前漏注册 watch 分支 → 页面恒 0 条)
          if (key === 'research/research-history') {
            loadResearchHistory();
          }
          // v7.28.2: 策略工作台（管理 | 回测）进入即拉聚合数据；回测页签还需注册表下拉
          if (key === 'research/strategy-workbench') {
            loadStrategyOverview();
            if (state.loadBacktestStrategies) state.loadBacktestStrategies();
            // v7.29: 进入即按「结束=昨天」重算区间 (跨天刷新, 手改日期点月份档可覆盖)
            if (state.refreshBacktestRange) state.refreshBacktestRange();
          }
          // 进入「市场复盘」且未停留在详情时加载列表 (V5.2.3: 移入短线复盘后 key=shortterm/market-review)
          if ((key === 'research/market-review' || key === 'shortterm/market-review') && !selectedReviewDate.value) {
            loadMarketReviews();
          }
          // v3.19: 进入「量化研究」时加载策略列表
          if (key === 'research/quant-research') {
            loadStrategies();
            // v7.12 (FR-7.4-4): 评分卡维度/权重与后端同源
            loadScoreConfig();
          }
          // V4.9 (P3): 进入回测历史时加载列表
          if (key === 'research/backtest-history') {
            loadBtHistory();
          }
        },
        { immediate: true }
      );

      // v7.28.2: 量化研究页签切回「因子研究」时重绘图表 (v-if 会卸载图表 DOM)
      watch(qrTab, function (tab) {
        if (tab !== 'factor') return;
        Vue.nextTick(function () { renderFactorIcChart(); renderFactorLayerChart(); });
      });

      // ===== v3.22 (I3A): 策略微调向导 — variant 复制 / SelectionSpec / AI 交易码 =====
      const variants = ref([]);
      const variantSelected = ref(null);
      const variantSpec = ref(null);
      const specFields = ref(null);
      const aiCode = ref("");
      const aiCodeLoading = ref(false);
      const variantBusy = ref(false);
      const variantMsg = ref("");
      const specIndustryText = ref("");
      const specCapText = ref("");

      function _authHeaders() {
        const t = localStorage.getItem("quant_token") || "";
        return t ? { "Authorization": "Bearer " + t, "Content-Type": "application/json" } : { "Content-Type": "application/json" };
      }

      async function loadVariants() {
        const _s = seqOf('variants');
        const seq = ++_s.n;
        try {
          const res = await fetchJsonWithTimeout("/api/strategies/variants", { headers: _authHeaders() });
          if (seq !== _s.n) return;
          variants.value = (res && res.data && res.data.variants) || [];
        } catch (e) {
          if (seq !== _s.n) return;
          console.error("[i3a] 加载 variants 失败:", e);
          variants.value = [];
        }
      }

      async function cloneNewStrategy() {
        if (!activeStrategyId.value) { variantMsg.value = "请先在量化研究选择母本策略"; return; }
        variantBusy.value = true; variantMsg.value = "";
        try {
          const res = await fetch("/api/strategies/" + activeStrategyId.value + "/clone", {
            method: "POST", headers: _authHeaders(),
            body: JSON.stringify({ name: (profileName.value || "").trim() || undefined, params: Object.assign({}, paramValues.value) })
          }).then(function (r) { return r.json(); });
          if (res && res.detail) { variantMsg.value = String(res.detail); return; }
          const d = res && res.data;
          if (d && d.sid) {
            variantSelected.value = d.sid;
            variantMsg.value = "已复制为新策略: " + d.name;
            await loadVariants();
            await loadVariantSpec(d.sid);
          }
        } catch (e) { console.error("[i3a] 复制失败:", e); variantMsg.value = "复制失败: " + e.message; }
        finally { variantBusy.value = false; }
      }

      async function selectVariant(sid) {
        variantSelected.value = sid;
        variantMsg.value = "";
        aiCode.value = "";
        await loadVariantSpec(sid);
      }

      async function loadVariantSpec(sid) {
        try {
          const res = await fetch("/api/strategies/" + sid + "/selection-spec", { headers: _authHeaders() }).then(function (r) { return r.json(); });
          if (res && res.data && res.data.spec) {
            variantSpec.value = Object.assign({}, res.data.spec);
            specFields.value = res.data.fields;
            specIndustryText.value = (res.data.spec.industry_scope || []).join(",");
            specCapText.value = (res.data.spec.market_cap_range || []).join(",");
          }
        } catch (e) { console.error("[i3a] 加载 spec 失败:", e); }
      }

      async function saveVariantSpec() {
        variantSaving.value = true;
        if (!variantSelected.value || !variantSpec.value) return;
        try {
          variantSpec.value.industry_scope = specIndustryText.value ? specIndustryText.value.split(/[,，]/).map(function(s){ return s.trim(); }).filter(Boolean) : [];
          variantSpec.value.market_cap_range = specCapText.value ? specCapText.value.split(/[,，]/).map(Number).filter(function(n){ return !isNaN(n); }) : [];
          const res = await fetch("/api/strategies/" + variantSelected.value + "/selection-spec", {
            method: "PUT", headers: _authHeaders(),
                        body: JSON.stringify({ spec: variantSpec.value })
          }).then(function (r) { return r.json(); });
          if (res && res.data && res.data.spec) { variantSpec.value = res.data.spec; variantMsg.value = "SelectionSpec 已保存"; }
        } catch (e) { console.error("[i3a] 保存 spec 失败:", e); variantMsg.value = "保存失败"; }
      }

      async function runVariantOnce() {
        if (!variantSelected.value) { variantMsg.value = "请先选择/创建微调策略"; return; }
        variantBusy.value = true; variantMsg.value = "";
        try {
          const res = await fetch("/api/strategies/" + variantSelected.value + "/run-once", {
            method: "POST", headers: _authHeaders(), body: "{}"
          }).then(function (r) { return r.json(); });
          variantMsg.value = (res && res.detail) ? String(res.detail) : ("持仓已生成: " + ((res && res.data && res.data.symbols) || 0) + " 只");
        } catch (e) { console.error("[i3a] run-once 失败:", e); variantMsg.value = "生成持仓失败"; }
        finally { variantBusy.value = false; }
      }

      async function genVariantAiCode() {
        if (!variantSelected.value) { variantMsg.value = "请先选择/创建微调策略"; return; }
        if (!variantSpec.value) await loadVariantSpec(variantSelected.value);
        aiCodeLoading.value = true; variantMsg.value = "";
        try {
          const res = await fetch("/api/strategies/" + variantSelected.value + "/ai-trade-code", {
            method: "POST", headers: _authHeaders(),
            body: JSON.stringify({ spec: variantSpec.value })
          }).then(function (r) { return r.json(); });
          if (res && res.detail) { variantMsg.value = String(res.detail); return; }
          if (res && res.data) {
            aiCode.value = res.data.code || "";
            if (res.data.api_errors && res.data.api_errors.length) {
              variantMsg.value = "生成成功(含 API 校验告警 " + res.data.api_errors.length + " 条)";
            } else { variantMsg.value = "AI 交易码已生成, 已通过矩阵内校验"; }
          }
        } catch (e) { console.error("[i3a] AI 交易码失败:", e); variantMsg.value = "AI 生成失败: " + e.message; }
        finally { aiCodeLoading.value = false; }
      }

      function copyVariantCode() {
        if (!aiCode.value) return;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(aiCode.value).then(function () { variantMsg.value = "代码已复制"; });
        } else {
          const ta = document.createElement("textarea"); ta.value = aiCode.value; document.body.appendChild(ta); ta.select();
          document.execCommand("copy"); document.body.removeChild(ta); variantMsg.value = "代码已复制";
        }
      }

      // ===== v3.22 (I3B): 全新 PTrade 策略 (AI 代写 + 本地回测 + AI 优化) =====
      const customName = ref("");
      const customPrompt = ref("");
      const customs = ref([]);
      const customSelected = ref("");
      const customCode = ref("");
      const customMsg = ref("");
      const customBtResult = ref(null);
      const customGenLoading = ref(false);
      const customBtLoading = ref(false);
      const customOptLoading = ref(false);

      function _customAuthHeaders() {
        const t = localStorage.getItem("quant_token") || "";
        return t ? { "Authorization": "Bearer " + t, "Content-Type": "application/json" } : { "Content-Type": "application/json" };
      }

      async function loadCustoms() {
        const _s = seqOf('customs');
        const seq = ++_s.n;
        try {
          const res = await fetchJsonWithTimeout("/api/strategies/custom", { headers: _customAuthHeaders() });
          if (seq !== _s.n) return;
          customs.value = (res && res.data && res.data.customs) || [];
        } catch (e) {
          if (seq !== _s.n) return;
          console.error("[i3b] 加载自定义策略失败:", e);
          customs.value = [];
        }
      }

      async function genCustomCode() {
        if (!customPrompt.value.trim()) { customMsg.value = "请描述策略思路"; return; }
        customGenLoading.value = true; customMsg.value = "";
        try {
          const res = await fetch("/api/strategies/custom", {
            method: "POST", headers: _customAuthHeaders(),
            body: JSON.stringify({ name: customName.value.trim() || "自定义策略", prompt: customPrompt.value })
          }).then(function (r) { return r.json(); });
          if (res && res.detail) { customMsg.value = String(res.detail); return; }
          if (res && res.data) {
            customCode.value = res.data.code || "";
            customMsg.value = "AI 代写成功: " + res.data.sid + (res.data.api_errors && res.data.api_errors.length ? " (API 告警 " + res.data.api_errors.length + " 条)" : " (校验通过)");
            await loadCustoms();
          }
        } catch (e) { console.error("[i3b] AI 代写失败:", e); customMsg.value = "AI 代写失败: " + e.message; }
        finally { customGenLoading.value = false; }
      }

      async function loadCustomCode() {
        if (!customSelected.value) return;
        try {
          const res = await fetch("/api/strategies/custom/" + customSelected.value + "/code", { headers: _customAuthHeaders() }).then(function (r) { return r.json(); });
          if (res && res.data) { customCode.value = res.data.code || ""; customMsg.value = ""; }
        } catch (e) { console.error("[i3b] 读取代码失败:", e); }
      }

      async function runCustomBacktest() {
        if (!customSelected.value) { customMsg.value = "请先选择自定义策略"; return; }
        const rj = window.__quantModules && window.__quantModules.researchJobs;
        if (!rj) { customMsg.value = "任务客户端未加载, 请刷新页面"; return; }
        customBtLoading.value = true; customMsg.value = "";
        try {
          // v7.29: 自定义策略回测改走异步任务 (独立子进程), 不再同步阻塞页面
          const res = await rj.run('custom_backtest', { sid: customSelected.value, body: {} },
            function (p, msg) { customMsg.value = msg || ('回测中 ' + p + '%'); });
          if (res && res.data) { customBtResult.value = res.data; customMsg.value = "回测完成"; }
          else { customMsg.value = (res && res.detail) || "回测失败"; }
        } catch (e) {
          console.error("[i3b] 回测失败:", e);
          customMsg.value = e.cancelled ? "已取消" : ("回测失败: " + e.message);
        }
        finally { customBtLoading.value = false; }
      }

      async function runCustomOptimize() {
        if (!customSelected.value) { customMsg.value = "请先选择自定义策略"; return; }
        customOptLoading.value = true; customMsg.value = "";
        try {
          const res = await fetch("/api/strategies/custom/" + customSelected.value + "/ai-optimize", {
            method: "POST", headers: _customAuthHeaders(),
            body: JSON.stringify({ backtest: customBtResult.value })
          }).then(function (r) { return r.json(); });
          if (res && res.detail) { customMsg.value = String(res.detail); return; }
          if (res && res.data) { customCode.value = res.data.code || ""; customMsg.value = "AI 优化完成" + (res.data.api_errors && res.data.api_errors.length ? " (API 告警 " + res.data.api_errors.length + " 条)" : " (校验通过)"); }
        } catch (e) { console.error("[i3b] AI 优化失败:", e); customMsg.value = "AI 优化失败: " + e.message; }
        finally { customOptLoading.value = false; }
      }

      function copyCustomCode() {
        if (!customCode.value) return;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(customCode.value).then(function () { customMsg.value = "代码已复制"; });
        } else {
          const ta = document.createElement("textarea"); ta.value = customCode.value; document.body.appendChild(ta); ta.select();
          document.execCommand("copy"); document.body.removeChild(ta); customMsg.value = "代码已复制";
        }
      }

      // ─── V4.9 (P3): 回测历史 ───
      const btHistory = Vue.ref([]);
      const btHistoryLoading = Vue.ref(false);
      const btHistoryError = Vue.ref(false);
      const btHistoryDays = Vue.ref(30);
      const btHistorySelected = Vue.ref([]);
      const btAllSelected = Vue.ref(false);

      function _btHeaders() {
        const core = (window.__quantModules && window.__quantModules.core) || {};
        return (typeof core.authHeaders === 'function') ? core.authHeaders() : {};
      }

      function _ep() { return window.ElementPlus || {}; }

      async function _confirmDelete(message) {
        if (!_ep().ElMessageBox) return false;
        try {
          await _ep().ElMessageBox.confirm(message, '确认删除', { type: 'warning' });
          return true;
        } catch (e) { return false; }
      }

      function _notifyError(message) {
        if (_ep().ElMessage && _ep().ElMessage.error) _ep().ElMessage.error(message);
      }

      function toggleBtSelectAll(val) {
        const ids = val
          ? btHistory.value.filter(function (r) { return r.id && !r.legacy; }).map(function (r) { return r.id; })
          : [];
        btHistorySelected.value = ids;
      }

      async function deleteBtHistory(row) {
        if (!row || !row.id || row.legacy) return;
        if (!(await _confirmDelete('确定删除该条回测结果？删除后不可恢复。'))) return;
        try {
          const res = await fetchJsonWithTimeout('/api/strategies/research-history/' + encodeURIComponent(row.id), {
            method: 'DELETE', headers: _btHeaders(),
          });
          if (!res || !res.deleted) throw new Error((res && res.detail) || '删除失败');
          await loadBtHistory();
          if (typeof loadResearchHistory === 'function') await loadResearchHistory();
        } catch (e) {
          console.error('[backtest] 删除失败:', e);
          _notifyError('删除失败: ' + e.message);
        }
      }

      async function batchDeleteBtHistory() {
        const ids = (btHistorySelected.value || []).slice(0, 50);
        if (!ids.length) return;
        if (!(await _confirmDelete('确定删除选中的 ' + ids.length + ' 条回测结果？删除后不可恢复。'))) return;
        try {
          const res = await fetchJsonWithTimeout('/api/strategies/research-history/batch-delete', {
            method: 'POST', headers: _btHeaders(), body: JSON.stringify({ ids: ids }),
          });
          if (!res) throw new Error('删除失败');
          btHistorySelected.value = [];
          btAllSelected.value = false;
          await loadBtHistory();
          if (typeof loadResearchHistory === 'function') await loadResearchHistory();
        } catch (e) {
          console.error('[backtest] 批量删除失败:', e);
          _notifyError('批量删除失败: ' + e.message);
        }
      }

      async function loadBtHistory() {
        const _s = seqOf('btHistory');
        const seq = ++_s.n;
        btHistoryLoading.value = true;
        btHistoryError.value = false;
        try {
          const core = (window.__quantModules && window.__quantModules.core) || {};
          const headers = (typeof core.authHeaders === 'function') ? core.authHeaders() : {};
          const res = await fetchJsonWithTimeout('/api/backtest/history?days=' + btHistoryDays.value, { headers });
          if (seq !== _s.n) return;
          btHistory.value = (res && res.data) || [];
        } catch (e) {
          if (seq !== _s.n) return;
          console.error('[backtest] 回测历史加载失败:', e);
          btHistoryError.value = true;
        } finally {
          // v6.4: 无条件复位
          btHistoryLoading.value = false;
        }
      }

      // 6.3.1 (T-6.3.1.3): 回测子页四态 — backtestError 下沉至 app-logic workspace.runBacktest 真实置位,
      // 经 qcState 展开, 本页直接引用; @click/@retry 指向同一 loader (runBacktest)

      return {
        ...state,
        strategyManageMode, openStrategyManage,
        researchWeeklyFocus, isRecentEntry, emptyText,
        workbenchTab, qrTab,
        btHistory, btHistoryLoading, btHistoryError, btHistoryDays, loadBtHistory,
        btHistorySelected, btAllSelected, toggleBtSelectAll, deleteBtHistory, batchDeleteBtHistory,
        // 5.1.0 (T-5.1.4): 研究历史
        researchHistory, researchHistoryLoading, researchHistoryError, researchHistoryType,
        researchHistorySelected, researchDetailId, researchCompareRows, researchCompareLoading,
        researchHistoryPage, researchHistoryPaged, researchHistoryPageCount, setResearchHistoryPage,
        researchTypeLabel, researchSubjectLabel, goShortterm, openResearchHistory, loadResearchHistory, researchExportLoading, exportResearchHistory,
        toggleResearchSelect, toggleResearchDetail, runResearchCompare, deleteResearchHistory,
        marketReviews, marketReviewLoading, marketReviewError,
        selectedReviewDate, marketReviewDetail, marketReviewDetailLoading, marketReviewDetailError,
        loadMarketReviews, openMarketReview, toggleMarketReviewDate, backToMarketReviewList, loadMarketReviewDetail,
        marketReviewChgClass, marketReviewChgText, marketReviewSrcEntries,
        fmtPct, fmtEmotion,
        strategies, strategiesLoading, strategiesError, strategiesErrorDetail, strategiesWarn,
        activeStrategyId, activeStrategy, paramValues,
        strategyRunning, ptradeCode, strategyRuns,
        savingProfile, variantSaving,
        loadStrategies, onStrategyChange, runActiveStrategy,
        exportActivePtradeCode, copyPtradeCode,
        profiles, profileSelect, profileName,
        loadProfiles, saveProfile, applyProfile, deleteProfile,
        govEnabled, govSchedule, govUniverse, govRunning, lastHoldings,
        LX,
        loadGov, updateGov, runOnceActive, openLastHoldings, cloneStrategy,
        govShowCalendar,
        factorKey, factorIcLoading, factorLayerLoading,
        factorIcReport, factorLayerResult, factorOptions,
        runFactorIc, runFactorLayer,
        factorDetail, factorDetailLoading, runFactorDetail,
        variants, variantSelected, variantSpec, specFields, aiCode, aiCodeLoading, variantBusy, variantMsg,
        loadVariants, cloneNewStrategy, selectVariant, loadVariantSpec, saveVariantSpec, runVariantOnce, genVariantAiCode, copyVariantCode,
        customName, customPrompt, customs, customSelected, customCode, customMsg, customBtResult,
        customGenLoading, customBtLoading, customOptLoading,
        loadCustoms, genCustomCode, loadCustomCode, runCustomBacktest, runCustomOptimize, copyCustomCode,
        // V4.0 M2-1 参数扫描 (修复未进 return 的绑定缺口) + V5.0.2 T-5.0.24 稳定性
        sweepGrid, sweepResult, sweepMessage, sweepLoading, sweepStability, runSweep,
        // v7.14: 时间窗口 / 降级透明 / 分组下拉 / 扫描模板 / 锚点 / 运行明细
        factorRange, factorIcDegraded, factorLayerDegraded, factorDetailDegraded, sweepDegraded,
        factorGroupedOptions, applySweepTemplate,
        expandedRunId, toggleRunDetail,
        // v7.12 (FR-7.4-4): 个股评分卡 — 五维雷达 / 总分 / 否决 / 导出
        scoreCode, scoreDims, scoreConfigDims, scoreWeights, scoreVeto, scoreVetoReason,
        scoreLoading, scoreError, scoreResult, scoreTopN,
        scoreDimLabel, scoreDimRows, scoreRadarAxes, scoreRadarPolygon,
        loadScoreConfig, runScore, exportScore, factorSelectOptions,
        // v7.15 (FR-1): 评分预填
        lastRunSymbols, scoreAutoLoading, scoreAutoMsg, prefillFromRun, autoEstimateDims,
        // v7.15 (FR-7): 总览跨策略对比
        overviewCompareRows, overviewCompareLoading, loadOverviewCompare, goBacktestFor,
        // v7.19 (T3.2): 策略工作台
        strategyOverview, strategyOverviewLoading, strategyOverviewError, strategyOverviewDegraded,
        overviewKeyword, overviewSortKey, overviewOnlyEnabled, strategyCardRows,
        loadStrategyOverview, strategyStatusText, openStrategyManageFor,
      };
    },
  };
})();
