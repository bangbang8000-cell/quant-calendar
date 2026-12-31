// quant-calendar: App 逻辑层 — 行情/指数详情/评分动画/触摸手势域 (FR-3.17.11.1 拆分自 app-logic.js)
// 经 window.__quantAppLogic.market.create(ctx) 装配, 由 app-logic.js 解构注入 qcState
// ctx 依赖: currentKlinePeriod/loadIndexKline/rememberDialogTrigger/menus
//           currentPage/currentSubPage/stockDetail/selectedDate
(function () {
  window.__quantAppLogic = window.__quantAppLogic || {};
  window.__quantAppLogic.market = {
    create: function (ctx) {
      const { nextTick } = Vue;
      const { currentKlinePeriod, loadIndexKline, rememberDialogTrigger, menus,
              currentPage, currentSubPage, stockDetail, selectedDate } = ctx;

      // ===== 市场行情数据 =====
      const marketData = ref({ indices: [], market_sentiment: null });
      // 6.3.1 (T-6.3.1.3): 行情取数失败标志 (fetchMarketData catch 置 true, 供四态面板承接)
      const marketError = ref(false);
      let marketRefreshTimer = null;
      // v7.25 FR-6: 时效元信息（数据时间 / 下次刷新 / 数据源 / 模拟标识）
      const marketDataTime = ref('');
      const marketNextRefreshText = ref('');
      const marketDataSource = ref('');
      const marketIsMock = ref(false);
      const marketPhase = ref('');
      // v7.25 FR-8: 收盘后预计算状态角标
      const precomputeText = ref('');
      let _precomputeLoaded = false;

      // ===== 指数详情 =====
      const indexDetailVisible = ref(false);
      const indexDetail = ref(null);
      // 6.6 (T-6.6.26, PRD FR-6.6.5): 行情摘要（总市值 + 日/周/月/季/年涨跌幅）。
      // 指数无总市值概念 → 后端返回「指数不适用」(决策 D2); 取数失败静默, 不影响 K 线。
      const indexQuoteSummary = ref(null);

      async function loadIndexQuoteSummary(code) {
        if (!code) { indexQuoteSummary.value = null; return; }
        // FR-759-U04: 慢端点受控超时 + 静默降级（不改变既有摘要口径）
        const ctrl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
        const timer = ctrl ? setTimeout(function () { ctrl.abort(); }, 2500) : null;
        try {
          const res = await fetch('/api/market/quote-summary/' + encodeURIComponent(code),
            ctrl ? { signal: ctrl.signal } : undefined);
          const data = await res.json();
          indexQuoteSummary.value = (data && data.success) ? data : null;
        } catch (e) {
          indexQuoteSummary.value = null;
        } finally {
          if (timer) clearTimeout(timer);
        }
      }
      const indexAiResult = ref(null);
      const indexAiLoading = ref(false);

      // v3.16 (16.4): K线实例生命周期已下沉 charts.js — 不再持有实例/缓存变量
      // disposeStockKline 供 ai-chat/watchlist 域安全释放（委托 charts.js 注册表）
      function disposeStockKline() {
        window.__quantModules.charts.disposeKline('stockKlineChart');
      }
      const isMobile = ref(window.innerWidth <= 768);

      // 监听窗口大小变化
      window.addEventListener('resize', () => {
        isMobile.value = window.innerWidth <= 768;
        window.__quantModules.charts.resizeKline('stockKlineChart');
        window.__quantModules.charts.resizeKline('indexKlineChart');
      });

      // v1.9.2: 评分动画
      const scoreAnimating = ref(false);
      const scoreDelta = ref(null);  // { value: +3, dir: 'up' } or null
      const scorePulse = ref(false);  // triggers CSS pulse
      let lastScoreValue = null;  // tracks previous score for comparison

      // 触摸手势：左右滑动切换页面（仅移动端）
      const touchStartX = ref(0);
      const touchStartY = ref(0);

      // ===== 市场行情API =====
      function _marketCore() {
        return window.QuantMarketRefreshCore || null;
      }
      function _fmtClock(ms) {
        const d = new Date(ms);
        const p = function (n) { return (n < 10 ? '0' : '') + n; };
        return p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds());
      }
      async function fetchMarketData() {
        marketError.value = false;
        try {
          // v7.51 (FR-751-U01): 慢端点接入长等待反馈；有旧数据时带 stale 角标
          const WF = window.QuantWaitFeedback || {};
          const res = await ((typeof WF.wrapFetch === 'function')
            ? WF.wrapFetch('/api/market/overview', {}, 'market/overview',
                { hasStale: !!marketData.value, staleAsOf: marketDataTime.value })
            : fetch('/api/market/overview'));
          const data = await res.json();
          marketData.value = data;
          // v7.25 FR-6: 时效元信息 + 按阶段调度下次刷新
          const core = _marketCore();
          marketDataTime.value = (data && data.date) || '';
          marketDataSource.value = core ? core.sourceText(data) : ((data && data.data_source) || '');
          marketIsMock.value = core ? !!core.mockBadge(data) : !!(data && data.is_mock);
          const plan = core ? core.refreshPlan(data, new Date()) : null;
          marketPhase.value = plan ? plan.phase : '';
          loadPrecomputeStatus();
          scheduleNextMarketRefresh(plan);
        } catch (e) {
          marketError.value = true;
          marketNextRefreshText.value = '';
          console.error('获取市场行情失败:', e);
          // 取数失败：60 秒后重试，避免空白页永久停留
          scheduleNextMarketRefresh({ intervalMs: 60000 });
        }
      }

      // v7.25 FR-8: 预计算状态（一次性拉取，避免轮询）
      async function loadPrecomputeStatus() {
        if (_precomputeLoaded) return;
        _precomputeLoaded = true;
        try {
          const data = await (await fetch('/api/system/precompute/status')).json();
          if (data && data.success) {
            precomputeText.value = data.summary || (data.last_run_at ? '部分完成' : '待运行');
          }
        } catch (e) {
          _precomputeLoaded = false;
        }
      }

      // ===== 智能设置行情刷新（v7.25 FR-6: 交易时段 15–30s / 收盘确认短 TTL） =====
      function scheduleNextMarketRefresh(plan) {
        if (marketRefreshTimer) { clearTimeout(marketRefreshTimer); marketRefreshTimer = null; }
        const intervalMs = plan && plan.intervalMs > 0 ? plan.intervalMs : 0;
        if (!intervalMs) { marketNextRefreshText.value = ''; return; }
        marketNextRefreshText.value = _fmtClock(Date.now() + intervalMs);
        marketRefreshTimer = setTimeout(fetchMarketData, intervalMs);
      }

      // 页面重新可见时立即刷新一次（后台标签页定时器被节流）
      function onMarketVisibility() {
        const core = _marketCore();
        const visible = typeof document !== 'undefined' ? document.visibilityState : 'hidden';
        if ((!core || core.shouldRefreshOnVisible(visible)) && fetchMarketData) fetchMarketData();
      }
      if (typeof document !== 'undefined') {
        document.addEventListener('visibilitychange', onMarketVisibility);
      }

      // ===== 显示指数详情 =====
      function showIndexDetail(indexData) {
        rememberDialogTrigger(); // v3.16 (16.6): 记录打开前焦点，关闭后归还
        indexDetail.value = indexData;
        indexAiResult.value = null;
        // 6.6 (T-6.6.26): 并行取市值与多周期涨跌幅（失败不影响主弹窗）
        indexQuoteSummary.value = null;
        loadIndexQuoteSummary(indexData.code);
        currentKlinePeriod.value = 'daily';
        // 自动加载今日缓存评估
        loadCachedIndexEval(indexData.code);
        // 先销毁旧图表（实例生命周期下沉 charts.js）
        window.__quantModules.charts.disposeKline('indexKlineChart');
        indexDetailVisible.value = true;
        // 弹窗打开动画需要时间，等待500ms确保DOM完全渲染
        setTimeout(async () => {
          await loadIndexKline('daily');
        }, 500);
      }

      // ===== 加载缓存的指数评估 =====
      async function loadCachedIndexEval(indexCode) {
        try {
          const res = await fetch('/api/ai/index-eval/' + indexCode);
          const data = await res.json();
          if (data.success && data.data) {
            indexAiResult.value = data.data;
          }
        } catch(e) { console.warn('[getIndexAiScore] cache check failed:', e); }
      }

      // ===== 指数AI智能评估 =====
      async function doIndexAiEvaluate() {  // 技术指标评估（内置引擎）
        if (!indexDetail.value) return;
        indexAiLoading.value = true;
        try {
          const res = await fetch('/api/ai/evaluate-index', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              index_code: indexDetail.value.code,
              index_name: indexDetail.value.name,
              current_price: indexDetail.value.close,
              pct_chg: indexDetail.value.pct_chg
            })
          });
          const data = await res.json();
          if (data.success) {
            indexAiResult.value = data.data;
            // AI指数评估结果已在弹窗展示
          } else {
            ElementPlus.ElMessage.error(data.message || '评估失败');
          }
        } catch (e) {
          ElementPlus.ElMessage.error('评估失败，请稍后重试');
        } finally {
          indexAiLoading.value = false;
        }
      }

      // ===== K线图渲染函数 =====
      // v3.16 (16.4): K线渲染/实例生命周期/缩放已全部下沉 charts.js — 此处仅保留状态与编排
      // 时间范围快捷缩放（委托 charts.js 实例注册表，供 stock-detail 弹窗使用）
      function zoomKlineRange(tradingDays) {
        window.__quantModules.charts.zoomKline('stockKlineChart', tradingDays);
      }

      // v1.9.2: 评分脉冲动画（每次刷新都触发）
      function triggerScorePulse() {
        scorePulse.value = true;
        setTimeout(() => { scorePulse.value = false; }, 600);
      }
      // v1.9.2: 评分计数动画（仅分数变化时触发）
      function animateScoreChange(from, to) {
        if (from === to) { triggerScorePulse(); return; }
        const duration = 800; // ms
        const start = performance.now();
        const delta = to - from;
        scoreAnimating.value = true;
        scoreDelta.value = { value: delta, dir: delta > 0 ? 'up' : 'down' };
        scorePulse.value = true;
        setTimeout(() => { scorePulse.value = false; }, 600);
        setTimeout(() => { scoreDelta.value = null; }, 2300);
        function step(now) {
          const elapsed = now - start;
          const progress = Math.min(elapsed / duration, 1);
          const eased = 1 - Math.pow(1 - progress, 3);
          const current = Math.round(from + delta * eased);
          if (stockDetail.value && stockDetail.value.score_data) {
            stockDetail.value.score_data.score = current;
          }
          if (progress < 1) {
            requestAnimationFrame(step);
          } else {
            if (stockDetail.value && stockDetail.value.score_data) {
              stockDetail.value.score_data.score = to;
            }
            scoreAnimating.value = false;
            lastScoreValue = to;
          }
        }
        requestAnimationFrame(step);
      }
      // v1.9.2: 对话框打开时入场动画
      function animateScoreEntrance() {
        if (!stockDetail.value || !stockDetail.value.score_data) return;
        const score = stockDetail.value.score_data.score;
        if (score == null) return;
        // Count up from 0
        const duration = 600;
        const start = performance.now();
        scorePulse.value = true;
        setTimeout(() => { scorePulse.value = false; }, 600);
        function step(now) {
          const progress = Math.min((now - start) / duration, 1);
          const eased = 1 - Math.pow(1 - progress, 3);
          const current = Math.round(score * eased);
          if (stockDetail.value && stockDetail.value.score_data) {
            stockDetail.value.score_data.score = current;
          }
          if (progress < 1) {
            requestAnimationFrame(step);
          } else {
            if (stockDetail.value && stockDetail.value.score_data) {
              stockDetail.value.score_data.score = score;
            }
          }
        }
        requestAnimationFrame(step);
      }
      // v1.9.2: K线加载后刷新评分
      async function refreshStockScore() {
        if (!stockDetail.value || !stockDetail.value.stock) return;
        const code = stockDetail.value.stock;
        const oldScore = stockDetail.value.score_data?.score;
        try {
          const today = (() => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); })();
          const date = selectedDate.value || today;
          const res = await fetch(`/api/calendar/stock/${encodeURIComponent(code)}/score?date=${date}`);
          const data = await res.json();
          if (data.success && data.score_data) {
            const newScore = data.score_data.score;
            if (stockDetail.value) {
              stockDetail.value.score_data = data.score_data;
            }
            if (oldScore != null && newScore !== oldScore) {
              animateScoreChange(oldScore, newScore);
            } else {
              // 分数未变但依然脉冲，表示"已刷新"
              triggerScorePulse();
            }
          } else {
            triggerScorePulse();
          }
        } catch (e) {
          console.warn('[refreshStockScore] failed:', e);
        }
      }

      function onTouchStart(e) {
        if (!isMobile.value) return;
        touchStartX.value = e.touches[0].clientX;
        touchStartY.value = e.touches[0].clientY;
      }
      function onTouchEnd(e) {
        if (!isMobile.value) return;
        const diffX = touchStartX.value - e.changedTouches[0].clientX;
        const diffY = touchStartY.value - e.changedTouches[0].clientY;
        // 仅水平滑动有效（|diffX| > |diffY| 且 |diffX| > 80px）
        if (Math.abs(diffX) > Math.abs(diffY) && Math.abs(diffX) > 80) {
          const menuKeys = menus.value.map(function(m) { return m.key; });
          const idx = menuKeys.indexOf(currentPage.value);
          if (diffX > 0 && idx < menuKeys.length - 1) {
            // V4.3-S3: 切页前懒加载
            const np = menuKeys[idx + 1];
            const gl = window.__quantGoPage;
            if (gl) { gl(np, ''); } else { currentPage.value = np; currentSubPage.value = ''; }
          } else if (diffX < 0 && idx > 0) {
            const np = menuKeys[idx - 1];
            const gl = window.__quantGoPage;
            if (gl) { gl(np, ''); } else { currentPage.value = np; currentSubPage.value = ''; }
          }
        }
      }

      // 6.6 (T-6.6.26): 本域新增 indexQuoteSummary / loadIndexQuoteSummary (指数行情摘要)
      return {
        marketData, marketRefreshTimer, marketError, fetchMarketData,
        marketDataTime, marketNextRefreshText, marketDataSource, marketIsMock, marketPhase,
        precomputeText, loadPrecomputeStatus,
        indexDetailVisible, indexDetail, indexAiResult, indexAiLoading,
        indexQuoteSummary, loadIndexQuoteSummary,
        showIndexDetail, loadCachedIndexEval, doIndexAiEvaluate,
        disposeStockKline, isMobile, zoomKlineRange,
        scoreAnimating, scoreDelta, scorePulse,
        triggerScorePulse, animateScoreChange, animateScoreEntrance, refreshStockScore,
        touchStartX, touchStartY, onTouchStart, onTouchEnd,
      };
    },
  };
})();
