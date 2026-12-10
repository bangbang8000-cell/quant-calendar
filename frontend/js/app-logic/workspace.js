// 6.3.0 (T-6.3.0.10): App 逻辑层 — 工作区状态域（回测护栏 / 视图 / 详情双栏 / 页签 / 主题 / 策略筛选）
// 自 frontend/js/app-logic.js 按域逐字符切出（保留原缩进）；装配见 app-logic.js 的 create 调用
// ctx 依赖: ref/computed/watch/currentPage/currentSubPage/allMenuDefs/menus/navigateTo/ensureVisiblePage/currentUser
(function () {
  window.__quantAppLogic = window.__quantAppLogic || {};
  window.__quantAppLogic.workspace = {
    create: function (ctx) {
      const { ref, computed, watch, currentPage, currentSubPage, allMenuDefs,
        menus, navigateTo, ensureVisiblePage, currentUser } = ctx;
                // ===== v3.2.0-T21: 策略回测（护栏片段保留）=====
                // v7.14 (FR-1 / P0-1): 策略下拉改为动态拉取注册表, 删除写死的 4 个错误 sid
                const backtestStrategies = ref([]);
                const backtestStrategy = ref('');
                // v7.28.2: 策略工作台页内页签 (manage | backtest) — 全局态便于深链/命令面板定位
                const workbenchTab = ref('manage');
                // v7.29: 多选批量回测 — 勾选策略后一键跑整批, 结果给「分策略对比 + 等权组合」
                const backtestSelected = ref([]);
                const backtestBatchRows = ref([]);
                const backtestPortfolio = ref(null);
                const backtestProgress = ref(0);
                const backtestMessage = ref('');
                const backtestJobId = ref('');
                function _shDate(d) {
                    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0')
                        + '-' + String(d.getDate()).padStart(2, '0');
                }
                // v7.29: 「今天」按北京时间取 — 浏览器时区不同也不会把"昨天"算错一天
                function _shToday() {
                    try {
                        return new Intl.DateTimeFormat('en-CA', {
                            timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit'
                        }).format(new Date());
                    } catch (e) { return _shDate(new Date()); }
                }
                function _daysInMonth(y, m) { return new Date(y, m + 1, 0).getDate(); }
                // 月份倒推 + 月末夹取: 3-31 往前 1 个月 → 2-28/29, 不会溢出到下个月
                function _subMonthsClamped(iso, months) {
                    const p = iso.split('-');
                    let y = parseInt(p[0], 10);
                    let m = parseInt(p[1], 10) - 1 - months;
                    const d = parseInt(p[2], 10);
                    y += Math.floor(m / 12);
                    m = ((m % 12) + 12) % 12;
                    const dim = _daysInMonth(y, m);
                    return y + '-' + String(m + 1).padStart(2, '0') + '-' + String(Math.min(d, dim)).padStart(2, '0');
                }
                // v7.19 (T3.1): 默认区间 = 最近 18 个月（PRD 需求 ⑧ 的建议区间）。
                // v7.29: 结束时间固定为「昨天」, 开始时间按月数自动倒推 —— 选中 6/12/18/36 个月
                // 即自动刷新起止日期, 用户不需要再手动点两个日历框。
                function _btRangeOfMonths(months) {
                    const today = _shToday();
                    const y = parseInt(today.slice(0, 4), 10);
                    const mo = parseInt(today.slice(5, 7), 10);
                    const da = parseInt(today.slice(8, 10), 10);
                    const end = _shDate(new Date(y, mo - 1, da - 1));  // 昨天
                    return [_subMonthsClamped(end, months), end];
                }
                const backtestMonths = ref(18);
                const backtestRange = ref(_btRangeOfMonths(18));
                function setBacktestMonths(m) {
                    const n = parseInt(m, 10);
                    if (!(n > 0)) return;
                    backtestMonths.value = n;
                    backtestRange.value = _btRangeOfMonths(n);
                }
                // v7.29: 进入页面/跨天时重算区间 (手动改过日期的用户点月份档即覆盖)
                function refreshBacktestRange() {
                    backtestRange.value = _btRangeOfMonths(backtestMonths.value || 18);
                }
                // v7.29: 单策略快捷选择 → 同步为"只勾这一个"
                function pickBacktestStrategy(sid) {
                    if (!sid) return;
                    backtestStrategy.value = sid;
                    backtestSelected.value = [sid];
                }
                // v7.19 (T3.1): 默认 100 万（原 10 万）。10 万在 A 股买不满一手高价股，
                // 与"组合等权建仓"的真实场景脱节，回测出来的换手/成本结构也不具参考性。
                const backtestCapital = ref(1000000);
                // 成本默认值集中在此，避免请求体里散落魔法数字（费率 0.03% / 滑点 0.1%）
                const BT_FEE_RATE = 0.0003;
                const BT_SLIPPAGE = 0.001;
                const backtestRunning = ref(false);
                const backtestResult = ref(null);
                // v7.31 (FR-C3): 可信度审计（DSR / PBO / Bootstrap）— 由真实日收益序列计算
                const credibilityAudit = ref(null);
                const credibilityAuditLoading = ref(false);
                const credibilityAuditError = ref('');
                async function loadCredibilityAudit(returns, nTrials, resultSummary) {
                    const rets = (returns || []).filter(function (x) { return isFinite(x); });
                    if (rets.length < 2) { credibilityAudit.value = null; return; }
                    credibilityAuditLoading.value = true;
                    credibilityAuditError.value = '';
                    try {
                        const payload = { returns: rets, n_trials: Math.max(1, nTrials || 1) };
                        // v7.31 (FR-C4): 带上回测摘要，后端据此生成「可用/观察/不可用」结论句
                        if (resultSummary) payload.result = resultSummary;
                        const resp = await fetch('/api/research/credibility-audit', {
                            method: 'POST',
                            headers: _wsAuthHeaders(),
                            body: JSON.stringify(payload),
                        });
                        const data = await resp.json();
                        if (data && data.success) { credibilityAudit.value = data; }
                        else {
                            credibilityAudit.value = null;
                            credibilityAuditError.value = (data && data.reason) || '审计计算失败';
                        }
                    } catch (e) {
                        credibilityAudit.value = null;
                        credibilityAuditError.value = '网络异常，可信度审计不可用';
                    } finally {
                        credibilityAuditLoading.value = false;
                    }
                }
                // 6.3.1 (T-6.3.1.3): 回测取数失败标志 (runBacktest catch 真实置位, 供四态面板承接)
                const backtestError = ref(false);
                // v7.14 (FR-3): 数据降级持久标志(替代一次性 toast)
                const backtestDegraded = ref(false);
                let backtestChart = null;
                let _backtestCurve = null;  // v3.15 (15.4): 主题重绘缓存
                function _wsAuthHeaders() {
                    const t = localStorage.getItem('quant_token') || '';
                    const h = { 'Content-Type': 'application/json' };
                    if (t) h['Authorization'] = 'Bearer ' + t;
                    return h;
                }
                // v7.14 (FR-1): 拉取策略注册表填充回测下拉
                async function loadBacktestStrategies() {
                    if (backtestStrategies.value.length) return;
                    try {
                        const res = await fetch('/api/strategies', { headers: _wsAuthHeaders() });
                        const data = await res.json();
                        const list = Array.isArray(data) ? data : (data && data.strategies) || [];
                        // v7.14 注意: 回调内不用对象字面量形式的 return — 域返回面契约测试按尾部锚定正则提取
                        backtestStrategies.value = list.map(function (s) {
                            const item = { id: s.id, name: s.name };
                            return item;
                        });
                        if (backtestStrategies.value.length && !backtestStrategy.value) {
                            backtestStrategy.value = backtestStrategies.value[0].id;
                            // v7.29: 默认勾选第一个策略, 让「单选下拉」与「多选勾选」保持一致
                            if (!backtestSelected.value.length) backtestSelected.value = [backtestStrategy.value];
                        }
                    } catch (e) {
                        console.error('[backtest] 策略注册表加载失败:', e);
                    }
                }
                // v7.29: 回测改为「提交任务 → 轮询进度」, 页面在计算期间保持可交互
                function _fmt2(v) {
                    const n = Number(v);
                    return (v === null || v === undefined || !isFinite(n)) ? '' : n.toFixed(2);
                }
                function _equityPoints(r) {
                    const curve = (r && r.equity_curve) || [];
                    const dates = (r && r.equity_dates) || [];
                    return curve.map(function (v, i) {
                        let d = dates[i] ? String(dates[i]) : '';
                        if (d.length === 8) d = d.slice(0, 4) + '-' + d.slice(4, 6) + '-' + d.slice(6, 8);
                        const pt = { date: d || ('T' + (i + 1)), value: Number(v) };
                        return pt;
                    });
                }
                async function runBacktest() {
                    const token = localStorage.getItem('quant_token');
                    if (!token) { ElementPlus.ElMessage.warning('请先登录'); return; }
                    // v7.29: 多选优先; 未勾选时退回下拉单选的策略
                    const sids = (backtestSelected.value && backtestSelected.value.length)
                        ? backtestSelected.value.slice()
                        : (backtestStrategy.value ? [backtestStrategy.value] : []);
                    if (!sids.length) { ElementPlus.ElMessage.warning('请先勾选或选择策略'); return; }
                    const rj = window.__quantModules && window.__quantModules.researchJobs;
                    if (!rj) { ElementPlus.ElMessage.error('任务客户端未加载, 请刷新页面'); return; }
                    const _range = (backtestRange.value && backtestRange.value.length === 2)
                        ? backtestRange.value : _btRangeOfMonths(backtestMonths.value || 18);
                    const body = {
                        initial_capital: backtestCapital.value || 1000000,
                        fee_rate: BT_FEE_RATE,
                        slippage: BT_SLIPPAGE,
                        start_date: _range[0],
                        end_date: _range[1],
                        months: backtestMonths.value || 18,
                    };
                    backtestRunning.value = true;
                    backtestResult.value = null;
                    backtestBatchRows.value = [];
                    backtestPortfolio.value = null;
                    backtestError.value = false;
                    backtestDegraded.value = false;
                    backtestProgress.value = 0;
                    backtestMessage.value = '';
                    try {
                        const jobId = await rj.submit('backtest_batch', { strategy_ids: sids, body: body });
                        backtestJobId.value = jobId;
                        const out = await rj.wait(jobId, function (p, msg) {
                            backtestProgress.value = p;
                            if (msg) backtestMessage.value = msg;
                        });
                        backtestJobId.value = '';
                        if (!out.ok) throw new Error(out.error || '回测失败');
                        const data = out.data || {};
                        const items = data.items || [];
                        if (!items.length) throw new Error('回测未返回结果');
                        backtestDegraded.value = !!data.data_degraded;
                        if (data.data_degraded) ElementPlus.ElMessage.warning('数据不可达, 结果基于降级数据');
                        // 分策略对比行
                        backtestBatchRows.value = items.map(function (it) {
                            const r = it.result || {};
                            const row = {
                                strategy_id: it.strategy_id,
                                name: it.name || it.strategy_id,
                                ok: !!it.ok,
                                error: it.error || '',
                                total_return_pct: _fmt2(r.total_return),
                                annual_return_pct: r.annual_return == null ? '' : _fmt2(r.annual_return),
                                max_drawdown_pct: _fmt2(r.max_drawdown),
                                sharpe_ratio: _fmt2(r.sharpe_ratio),
                                win_rate: _fmt2(r.win_rate),
                                final_equity: _fmt2(r.final_equity),
                                total_pnl: _fmt2(r.total_pnl),
                            };
                            return row;
                        });
                        backtestPortfolio.value = data.portfolio || null;
                        const first = items.filter(function (it) { return it.ok; })[0];
                        if (!first) throw new Error('全部策略回测失败: ' + (items[0].error || '未知错误'));
                        const r = first.result || {};
                        const used = first.used_params || data.used_params || {};
                        backtestResult.value = {
                            total_return_pct: _fmt2(r.total_return),                            annual_return_pct: r.annual_return == null ? '' : _fmt2(r.annual_return),
                            sample_insufficient: r.annual_return == null,
                            annual_return_reason: r.annual_return_reason || '',
                            credible: r.credibility ? !!r.credibility.credible : null,
                            credibility_reasons: (r.credibility && r.credibility.blocking_reasons) || [],
                            lookahead_passed: r.lookahead_passed,
                            max_drawdown_pct: _fmt2(r.max_drawdown),
                            sharpe_ratio: _fmt2(r.sharpe_ratio),
                            win_rate: _fmt2(r.win_rate),
                            final_equity: r.final_equity == null ? '' : _fmt2(r.final_equity),
                            total_pnl: r.total_pnl == null ? '' : _fmt2(r.total_pnl),
                            initial_capital: used.initial_capital == null ? null : used.initial_capital,
                            used_range: used.start_date ? (used.start_date + ' ~ ' + used.end_date) : '',
                            // v7.32 FR-1: 成本口径随结果回传（页面必须能看见，否则口径在黑箱里）
                            cost_profile: r.cost_profile || null,
                            data_lag_days: r.data_lag_days || 0,
                            out_sample: r.outsample_total_return === undefined ? '' : _fmt2(r.outsample_total_return),
                            overfit_warning: r.overfit_warning || false,
                            message: r.message || '',
                            count: items.length,
                        };
                        // 图表: 单策略 → 自身净值; 多策略 → 各策略 + 等权组合(加粗)
                        const curves = [];
                        items.forEach(function (it) {
                            if (!it.ok) return;
                            const pts = _equityPoints(it.result);
                            if (!pts.length) return;
                            curves.push({ name: it.name || it.strategy_id, data: pts, primary: items.length === 1 && it === first });
                        });
                        if (items.length > 1 && data.portfolio && data.portfolio.equity_curve && data.portfolio.equity_curve.length) {
                            curves.push({
                                name: '等权组合',
                                data: data.portfolio.equity_curve.map(function (p) { const pt = { date: p.date, value: Number(p.value) }; return pt; }),
                                primary: true,
                            });
                        }
                        if (window.Vue && typeof window.Vue.nextTick === 'function') {
                            window.Vue.nextTick(function () { renderBacktestChart(curves); });
                        } else { renderBacktestChart(curves); }
                        // v7.31 (FR-C3): 可信度审计 —— 用首个成功策略的真实日收益序列，
                        // n_trials 取本次实际试过的策略数（多次尝试本身就是多重检验）。
                        const _pts0 = _equityPoints(first.result);
                        const _rets = [];
                        for (let i = 1; i < _pts0.length; i++) {
                            const a = _pts0[i - 1].value, b = _pts0[i].value;
                            if (isFinite(a) && isFinite(b) && a > 0) _rets.push(b / a - 1);
                        }
                        backtestResult.value.daily_returns = _rets;
                        loadCredibilityAudit(_rets, items.length, {
                            total_return_pct: Number(backtestResult.value.total_return_pct) || 0,
                            sharpe_ratio: Number(backtestResult.value.sharpe_ratio) || 0,
                            max_drawdown_pct: Number(backtestResult.value.max_drawdown_pct) || 0,
                        });
                        ElementPlus.ElMessage.success(items.length > 1 ? ('批量回测完成: ' + items.length + ' 个策略') : '回测完成');
                    } catch (e) {
                        backtestError.value = true;
                        if (!e.cancelled) ElementPlus.ElMessage.error(e.message || '回测失败');
                    } finally {
                        backtestRunning.value = false;
                        backtestJobId.value = '';
                    }
                }
                async function cancelBacktest() {
                    const rj = window.__quantModules && window.__quantModules.researchJobs;
                    if (!rj || !backtestJobId.value) return;
                    try { await rj.cancel(backtestJobId.value); } catch (e) { /* 取消失败不阻塞界面 */ }
                    backtestMessage.value = '已请求取消…';
                }
                function renderBacktestChart(curves) {
                    const el = document.getElementById('backtestEquityChart');
                    // v7.29: curves = [{name, data:[{date,value}], primary}] — 支持多策略 + 等权组合
                    if (!el || !curves || !curves.length) return;
                    // v3.17.9 (FR-3.17.9): echarts 懒加载 — 非首屏按需引入后再渲染
                    const ensure = (window.__quantModules && window.__quantModules.charts
                        && typeof window.__quantModules.charts.ensureEcharts === 'function')
                        ? window.__quantModules.charts.ensureEcharts : null;
                    const doRender = () => {
                    _backtestCurve = curves;  // v3.15: 主题重绘缓存
                    if (backtestChart) { backtestChart.dispose(); backtestChart = null; }
                    backtestChart = echarts.init(el);
                    backtestChart.setOption(window.__quantModules.echartsTheme.getEChartsTheme());
                    const dates = curves[0].data.map(p => p.date);
                    const primaryColor = getComputedStyle(document.documentElement).getPropertyValue('--primary-color').trim() || getComputedStyle(document.documentElement).getPropertyValue('--color-ai').trim() || '#6366f1'; /* qc-allow-hardcode: ECharts canvas 无法解析 CSS 变量，两级运行时兜底恒覆盖该字面量 */
                    backtestChart.setOption({
                        tooltip: { trigger: 'axis' },
                        legend: curves.length > 1 ? { top: 0, type: 'scroll' } : undefined,
                        grid: { left: 56, right: 16, top: curves.length > 1 ? 40 : 24, bottom: 40 },
                        xAxis: { type: 'category', data: dates, boundaryGap: false },
                        yAxis: { type: 'value', scale: true },
                        dataZoom: [{ type: 'inside' }],
                        series: curves.map(function (c) {
                            const line = {
                                name: c.name, type: 'line', data: c.data.map(p => p.value),
                                smooth: true, symbol: 'none',
                                lineStyle: { width: c.primary ? 2.4 : 1.2, color: c.primary ? primaryColor : undefined },
                                areaStyle: c.primary ? { opacity: 0.1 } : undefined,
                            };
                            return line;
                        }),
                    });
                    };
                    if (ensure) { ensure().then(doRender).catch(() => {}); }
                    else { doRender(); }
                }
                // v3.15 (15.4): 注册主题切换 → ECharts 按新主题重建（缓存数据, 保留 MA 图例选择）
                if (window.__quantModules && window.__quantModules.echartsTheme && !window.__quantModules.echartsTheme.__appChartsRegistered) {
                    window.__quantModules.echartsTheme.__appChartsRegistered = true;
                    window.__quantModules.echartsTheme.registerChart(function () {
                        // v3.16 (16.4): 主题重绘下沉 charts.js（缓存数据按新色重建 + 保留 MA 图例选择）
                        window.__quantModules.charts.redrawKline('stockKlineChart');
                    });
                    window.__quantModules.echartsTheme.registerChart(function () {
                        window.__quantModules.charts.redrawKline('indexKlineChart');
                    });
                    window.__quantModules.echartsTheme.registerChart(function () {
                        if (_backtestCurve) renderBacktestChart(_backtestCurve);
                    });
                }
                // 6.1.4 (D5): 会话恢复 — 刷新恢复页面/子页 (sessionStorage)
                (function () {
                  const sr = window.QuantSessionRestore;
                  if (sr) {
                    const st = sr.restore();
                    if (st && st.page) { currentPage.value = st.page; if (st.sub) currentSubPage.value = st.sub; }
                  }
                })();
                Vue.watch(currentSubPage, function () { saveSessionState(); });
                // v7.28.1: 成员级反查所属一级 — 同一内部 page 可被多个一级引用(共识榜 page=strategies),
                // 只看 page 会先命中「策略概览」, 必须带 sub 精确判定。
                function _activeMenuFor(page, sub) {
                    const NC = window.QuantNavMerge;
                    const key = (NC && typeof NC.activePrimary === 'function')
                        ? NC.activePrimary(page, sub || '') : null;
                    const byKey = key ? allMenuDefs.find(m => m.key === key) : null;
                    if (byKey) return byKey;
                    return allMenuDefs.find(m => m.key === page)
                        || allMenuDefs.find(m => (m.activePages || []).indexOf(page) >= 0) || null;
                }
                const currentPageName = computed(() => {
                    const menu = _activeMenuFor(currentPage.value, currentSubPage.value);
                    return menu ? menu.name : currentPage.value;
                });
                // 6.5.0 (FR-654.1): 页面唯一 h1 — 当前成员显示名 (经 core 兜底, 不露 raw key)
                const currentSubName = computed(() => {
                    const NC = window.QuantNavMerge;
                    const menu = _activeMenuFor(currentPage.value, currentSubPage.value);
                    if (!menu || !Array.isArray(menu.members)) return '';
                    const member = menu.members.find(mm =>
                        mm.page === currentPage.value && mm.sub === currentSubPage.value);
                    if (!member) return '';
                    return NC ? NC.memberLabel(member)
                              : ((subPageNames[member.sub]) || member.sub);
                });
                // v7.34 (R1 / SHL-01): 一级页一句说明 —— 与标题同排渲染, 让「我在哪/这页做什么」一次说清。
                const PAGE_DESCS = {
                    strategies: '今日决策要素与策略信号，一屏掌握',
                    calendar: '按日期查看量化选股结果与策略命中',
                    shortterm: '涨停梯队与龙虎榜资金动向复盘',
                    ai: 'AI 评估结果、命中率与决策复盘',
                    research: '策略编写、回测与研究分析工作台',
                    system: '系统配置、数据源与通知管理',
                    ops: '运行状态、调度任务与数据健康监控',
                };
                const currentPageDesc = computed(() => PAGE_DESCS[currentPage.value] || '');
                // V4.3-S3: 动态页面组件名映射 — currentPage -> qc-xxx-page
                // <component :is> 每次渲染重新解析组件名, 懒加载 chunk 注册后即可命中
                const lazyTick = ref(0);  // V5.2.12 (FIX-2): 懒加载组件补注册后 tick 强制 pageComp 重算
                // v7.18 (FR-501): 判定页面组件是否已注册 —— 即其所属域的 chunk 是否已到达。
                // 静态域(strategies/calendar)在 main.js 顶部即注册, 恒为 true, 不受影响。
                const _isPageCompReady = (compName) => {
                    const cs = window.__quantComponents;
                    if (!cs) return true;
                    for (const _k in cs) {
                        if (cs[_k] && cs[_k].name === compName) return true;
                    }
                    return false;
                };
                const pageComp = computed(() => {
                    void lazyTick.value;  // 依赖: 补加载注册完成后 lazyTick++ 触发重算
                    const _map = { strategies: 'qc-strategies-page', calendar: 'qc-calendar-page', ai: 'qc-ai-page', research: 'qc-research-page', shortterm: 'qc-shortterm-page', ops: 'qc-system-page', system: 'qc-system-page' };
                    // V5.2.3: 市场复盘/异动扫描移入短线复盘, 执行看板移入系统配置 —
                    // 组件按顶层菜单选, 子页归属变化时路由到原组件(复用渲染, 避免复制模板)
                    // V6.9.1-fix: 异动扫描已删除; 执行看板移入 ops 一级菜单
                    const _sp = currentSubPage.value;
                    let _name = _map[currentPage.value] || '';
                    if (currentPage.value === 'shortterm' && (_sp === 'market-review')) _name = 'qc-research-page';
                    if (currentPage.value === 'ops' && _sp === 'execution') _name = 'qc-strategies-page';
                    // v7.18 (FR-501): 懒加载域组件未就绪 → 先渲染占位骨架。
                    // 若直接返回未注册的组件名, Vue resolveComponent 失败, <component :is> 渲染成空自定义元素 → 工作区白屏。
                    // chunk 到达后 __quantGoPage 会 lazyTick++ 触发本 computed 重算, 自动换成真实组件。
                    if (_name && !_isPageCompReady(_name)) return 'qc-lazy-fallback';
                    return _name;
                });
                const showUserMenu = ref(false);
                const dashboardData = ref({});
                // v3.11 (FR-3.11.7): 数据源健康指标（/api/system/metrics data_sources）
                const healthMetrics = ref([]);
                const dashboardDate = ref('');
                // ===== 视图切换 =====
                const views = ref([
                    { key: 'day', name: '日视图' },
                    { key: 'week', name: '周视图' },
                    { key: 'month', name: '月视图' },
                    { key: 'year', name: '年视图' }
                ]);
                const currentView = ref('day');
                const statusFilter = ref('all');
                // V5.7.2 (UX-18): 页面/子页切换 → 主内容滚动容器回顶 (避免停留旧位置)
                watch([currentPage, currentSubPage], function () {
                  const sc = document.querySelector('.main-content');
                  if (sc) sc.scrollTop = 0;
                });
                const stockDetailVisible = ref(false);
                const stockDetailTab = ref('kline');  // 'kline' | 'ai' | 'chat'
                const stockDetail = ref(null);
                // v3.16 (16.10-fix): 详情数据加载态 — 弹窗立即打开，数据异步填充
                const stockDetailLoading = ref(false);
                // ===== V5.16 (F2/F3): 详情展示模式 — 'split'(内嵌双栏) | 'dialog'(弹窗) =====
                // localStorage 持久化; 移动端(≤1024px)强制弹窗 (isNarrow)
                const detailDisplayMode = ref(localStorage.getItem('qc_detail_mode') || 'split');
                const isNarrow = ref(window.innerWidth <= 1024);
                const detailSplitEnabled = computed(() => detailDisplayMode.value === 'split' && !isNarrow.value);
                function setDetailDisplayMode(mode) {
                  detailDisplayMode.value = mode;
                  try { localStorage.setItem('qc_detail_mode', mode); } catch (e) {}
                }
                // 视口窄时回退弹窗 (resize 联动)
                window.addEventListener('resize', () => {
                  isNarrow.value = window.innerWidth <= 1024;
                });

                // ===== V5.17 (F3) + V5.17.1: 中栏宽度 — 可拖拽调宽 =====
                // 下限 = 默认比例, 上限 = 容器 50%; 拖拽后 px 持久化, 无持久化值用默认百分比
                // v7.19 (D1): 默认 35% → 42%。个股行要承载 12px 策略 tag + 16px 图标 + 2×2 策略矩阵，
                // 35% 下列表只有 ~396px，策略名必然截断。CSS 侧 tokens.css 的 --split-w 同步为 42%，
                // 但**真正生效的是这里的 JS 内联写法**（它会覆盖 CSS 变量），两处必须一致。
                const SPLIT_DEFAULT_PCT = 42;
                // v7.19: 老版本已把 35% 折算成 px 存进 qc_split_width，只改默认值对老用户无效
                // （他们永远停在旧绝对值上）。这里按 42/35 等比放大一次，保留「用户把中栏拖得更宽/更窄」
                // 的相对偏好，而不是粗暴清空。迁移只跑一次，之后由 qc_split_v 标记拦住。
                const SPLIT_MIGRATE_TAG = '719';
                (function migrateSplitWidth() {
                  try {
                    if (localStorage.getItem('qc_split_v') === SPLIT_MIGRATE_TAG) return;
                    const raw = parseInt(localStorage.getItem('qc_split_width') || '', 10);
                    if (raw > 0) {
                      localStorage.setItem('qc_split_width', String(Math.round(raw * 42 / 35)));
                    }
                    localStorage.setItem('qc_split_v', SPLIT_MIGRATE_TAG);
                  } catch (e) { /* 隐私模式/禁用存储：忽略，走默认百分比 */ }
                })();
                const splitWidth = ref(parseInt(localStorage.getItem('qc_split_width') || '', 10) || null);
                // 同步 --split-w CSS 变量到根元素 (CSS 变量继承进所有双栏容器, 模板无需 :style 绑定)
                function syncSplitWidthVar() {
                  if (typeof document !== 'undefined') {
                    document.documentElement.style.setProperty('--split-w',
                      splitWidth.value ? splitWidth.value + 'px' : SPLIT_DEFAULT_PCT + '%');
                  }
                }
                syncSplitWidthVar();
                function setSplitWidth(w) {
                  const clamped = Math.max(1, Math.min(w, 2000));
                  splitWidth.value = clamped;
                  syncSplitWidthVar();
                  try { localStorage.setItem('qc_split_width', String(clamped)); } catch (e) {}
                }
                // 当前中栏实际像素宽 (未持久化时按容器 SPLIT_DEFAULT_PCT 计算)
                function currentSplitPx(containerEl) {
                  if (splitWidth.value) return splitWidth.value;
                  const cw = containerEl ? containerEl.getBoundingClientRect().width : 0;
                  return Math.max(200, Math.floor(cw * SPLIT_DEFAULT_PCT / 100));
                }
                // 拖拽状态 (mousedown 在 [data-split-resize] 手柄上启动, 全局 mousemove/up)
                let splitDrag = null;
                function onSplitDragStart(e, containerEl) {
                  if (!containerEl || isNarrow.value) return;
                  e.preventDefault();
                  const cw = containerEl.getBoundingClientRect().width;
                  splitDrag = {
                    startX: e.clientX,
                    startW: currentSplitPx(containerEl),
                    minW: Math.max(200, Math.floor(cw * SPLIT_DEFAULT_PCT / 100)),
                    maxW: Math.floor(cw / 2),
                  };
                  document.body.classList.add('qc-split-resizing');
                }
                function onSplitDragMove(e) {
                  if (!splitDrag) return;
                  const delta = e.clientX - splitDrag.startX;
                  let w = splitDrag.startW + delta;
                  // 上限 = 容器 50%; 下限 = 默认比例(35%)
                  w = Math.max(splitDrag.minW, Math.min(w, splitDrag.maxW));
                  splitWidth.value = w;
                  syncSplitWidthVar();
                  try { localStorage.setItem('qc_split_width', String(w)); } catch (err) {}
                }
                function onSplitDragEnd() {
                  if (!splitDrag) return;
                  splitDrag = null;
                  document.body.classList.remove('qc-split-resizing');
                }
                if (typeof document !== 'undefined') {
                  document.addEventListener('mousemove', onSplitDragMove);
                  document.addEventListener('mouseup', onSplitDragEnd);
                }
                // 拖拽起始: 事件委托, 命中 [data-split-resize] 手柄 (手柄在页面组件模板内)
                function bindSplitResize(evt) {
                  const handle = evt.target && evt.target.closest ? evt.target.closest('[data-split-resize]') : null;
                  if (!handle) return;
                  const container = handle.closest('[data-split-root]');
                  onSplitDragStart(evt, container);
                }
                if (typeof document !== 'undefined') {
                  document.addEventListener('mousedown', bindSplitResize, true);
                }
                // ===== v1.5.0: subPageNames 映射 =====
                const subPageNames = {
                    'overview': '概览', 'strategies.overview': '策略概览', 'ai.overview': '评估概览', 'research.research-overview': '研究概览', 'research-history': '研究历史', 'merrill': '美林时钟', 'market': '大盘行情', 'consensus': '策略共识榜', // V6.6.1: market 更名「大盘行情」; v7.14: research-history 入导航
                    'calendar': '量化日历', 'daily': '日视图', 'weekly': '周视图', 'monthly': '月视图', 'yearly': '年视图', 'pool': '股票池', // V6.6.1: calendar 为合并后主视图 key
                    'watchlist': '我的自选', 'history': '评估历史', 'chat_history': '问股历史', 'focus': '重点跟踪', 'evaluation-analysis': '评估分析', 'portfolio': '组合持仓', // V6.3 (PRD-6.3 F5): 补配 evaluation-analysis; V6.6.1: 组合持仓入口
                    'execution': '执行看板', 'timing': '择时雷达', 'pattern-lab': '形态匹配', 'marketplace': '策略市场', 'research-overview': '研究概览', 'quant-research': '量化研究', 'strategy-write': '策略编写', 'custom-write': '全新策略', 'strategy-workbench': '策略工作台', 'backtest-history': '回测记录', 'market-review': '每日复盘', // V6.6.1: strategy-write/custom-write 合并为 strategy-manage; v7.28.2: 策略管理+策略回测合并为策略工作台; market-review 更名「每日复盘」; V6.9.1-fix: 异动扫描已删除
                    'shortterm.ztpool': '涨停复盘', 'shortterm.lhb': '龙虎榜', 'ztpool': '涨停复盘', 'lhb': '龙虎榜',
                    'shortterm.overview': '复盘看板', 'overview': '概览',
                    'shortterm.sector': '板块资金', 'sector': '板块资金',
                    'shortterm.intraday': '盘中核验', 'intraday': '盘中核验',
                    'status': '状态概览', 'config': '系统配置', 'health': '数据源健康', 'schedule': '调度任务', 'autoeval': 'AI 服务', 'usage': '用量统计', 'guard': 'AI 事实护栏', 'datasource': '数据源', 'datadict': '数据字典', 'notification': '通知中心', 'user': '用户与权限', 'about': '关于' // v7.28.1: 基础配置并入系统配置, config 更名「系统配置」
                };
                // ===== V6.1 (PRD-6.1 F8): 动态页签状态 =====
                // tabGroups: { [page]: [{ subPage, title }] } — 会话级内存态
                const tabGroups = ref({});
                // 6.5.0 (FR-653): 合并组成员中文名并入 subPageNames (command-panel/页签标题共用)
                const subPageNamesMerged = Object.assign(subPageNames,
                    (window.QuantNavMerge && window.QuantNavMerge.MEMBER_LABELS) || {});
                // 一级合并后按内部旧键反查所属一级 (activePages 收纳 strategies/calendar/shortterm)
                function _findMenuForPage(page) {
                    // v7.28.1: 当前页时带上 sub 精确反查 (共识榜归属 calendar)
                    return _activeMenuFor(page, page === currentPage.value ? currentSubPage.value : '');
                }
                function _tabTitle(page, subPage) {
                    return (subPageNamesMerged[subPage]) || subPage;
                }
                function _ensureDefaultTab(page) {
                    const menu = _findMenuForPage(page);
                    if (!menu || !menu.subPages || !menu.subPages.length) return;
                    const g = tabGroups.value[page] || [];
                    if (!g.length) {
                        // 6.5.0: 成员页默认页签用首个成员的旧 sub (页签仍按旧坐标存取)
                        // 6.5.2 (FR-653): 只取该内部页首成员 (菜单首成员可能属合并组其他旧页)
                        const pageMember = menu.members && menu.members.find(mm => mm.page === page);
                        const def = pageMember ? pageMember.sub : '';
                        tabGroups.value = Object.assign({}, tabGroups.value, { [page]: [{ subPage: def, title: _tabTitle(page, def) }] });
                    }
                }
                // 打开页签 (中栏点击/外部跳转): 已存在仅激活, 否则追加并激活; 超上限淘汰最早非默认
                function openTab(page, subPage) {
                    const T = window.__quantModules && window.__quantModules.tabsCore;
                    const title = _tabTitle(page, subPage);
                    if (T) {
                        const res = T.openTab(tabGroups.value, page, subPage, title);
                        tabGroups.value = res.groups;
                    } else {
                        const g = tabGroups.value[page] || [];
                        if (!g.some(t => t.subPage === subPage)) {
                            tabGroups.value = Object.assign({}, tabGroups.value, { [page]: g.concat([{ subPage, title }]) });
                        }
                    }
                    navigateTo(page, subPage);
                }
                // 关闭页签: 激活页签被关 → 回退右侧/左侧相邻; 组空 → 重建默认页签
                function closeTab(page, subPage) {
                    const T = window.__quantModules && window.__quantModules.tabsCore;
                    const active = currentSubPage.value;
                    let res = null;
                    if (T) {
                        res = T.closeTab(tabGroups.value, page, subPage, active);
                        tabGroups.value = res.groups;
                    } else {
                        const g = tabGroups.value[page] || [];
                        tabGroups.value = Object.assign({}, tabGroups.value, { [page]: g.filter(t => t.subPage !== subPage) });
                    }
                    const g = tabGroups.value[page] || [];
                    if (!g.length) {
                        _ensureDefaultTab(page);
                        const menu = _findMenuForPage(page);
                        // 6.5.2 (FR-653): 只取该内部页首成员旧 sub (菜单首成员可能属合并组其他旧页)
                        const pageMember = menu && menu.members && menu.members.find(mm => mm.page === page);
                        if (pageMember) navigateTo(page, pageMember.sub);
                        return;
                    }
                    const nextActive = res ? res.nextActive : null;
                    if (nextActive) navigateTo(page, nextActive);
                }
                // 激活页签: 页签栏点击; 页签不存在时自动打开 (hash 深链等)
                function activateTab(page, subPage) {
                    const g = tabGroups.value[page] || [];
                    if (!g.some(t => t.subPage === subPage)) {
                        openTab(page, subPage);
                        return;
                    }
                    navigateTo(page, subPage);
                }
                // 页签联动: 切一级确保默认页签; 外部导航 (hash/键盘/内部跳转) 到未打开子页自动开页签
                watch([currentPage, currentSubPage], ([page, sub]) => {
                    _ensureDefaultTab(page);
                    const g = tabGroups.value[page] || [];
                    if (sub && !g.some(t => t.subPage === sub)) {
                        tabGroups.value = Object.assign({}, tabGroups.value, { [page]: g.concat([{ subPage: sub, title: _tabTitle(page, sub) }]) });
                    }
                }, { immediate: true });

                // 页签键盘导航: Ctrl+Tab / Ctrl+Shift+Tab (V6.1 F10)
                const _onTabKeydown = function (e) {
                    if (!(e.ctrlKey && e.key === 'Tab')) return;
                    const page = currentPage.value;
                    const g = tabGroups.value[page] || [];
                    if (g.length <= 1) return;
                    e.preventDefault();
                    const active = currentSubPage.value;
                    const idx = Math.max(0, g.findIndex(t => t.subPage === active));
                    const next = e.shiftKey ? (idx - 1 + g.length) % g.length : (idx + 1) % g.length;
                    const target = g[next];
                    if (target) activateTab(page, target.subPage);
                };
                window.addEventListener('keydown', _onTabKeydown);
                // ===== 主题 (V6.1 F5: 明/暗两套模式 + 色相) =====
                // V6.10 (C): 模式预览色改走表面令牌 (原 #f5f3ea/#0f0f23 为字面量, 不随色相)
                const themes = ref({ light: { name: '浅色', color: 'var(--surface-canvas)' }, dark: { name: '深色', color: 'hsl(45, 10%, 8%)' } });
                const currentTheme = ref('light');  // 当前解析后模式: light|dark
                // V6.9.3 (F6.2): 主题状态全局共享 — Header 主题面板与基础配置子页共用
                // v7.26 (FR-14): 主题色收敛为 6 档 — 金/蓝/红/绿/紫/青 (与 themes.js HUES 一致)
                const themeHues = [45, 220, 0, 140, 270, 180];
                const themeHueNames = { 45: '金色', 220: '蓝色', 0: '红色', 140: '绿色', 270: '紫色', 180: '青色' };
                // legacy 数值色相只读迁移: 粉320→红0, 橙25→金45, 靛蓝250→蓝220, 中性-1→金45
                const LEGACY_HUE_MAP = { 320: 0, 25: 45, 250: 220, '-1': 45 };
                function normalizePresetHue(h) {
                    const n = parseInt(h, 10);
                    if (isNaN(n)) return 45;
                    return LEGACY_HUE_MAP[n] != null ? LEGACY_HUE_MAP[n] : n;
                }
                const themeHue = ref(45);
                // V6.9.4 (F4/H2): themeMode 改响应式 ref — computed 依赖非响应式 getPreference 无法在切换后重算
                const themeMode = ref((function () {
                    const P = window.__quantModules && window.__quantModules.preferences;
                    return (P && P.getPreference && P.getPreference('theme')) || 'system';
                })());
                (function () {
                    const P = window.__quantModules && window.__quantModules.preferences;
                    const h = (P && P.getPreference && P.getPreference('theme_hue'));
                    if (h != null && h !== '') themeHue.value = normalizePresetHue(h);
                })();
                // V5.12.0 (FR-5.12.1.1): 信息密度 — 原 applyDensity() 定义了却无调用点, 三档偏好从未生效
                const density = ref('comfortable');
                (function () {
                    const P = window.__quantModules && window.__quantModules.preferences;
                    if (P && P.applyDensity) density.value = P.applyDensity() || 'comfortable';
                })();
                // V6.10 (C): h < 0 为「中性无色相」档 —— 色板圆点用灰阶, 不能渲染成 hsl(-1, 75%, 42%)
                function hueColor(h) { return h < 0 ? 'hsl(0, 0%, 46%)' : 'hsl(' + h + ', 75%, 42%)'; }
                function hueName(h) { return themeHueNames[h] || ('自定义 ' + h); }
                // ===== 数据 =====
                // 状态与加载已下沉 js/app-logic/data.js（loading/loadingView/viewCache/dates/selectedDate/lastLoadTime/consensus/loadDates/loadConsensusData/...）
                const searchKeyword = ref('');
                // 策略列表
                const strategyList = ref([
                    { key: 'multifactor', name: '多因子策略' },
                    { key: 'smartbeta', name: 'SmartBeta' },
                    { key: 'momentum', name: '动量策略' },
                    { key: 'meanreversion', name: '均值回归' },
                    { key: 'technical', name: '技术指标' },
                    { key: 'value', name: '价值投资' }
                ]);

                // ===== 策略筛选过滤 (v7.28 FR-7.28-A5: 选项由 /api/calendar/strategies 驱动) =====
                const _OLD_DEFAULT_STRATEGIES = ['多因子策略', '行业轮动策略', '指数增强策略', '资金流策略']; // gate-allow: 接口不可达时的兜底, 与注册表内置 4 条一致
                const strategyFilter = ref({
                    selected: JSON.parse(localStorage.getItem('quant_strategy_filter_selected') || '[]'),
                    mode: localStorage.getItem('quant_strategy_filter_mode') || 'union',
                });
                // 兜底初值: 接口不可达时仍可用(与注册表内置 4 条一致)
                const strategyFilterOptions = ref(_OLD_DEFAULT_STRATEGIES.slice());
                function _applyStrategyOptions(names) {
                    if (!names || !names.length) return;
                    strategyFilterOptions.value = names;
                    const sel = (strategyFilter.value.selected || []).filter(function (s) {
                        return names.indexOf(s) >= 0;
                    });
                    // 老默认 4 项或空选择 → 视为"全部策略"(新增策略自动纳入)
                    const isOldDefault = _OLD_DEFAULT_STRATEGIES.every(function (s) {
                        return sel.indexOf(s) >= 0;
                    }) && sel.length === _OLD_DEFAULT_STRATEGIES.length;
                    if (sel.length === 0 || isOldDefault) {
                        strategyFilter.value.selected = names.slice();
                    } else {
                        strategyFilter.value.selected = sel;
                    }
                }
                // v7.28 (FR-7.28-E5): 默认落地页开关 — calendar(量化日历) / strategies(策略概览)
                const defaultLandingPage = ref(localStorage.getItem('qc_default_page') || 'calendar');
                function saveDefaultLandingPage() {
                    localStorage.setItem('qc_default_page', defaultLandingPage.value);
                }
                (function loadCalendarStrategies() {
                    try {
                        fetch('/api/calendar/strategies').then(function (r) {
                            return r.ok ? r.json() : null;
                        }).then(function (data) {
                            const items = (data && data.strategies) || [];
                            const names = items.filter(function (s) {
                                return (s.status || 'active') === 'active' && (s.type || 'pool') === 'pool';
                            }).map(function (s) { return s.name; });
                            _applyStrategyOptions(names);
                        }).catch(function () { /* 接口不可达: 保留兜底 4 项 */ });
                    } catch (e) { /* ignore */ }
                })();
                const strategyFilterCounts = ref({ day: [], week: [], month: [], year: [] });
                // v1.8.0: 股票分布展开/折叠
                const expandedStrategies = ref({});
                // 自动保存策略筛选配置的 watch 已下沉 js/app-logic/watch.js
                // ===== 主题切换（V6.1 F5: 模式 light/dark/system + 色相 hue; 兼容旧主题名）=====
                function applyTheme(modeOrLegacy, hue) {
                    // v3.17.11: data-theme 设置唯一权威实现在 themes.js（本处仅委托并同步 currentTheme）
                    let res = null;
                    if (window.__quantModules && window.__quantModules.themes &&
                        typeof window.__quantModules.themes.applyTheme === 'function') {
                        res = window.__quantModules.themes.applyTheme(modeOrLegacy, hue);
                    }
                    currentTheme.value = (res && res.mode)
                        ? res.mode
                        : ((modeOrLegacy === 'dark' || modeOrLegacy === 'dark-pro') ? 'dark' : 'light');
                    // v3.15 (15.4): 已挂载 ECharts 实例按新主题重绘（数据已缓存, 换色即生效）
                    Vue.nextTick(() => {
                        if (window.__quantModules && window.__quantModules.echartsTheme &&
                            window.__quantModules.echartsTheme.refreshAllCharts) {
                            window.__quantModules.echartsTheme.refreshAllCharts();
                        }
                    });
                }

                // 持久化主题偏好 (theme 模式 + theme_hue), 走 preferences 双通道 (localStorage + 后端)
                function _persistThemePref(mode, hue) {
                    const P = window.__quantModules && window.__quantModules.preferences;
                    if (!P || !P.setPreferences) return;
                    try {
                        P.setPreferences({ theme: mode });
                        if (hue != null && hue !== '') P.setPreferences({ theme_hue: parseInt(hue, 10) });
                    } catch (e) { /* 偏好持久化失败不阻塞切换 */ }
                }

                function changeTheme(themeOrMode, hue) {
                    applyTheme(themeOrMode, hue);
                    // V6.9.3: 同步全局色相 ref (legacy 迁移/显式传 hue 时)
                    if (hue != null && hue !== '') themeHue.value = parseInt(hue, 10);
                    // 解析实际模式与色相用于持久化
                    const T = window.__quantModules && window.__quantModules.themes;
                    let mode = themeOrMode;
                    if (T && T.LEGACY_MAP && T.LEGACY_MAP[themeOrMode]) mode = T.LEGACY_MAP[themeOrMode][0];
                    // V6.9.4 (F4): themeMode 保存「用户选择的模式」(light/dark/system) — 供面板高亮;
                    // 非三态调用(legacy 迁移/旧主题名)回退为解析后实际模式
                    if (mode === 'light' || mode === 'dark' || mode === 'system') {
                        themeMode.value = mode;
                    } else {
                        themeMode.value = currentTheme.value;
                    }
                    if (mode === 'system') mode = currentTheme.value;  // system 已解析为实际模式 (用于持久化)
                    _persistThemePref(mode, hue);
                    if (currentUser.value) {
                        fetch(`/api/users/${currentUser.value.username}`, {
                            method: 'PUT',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ theme: mode })
                        });
                        currentUser.value.theme = mode;
                        localStorage.setItem('quant_user', JSON.stringify(currentUser.value));
                    }
                }

                // V6.1: 模式快捷切换 (浅色/深色/跟随系统) — 保留当前色相
                function changeThemeMode(mode) {
                    const P = window.__quantModules && window.__quantModules.preferences;
                    const hue = (P && P.getPreference) ? P.getPreference('theme_hue') : null;
                    changeTheme(mode, hue);
                }
                // V6.1: 主题色切换 (预设/自定义色相) — 保留当前模式
                // V5.12.0 (FR-5.12.1.1/.2): 切换信息密度 — 立即应用到 <html data-density> 并持久化
                function changeDensity(v) {
                    const P = window.__quantModules && window.__quantModules.preferences;
                    if (!P || !P.applyDensity) return;
                    density.value = P.applyDensity(v) || 'comfortable';
                    if (P.setPreference) P.setPreference('info_density', density.value);
                }

                function changeThemeHue(hue) {
                    themeHue.value = parseInt(hue, 10);  // V6.9.3: 同步全局色相 ref
                    const P = window.__quantModules && window.__quantModules.preferences;
                    const mode = (P && P.getPreference) ? (P.getPreference('theme') || 'light') : 'light';
                    changeTheme(mode, themeHue.value);
                }
                // 6.1.4 (D5): 保存会话 (page + sub) — 供刷新恢复
                function saveSessionState() {
                  const sr = window.QuantSessionRestore;
                  if (sr) sr.save({ page: currentPage.value, sub: currentSubPage.value || '' });
                }
return {
        backtestStrategies, backtestStrategy, backtestRange, backtestCapital,
        backtestRunning, backtestResult, backtestError, runBacktest,
        // v7.31 (FR-C3): 可信度审计面板
        credibilityAudit, credibilityAuditLoading, credibilityAuditError, loadCredibilityAudit,
        backtestDegraded, loadBacktestStrategies,
        backtestMonths, setBacktestMonths, workbenchTab,
        // v7.29: 多策略批量回测 + 进度/取消 + 日期自动档
        backtestSelected, backtestBatchRows, backtestPortfolio,
        backtestProgress, backtestMessage, backtestJobId,
        cancelBacktest, pickBacktestStrategy, refreshBacktestRange,
        currentPageName, currentSubName, currentPageDesc, lazyTick, pageComp, showUserMenu,
        dashboardData, healthMetrics, dashboardDate, views, currentView, statusFilter,
        stockDetailVisible, stockDetailTab, stockDetail, stockDetailLoading,
        detailDisplayMode, setDetailDisplayMode, isNarrow, detailSplitEnabled,
        splitWidth, setSplitWidth, SPLIT_DEFAULT_PCT,
        subPageNames, tabGroups, openTab, closeTab, activateTab, _onTabKeydown,
        themes, currentTheme, themeHues, themeHueNames, themeHue, themeMode, density,
        hueColor, hueName, applyTheme, changeTheme, changeThemeMode, changeDensity,
        changeThemeHue, searchKeyword, strategyList, strategyFilter, strategyFilterOptions,
        strategyFilterCounts, expandedStrategies, saveSessionState,
        defaultLandingPage, saveDefaultLandingPage,
      };
    },
  };
})();
