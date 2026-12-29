// quant-calendar: StockDetailDialog 组件 (v3.11 / FR-3.11.2)
// 股票详情分析对话框（K线/AI评估结果/AI问股三 Tab）— 从 index.html 拆出独立组件。
// 状态经 inject('qcState') 共享（提供方：app-logic.js setup）。
// 注：#stockKlineChart 为 ECharts 挂载点，app-logic 的 K线 init 通过该 id 定位。
(function () {
  const { inject, computed, ref, watch, onUnmounted } = Vue;

  window.__quantComponents = window.__quantComponents || {};

  window.__quantComponents.StockDetailDialog = {
    name: 'qc-stock-detail-dialog',
    props: {
      // V5.16 (F1): true=内嵌面板(双栏右栏, 无遮罩/无关闭按钮); false/缺省=全局弹窗
      embedded: { type: Boolean, default: false },
    },
    template: `
        <el-dialog v-model="stockDetailVisible" :title="''" width="800px" class="kline-dialog"
            :append-to-body="!embedded" :modal="!embedded" :show-close="!embedded"
            :close-on-click-modal="!embedded" :lock-scroll="!embedded"
            :class="{ 'qc-embedded-dialog': embedded }">
            <!-- v3.16 (16.10-fix): 数据未就绪时显示加载态（弹窗已立即打开，避免接口慢导致延迟） -->
            <div v-if="stockDetailLoading && !stockDetail" class="empty-state p-48-0">
                <div class="empty-state-icon-xs"><qc-icon name="loader" :size="24" /></div>
                <div class="text-md-medium-primary">{{ t('detail.loading') }}</div>
                <div class="text-sm-tertiary-mt8">{{ t('detail.loadingHint') }}</div>
            </div>
            <div v-else-if="stockDetail">
                <div class="detail-content">
                    <!-- V5.23: 金色表头块 → 圆角矩形卡片, 与下方「入池历史」行同宽
                         (同处 .detail-content 内边距容器, 宽度天然一致); 评分展示已按用户要求移除 -->
                    <div class="detail-header">
                        <div class="dh-main">
                            <h2 class="text-xl-title">{{ stockDetail.stock }} <span class="text-md-muted">{{ stockDetail.name }}</span></h2>
                            <!-- V5.24: 入池历史并入金色卡片 (原先独占一行) — 与持仓天数同排, 提升信息密度 -->
                            <div class="detail-subtitle dh-meta">
                                <span class="dh-item">{{ fmtTotalDays() }}</span>
                                <template v-if="poolInfo && poolInfo.pool_history && poolInfo.pool_history.first_appear">
                                    <span class="dh-sep">·</span>
                                    <span class="dh-item">首入 <b>{{ poolInfo.pool_history.first_appear }}</b></span>
                                    <span class="dh-sep">·</span>
                                    <span class="dh-item">最近在池 <b>{{ poolInfo.pool_history.last_appear }}</b></span>
                                    <span class="dh-sep">·</span>
                                    <span class="dh-item">累计 <b>{{ poolInfo.pool_history.pooled_days }}</b> 天</span>
                                    <template v-if="poolInfo.pool_history.pool_entries.length > 1">
                                        <span class="dh-sep">·</span>
                                        <span class="dh-item"><b>{{ poolInfo.pool_history.pool_entries.length }}</b> 段</span>
                                    </template>
                                </template>
                                <template v-else-if="poolInfo && poolInfo.pool_history">
                                    <span class="dh-sep">·</span>
                                    <span class="dh-item">从未入池</span>
                                </template>
                            </div>
                        </div>
                        <div class="dh-tags" v-if="poolInfo">
                            <el-tag v-if="poolInfo.source === 'both' || poolInfo.source === 'watchlist'"
                                size="small" type="warning" effect="light"><qc-icon name="star" :size="13" /> 自选</el-tag>
                            <el-tag v-if="poolInfo.source === 'both' || poolInfo.source === 'new_pool'"
                                size="small" type="success" effect="light"><qc-icon name="badge-check" :size="13" /> 入池</el-tag>
                            <el-tag v-if="poolInfo.holding" size="small" type="danger" effect="light">持仓</el-tag>
                        </div>
                    </div>
                    <!-- Tab 切换 -->
                    <div class="flex-gap-6-mb16-wrap">
                        <el-button size="small" :type="stockDetailTab === 'kline' ? 'primary' : ''" @click="stockDetailTab = 'kline'">
                            {{ t('detail.tabKline') }}
                        </el-button>
                        <el-button size="small" :type="stockDetailTab === 'ai' ? 'primary' : ''" @click="stockDetailTab = 'ai'">
                            {{ t('detail.tabEval') }}
                        </el-button>
                        <el-button size="small" :type="stockDetailTab === 'chat' ? 'primary' : ''" @click="stockDetailTab = 'chat'">
                            {{ t('detail.tabChat') }}
                        </el-button>
                        <el-button size="small" :type="stockDetailTab === 'factor' ? 'primary' : ''" @click="stockDetailTab = 'factor'">
                            {{ t('detail.tabFactor') }}
                        </el-button>
                        <el-button size="small" :type="stockDetailTab === 'performance' ? 'primary' : ''" @click="stockDetailTab = 'performance'">
                            {{ t('detail.tabPerformance') }}
                        </el-button>
                        <!-- v7.11 (FR-7.11-6): 五维分析报告入口 — 消费 /api/reports/stock/{symbol} -->
                        <el-button size="small" :type="stockDetailTab === 'report' ? 'primary' : ''" @click="stockDetailTab = 'report'">
                            <qc-icon name="file-text" :size="13" /> 五维报告
                        </el-button>
                        <div class="flex-1"></div>
                        <el-button size="small" type="primary" @click="doAiEvaluate" :loading="aiLoading">
                            {{ t('detail.evaluate') }}
                        </el-button>
                        <el-button size="small" @click="toggleWatchlist(stockDetail.stock, stockDetail.name)" :type="watchlistCodes.has(stockDetail.stock) ? 'success' : 'primary'">
                            {{ watchlistCodes.has(stockDetail.stock) ? t('detail.inWatch') : t('detail.addWatch') }}
                        </el-button>
                    </div>
                    <!-- 按钮底部进度条 -->
                    <div v-if="aiLoading" class="ai-progress-bar">
                        <div class="ai-progress-fill"></div>
                    </div>
                    <!-- v3.15 (15.3): 阶段指示器 — 与真实 await 联动 + 实时已用秒数 -->
                    <div v-if="aiLoading" class="ai-stage-indicator">
                        <div class="ai-stage-dots-row">
                            <div class="ai-stage-dot" :class="{ active: aiEvalStage === 'fetching' || aiEvalStage === 'calculating' || aiEvalStage === 'analyzing' || aiEvalStage === 'done', done: aiEvalStage === 'calculating' || aiEvalStage === 'analyzing' || aiEvalStage === 'done' }">
                                <span class="ai-stage-icon"><qc-icon name="radio-tower" :size="18" /></span>
                            </div>
                            <div class="ai-stage-line" :class="{ done: aiEvalStage === 'calculating' || aiEvalStage === 'analyzing' || aiEvalStage === 'done' }"></div>
                            <div class="ai-stage-dot" :class="{ active: aiEvalStage === 'calculating' || aiEvalStage === 'analyzing' || aiEvalStage === 'done', done: aiEvalStage === 'analyzing' || aiEvalStage === 'done' }">
                                <span class="ai-stage-icon"><qc-icon name="bar-chart-3" :size="18" /></span>
                            </div>
                            <div class="ai-stage-line" :class="{ done: aiEvalStage === 'analyzing' || aiEvalStage === 'done' }"></div>
                            <div class="ai-stage-dot" :class="{ active: aiEvalStage === 'analyzing' || aiEvalStage === 'done', done: aiEvalStage === 'done' }">
                                <span class="ai-stage-icon"><qc-icon name="bot" :size="18" /></span>
                            </div>
                        </div>
                        <div class="ai-stage-label">
                            <span class="ai-stage-text">{{ aiStageText }}</span>
                            <span v-if="aiEvalElapsed > 0" class="ai-stage-elapsed">· 已用时 {{ aiEvalElapsed }}s</span>
                        </div>
                    </div>
                    <!-- v3.15 (15.3): 评估失败提示 + 重试 -->
                    <div v-if="aiEvalError && !aiLoading" class="ai-eval-error">
                        <span class="ai-eval-error-icon"><qc-icon name="alert-triangle" :size="18" /></span>
                        <span class="ai-eval-error-text" :title="aiEvalError">{{ aiEvalError }}</span>
                        <el-button size="small" type="primary" @click="doAiEvaluate">{{ t('detail.retry') }}</el-button>
                    </div>

                    <!-- Tab: K线图表 -->
                    <div v-if="stockDetailTab === 'kline'">
                    <!-- v7.58 (FR-759-U08): 实时行情条 — 与下方日线收盘口径分区标注 -->
                    <div class="rt-stock-strip">
                        <span class="rt-stock-title">实时行情</span>
                        <template v-if="rtQuote">
                            <span class="rt-stock-price" :class="rtQuoteUp ? 'is-up' : 'is-down'">{{ rtQuotePriceText }}</span>
                            <span class="rt-stock-pct" :class="rtQuoteUp ? 'is-up' : 'is-down'">{{ rtQuotePctText }}</span>
                            <span v-if="rtQuoteVolText" class="quote-meta">量比 {{ rtQuoteVolText }}</span>
                            <span v-if="rtQuoteRiseText" class="quote-meta">涨速 {{ rtQuoteRiseText }}%</span>
                            <span v-if="rtQuoteSignal" class="rt-warn-tag">{{ rtQuoteSignal }}</span>
                            <span class="rt-stock-time">{{ rtQuoteTimeText }}</span>
                        </template>
                        <span v-else class="rt-stock-empty">实时行情暂不可用</span>
                    </div>
                    <div class="page-section-title">{{ t('detail.sectionQuote') }}<span class="quote-basis-hint">日线收盘口径</span></div>
                    <!-- v7.39 (FR-13): daily_data 整体缺失时只渲染一条空态条, 不再出现多张空卡 -->
                    <div v-if="!hasDailyQuote" class="quote-empty" :title="quoteEmptyReason">{{ t('detail.quoteEmpty') }}</div>
                    <template v-else>
                        <div class="quote-block-label">{{ t('detail.quoteToday') }}</div>
                        <div class="quote-grid">
                            <div v-for="c in quoteTodayCards" :key="c.key" class="stat-box" :title="c.title || (c.label + ' ' + c.value)">
                                <div class="stat-label">{{ c.label }}</div>
                                <div class="stat-value" :class="c.tone">{{ c.value }}<span v-if="c.sub" class="stat-sub" :class="c.subTone">{{ c.sub }}</span></div>
                            </div>
                        </div>
                        <template v-if="quoteRangeCards.length">
                            <div class="quote-block-label">{{ t('detail.quoteRange') }}</div>
                            <div class="quote-grid quote-grid-range">
                                <div v-for="c in quoteRangeCards" :key="c.key" class="stat-box" :title="c.title">
                                    <div class="stat-label">{{ c.label }}</div>
                                    <div class="stat-value" :class="c.tone">{{ c.value }}</div>
                                </div>
                            </div>
                        </template>
                    </template>

                    <!-- K线图区域 -->
                    <div class="section-title">{{ t('detail.sectionKline') }}</div>
                    <div class="kline-container">
                        <div class="flex-between-mb12">
                            <div class="kline-tabs">
                                <button
                                    v-for="tab in klinePeriods"
                                    :key="tab.value"
                                    :class="['kline-tab', {active: currentKlinePeriod === tab.value}]"
                                    @click="switchKlinePeriod(tab.value)"
                                >
                                    {{ tab.label }}
                                </button>
                            </div>
                            <el-button v-if="!stockKlineLoaded" type="primary" size="small" @click="loadStockKline(currentKlinePeriod)" :loading="klineLoading">
                                {{ t('detail.loadKline') }}
                            </el-button>
                        </div>
                        <div v-if="stockKlineLoaded" class="kline-chart" id="stockKlineChart"></div>
                        <!-- V5.4.1 (R1): 分钟数据降级日线提示 -->
                        <el-alert v-if="klineDegradeNote" :title="klineDegradeNote" type="warning" :closable="false" class="mt-8" />
                        <!-- v3.11 (FR-3.11.8): 均线开关（与图表图例双向联动） -->
                        <div v-if="stockKlineLoaded" class="ma-toggle-row">
                            <span class="ma-toggle-label">{{ t('detail.maLabel') }}</span>
                            <button
                                v-for="m in MA_LINES"
                                :key="m"
                                :class="['ma-toggle-btn', { active: klineMaVisible[m] !== false }]"
                                @click="toggleKlineMa(m)"
                            >{{ m }}</button>
                            <span class="ma-toggle-hint">{{ t('detail.crosshairHint') }}</span>
                        </div>
                        <!-- 时间范围快捷按钮 -->
                        <div class="flex-gap-4-mt8-center" v-if="stockKlineLoaded">
                            <el-button size="small" @click="zoomKlineRange(22)">{{ t('detail.range1M') }}</el-button>
                            <el-button size="small" @click="zoomKlineRange(66)">{{ t('detail.range3M') }}</el-button>
                            <el-button size="small" @click="zoomKlineRange(126)">{{ t('detail.range6M') }}</el-button>
                            <el-button size="small" @click="zoomKlineRange(0)">{{ t('detail.rangeAll') }}</el-button>
                        </div>
                        <div v-if="klineLoading" class="kline-loading">
                            <el-icon class="is-loading"><Loading /></el-icon> {{ t('detail.loadingKline') }}
                        </div>
                        <div v-if="!stockKlineLoaded && !klineLoading" class="kline-placeholder">
                            <div class="text-base-tertiary">{{ t('detail.clickToLoadKline') }}</div>
                        </div>
                    </div>

                    <div class="section-title">{{ t('detail.strategyHoldings') }}</div>
                    <div v-for="h in stockDetail.history" :key="h.strategy" class="hold-item">
                        <span class="hold-name">{{ h.strategy_name }}</span>
                        <span class="hold-days">{{ fmtHoldDays(h) }}</span>
                    </div>
                    </div>  <!-- close kline tab -->

                    <!-- Tab: AI智能评估 -->
                    <div v-if="stockDetailTab === 'ai'">
                        <div v-if="aiResult" class="card mb-4">
                            <div class="card-title m-0-0-16 ai-eval-head">
                                <span>{{ t('detail.evalTitle') }}</span>
                                <!-- v3.15 (15.3): 模型信息展示 -->
                                <span v-if="aiResult.model_used" class="ai-result-meta" title="模型"><qc-icon name="brain" :size="13" /> {{ aiResult.model_used }}</span>
                                <span v-if="aiResult.model_provider" class="ai-result-meta" title="厂商">{{ aiResult.model_provider }}</span>
                                <span v-if="aiResult.result && aiResult.result.provider && aiResult.result.provider !== (aiResult.model_provider || '')" class="ai-result-meta" title="引擎">{{ aiResult.result.provider }}</span>
                                <span v-if="aiResult.llm_latency_ms" class="ai-result-meta" title="LLM 延迟"><qc-icon name="zap" :size="13" /> {{ aiResult.llm_latency_ms }}ms</span>
                                <span v-if="aiResult.from_cache || (aiResult.llm_latency_ms === 0 && !aiResult.model_used)" class="ai-result-meta" title="命中缓存">{{ t('detail.cachedResult') }}</span>
                                <!-- v7.16 FR-8: rubric 元数据透明化 -->
                                <span v-if="aiResult.result && aiResult.result.meta && aiResult.result.meta.rubric_version" class="ai-result-meta" title="评分口径">口径 {{ aiResult.result.meta.rubric_version }}</span>
                                <span v-if="aiResult.result && aiResult.result.meta && aiResult.result.meta.confidence" class="ai-result-meta" title="置信度">置信度 {{ aiResult.result.meta.confidence }}</span>
                                <span class="flex-1"></span>
                                <el-button size="small" @click="copyAiReport">{{ t('detail.copyReport') }}</el-button>
                                <el-button size="small" type="primary" @click="doAiEvaluate" :loading="aiLoading">{{ t('detail.reevaluate') }}</el-button>
                            </div>
                            <div class="flex-c-gap-24-mb20-wrap">
                                <div class="ring-box">
                                    <svg class="rotate-90" viewBox="0 0 100 100">
                                        <circle cx="50" cy="50" r="42" fill="none" stroke="var(--border-light)" stroke-width="8"/>
                                        <circle class="transition-08" cx="50" cy="50" r="42" fill="none" :stroke="levelRingColor" stroke-width="8" stroke-linecap="round" :stroke-dasharray="(aiResult.result.total_score/100)*264+' 264'"/>
                                    </svg>
                                    <div class="ring-center-text">
                                        <div class="ring-value">{{ fmtNum(aiResult.result.total_score, 1) }}</div>
                                        <div class="text-xs-tertiary">{{ t('detail.scoreUnit') }}</div>
                                    </div>
                                </div>
                                <div class="flex-1-min180">
                                    <div class="text-xl-bold-primary-mb8">{{ aiResult.result.level }}</div>
                                    <div class="text-md-secondary-lh">{{ aiResult.result.detailed_report || '' }}</div>
                                    <!-- 6.4.1 (FR-642d): 输入数据陈旧标注 — 后端随结果返回，不可折叠隐藏 -->
                                    <div class="qc-stale-note" v-if="aiResult.result.data_stale_note">
                                        <qc-icon name="alert-triangle" :size="13" /> {{ aiResult.result.data_stale_note }}
                                    </div>
                                    <!-- 评估历史对比 -->
                                    <div class="inline-chip" v-if="evalHistoryComparison">
                                        <qc-icon name="trending-up" :size="13" /> 上次{{ fmtNum(evalHistoryComparison.prevScore, 1) }}分 → 本次{{ fmtNum(evalHistoryComparison.currScore, 1) }}分
                                        <span :style="{color:evalHistoryComparison.diff>0?'var(--el-success)':evalHistoryComparison.diff<0?'var(--el-danger)':'var(--text-tertiary)'}">
                                            {{ evalHistoryComparison.diff>0?'↑':evalHistoryComparison.diff<0?'↓':'→' }}{{ fmtNum(Math.abs(evalHistoryComparison.diff), 1) }}
                                        </span>
                                    </div>
                                    <!-- 操作检查清单 -->
                                    <div class="meta-tags" v-if="checklistItems.length">
                                        <span class="text-xs-secondary" v-for="c in checklistItems" :key="c.label"><qc-icon :name="c.icon" :size="13" /> {{ c.label }}</span>
                                    </div>
                                </div>
                            </div>
                            <div class="panel-card">
                                <div class="panel-title"><qc-icon name="search-check" :size="14" /> 九维度评分</div>
                                <div class="flex-c-gap-10-mb6" v-for="(score,name) in aiResult.result.dimensions" :key="name">
                                    <span class="dim-label">{{ name }}</span>
                                    <div class="dim-track">
                                        <div :style="{width:score+'%',height:'100%',background:score>=70?'var(--bar-fill-ok)':score>=50?'var(--bar-fill-warn)':'var(--bar-fill-bad)',borderRadius:'6px',transition:'width 0.5s'}"></div>
                                    </div>
                                    <span class="dim-value" :style="{color:score>=70?'var(--success-text)':score>=50?'var(--warning-text)':'var(--danger-text)'}">{{ fmtNum(score, 0) }}</span>
                                </div>
                            </div>
                            <div class="ai-eval-grid grid-3col-gap12">
                                <div class="factor-card-success">
                                    <div class="factor-title-success">▸ 优势</div>
                                    <div class="detail-text-primary" v-for="s in (aiResult?.result?.analysis?.strengths || [])" :key="s">• {{ s }}</div>
                                    <div class="muted-sm" v-if="!(aiResult?.result?.analysis?.strengths || []).length">-</div>
                                </div>
                                <div class="factor-card-gold">
                                    <div class="factor-title-gold"><qc-icon name="alert-triangle" :size="14" /> 风险</div>
                                    <div class="detail-text-primary" v-for="w in (aiResult?.result?.analysis?.weaknesses || [])" :key="w">• {{ w }}</div>
                                    <div class="muted-sm" v-if="!(aiResult?.result?.analysis?.weaknesses || []).length">-</div>
                                </div>
                                <div class="factor-card-info">
                                    <div class="factor-title-info"><qc-icon name="lightbulb" :size="14" /> 建议</div>
                                    <div class="detail-text-primary" v-for="s in (aiResult?.result?.analysis?.suggestions || [])" :key="s">• {{ s }}</div>
                                    <div class="muted-sm" v-if="!(aiResult?.result?.analysis?.suggestions || []).length">-</div>
                                </div>
                            </div>
                            <!-- 信号归因条 -->
                            <div class="factor-note-box" v-if="aiResult.result.signal_attribution">
                                <div class="panel-title-mb8"><qc-icon name="bar-chart-3" :size="14" /> 信号归因</div>
                                <div class="flex-gap-8-wrap">
                                    <span class="chip-info" v-if="aiResult.result.signal_attribution.technical">技术面 {{ fmtPct(aiResult.result.signal_attribution.technical, 0) }}{{ aiResult.result.signal_attribution.technical_driver ? ' · '+aiResult.result.signal_attribution.technical_driver : '' }}</span>
                                    <span class="chip-success" v-if="aiResult.result.signal_attribution.fundamentals">基本面 {{ fmtPct(aiResult.result.signal_attribution.fundamentals, 0) }}{{ aiResult.result.signal_attribution.fundamental_driver ? ' · '+aiResult.result.signal_attribution.fundamental_driver : '' }}</span>
                                    <span class="gold-chip" v-if="aiResult.result.signal_attribution.capital_flow">资金面 {{ fmtPct(aiResult.result.signal_attribution.capital_flow, 0) }}{{ aiResult.result.signal_attribution.capital_flow_driver ? ' · '+aiResult.result.signal_attribution.capital_flow_driver : '' }}</span>
                                    <span class="gold-chip" v-if="!aiResult.result.signal_attribution.capital_flow && aiResult.result.signal_attribution.market_sentiment">资金面 {{ fmtPct(aiResult.result.signal_attribution.market_sentiment, 0) }}</span>
                                </div>
                                <div class="text-sm-secondary-mt6" v-if="aiResult.result.signal_attribution.strongest_bullish">
                                    <span class="color-success">●</span> 最强看多: {{ aiResult.result.signal_attribution.strongest_bullish }}
                                    <span class="ml-12" v-if="aiResult.result.signal_attribution.strongest_bearish"><qc-icon name="trending-down" :size="13" /> 最强看空: {{ aiResult.result.signal_attribution.strongest_bearish }}</span>
                                </div>
                            </div>
                            <!-- 狙击点卡片 -->
                            <div class="grid-3col-gap10-mt12" v-if="aiResult.result.analysis?.sniper_points">
                                <div class="factor-mini-info">
                                    <div class="text-xs-tertiary-mb4"><qc-icon name="target" :size="13" /> 理想买入</div>
                                    <div class="factor-mini-val-info">{{ fmtNum(aiResult.result.analysis.sniper_points.ideal_buy) }}</div>
                                </div>
                                <div class="factor-mini-danger">
                                    <div class="text-xs-tertiary-mb4"><qc-icon name="octagon-x" :size="13" /> 止损</div>
                                    <div class="factor-mini-val-danger">{{ fmtNum(aiResult.result.analysis.sniper_points.stop_loss) }}</div>
                                </div>
                                <div class="factor-mini-success">
                                    <div class="text-xs-tertiary-mb4"><qc-icon name="flag" :size="13" /> 目标</div>
                                    <div class="factor-mini-val-success">{{ fmtNum(aiResult.result.analysis.sniper_points.take_profit) }}</div>
                                </div>
                            </div>
                            <!-- 仓位建议 -->
                            <div class="grid-2col-gap10-mt12" v-if="aiResult.result.analysis?.position_advice">
                                <div class="panel-box">
                                    <div class="text-xs-tertiary-mb4"><qc-icon name="user" :size="13" /> 空仓者</div>
                                    <div class="text-sm-primary">{{ aiResult.result.analysis.position_advice.no_position }}</div>
                                </div>
                                <div class="panel-box">
                                    <div class="text-xs-tertiary-mb4"><qc-icon name="package" :size="13" /> 持仓者</div>
                                    <div class="text-sm-primary">{{ aiResult.result.analysis.position_advice.has_position }}</div>
                                </div>
                            </div>
                            <!-- 数据质量提示 -->
                            <div class="factor-empty-note" v-if="aiResult.result.data_quality_note">
                                <qc-icon name="clipboard-list" :size="14" /> {{ aiResult.result.data_quality_note }}
                            </div>
                            <!-- v7.16 FR-8: AI 免责同屏可见 -->
                            <div class="qc711-note qc-disclaimer" style="font-size:var(--qc-font-size-xs);opacity:.8">{{ t('common.disclaimer') }} AI 可能出错，请独立核实。</div>
                        </div>
                        <div class="text-center-tertiary-pad40" v-else>
                            <div class="text-3xl-mb12"><qc-icon name="bot" :size="36" /></div>
                            <div v-if="aiResult">
                                <div class="mb-8">最近评估：{{ aiResult.result.level }}</div>
                                <div class="text-sm"><qc-icon name="clock" :size="13" /> {{ (lastEvalTime || aiResult.evaluate_time || '').split('T')[0] }} {{ ((lastEvalTime || aiResult.evaluate_time || '').split('T')[1] || '').split('.')[0] }}</div>
                            </div>
                            <div v-else>{{ t('detail.noEvalYet') }}</div>
                        </div>
                    </div>  <!-- close ai tab -->

                    <!-- Tab: AI 问股对话 -->
                    <div v-if="stockDetailTab === 'chat'">
                        <div class="card mb-12">
                            <div class="card-title m-0-0-12"><qc-icon name="message-circle" :size="14" /> AI 智能问股</div>
                            <!-- 6.4.4 (FR-650 第 1 条): 上下文带入 — 默认带标的与当日关键数据, 可一键清除 -->
                            <div class="qc-chat-context" v-if="stockChatContext">
                                <qc-icon name="crosshair" :size="12" />
                                <span class="qc-chat-context-text">{{ stockChatContext }}</span>
                                <el-button link size="small" @click="clearStockChatContext" title="清除上下文">清除</el-button>
                            </div>
                            <!-- Quick prompts -->
                            <div class="flex-wrap-gap-6-mb12">
                                <el-button size="small" @click="askStockQuick('trend')"><qc-icon name="trending-up" :size="13" /> 趋势分析</el-button>
                                <el-button size="small" @click="askStockQuick('fundamental')"><qc-icon name="bar-chart-3" :size="13" /> 基本面</el-button>
                                <el-button size="small" @click="askStockQuick('comprehensive')"><qc-icon name="search-check" :size="13" /> 综合分析</el-button>
                                <!-- 6.4.4 (FR-650 第 2 条): 详情页 8 条快捷问法一键发出 -->
                                <el-button v-for="qa in stockChatQuickAsks" :key="qa.label" size="small" @click="askStockQuick(qa.text)">{{ qa.label }}</el-button>
                            </div>
                            <!-- Chat messages -->
                            <!-- v3.16 (16.8): 历史消息惰性加载提示 -->
                            <div class="text-center-tertiary-pad12" v-if="stockChatLoading && stockChatMessages.length === 0"><qc-icon name="loader" :size="14" /> 加载历史消息中...</div>
                            <div class="scroll-300" v-else-if="stockChatMessages.length> 0">
                                <div class="mb-10" v-for="(msg, mi) in stockChatMessages" :key="mi">
                                    <div class="text-right" v-if="msg.role==='user'">
                                        <span class="chat-bubble-user">{{ msg.content }}</span>
                                    </div>
                                    <div class="flex-gap-6" v-else>
                                        <span><qc-icon name="bot" :size="16" /></span>
                                        <div class="chat-scroll" v-html="renderMarkdown(msg.content)"></div>
                                    </div>
                                </div>
                            </div>
                            <!-- Input -->
                            <div class="flex-gap-8">
                                <el-input class="flex-1" v-model="stockChatInput" placeholder="输入问题，如：这股趋势怎么样" @keyup.enter="askStockSend" size="small"/>
                                <el-button type="primary" size="small" @click="askStockSend" :loading="stockChatLoading">发送</el-button>
                            </div>
                            <div class="text-xs-danger-mt6" v-if="stockChatError">{{ stockChatError }}</div>
                            <!-- 6.4.4 (FR-650 第 3 条): 用了哪些数据 — 工具调用摘要可展开 -->
                            <el-collapse v-if="stockChatToolData" class="qc-chat-tools mt-8">
                                <el-collapse-item title="本次回答用了哪些数据" name="tools">
                                    <div class="qc-chat-tool-row" v-for="(v, k) in stockChatToolData" :key="k">
                                        <span class="qc-chat-tool-key">{{ k }}</span>
                                        <span class="qc-chat-tool-val">{{ typeof v === 'boolean' ? (v ? '可用' : '不可用') : (Array.isArray(v) ? v.join('、') : v) }}</span>
                                    </div>
                                </el-collapse-item>
                            </el-collapse>
                        </div>
                    </div>  <!-- close chat tab -->

                    <!-- Tab: 多因子体检 -->
                    <div v-if="stockDetailTab === 'factor'">
                        <!-- V5.3.0 (T-5.3.1.2): 收敛为统一状态面板 -->
                        <qc-state-panel v-if="factorLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="factorError || !factorGroups.length" type="empty" icon="dna" :title="t('detail.factorEmpty')" action-text="重试" action-key="refresh" @retry="loadFactorPanel"></qc-state-panel>
                        <div v-else>
                            <div v-if="factorSummary && factorSummary.available" class="factor-summary">
                                <span class="factor-summary-count">{{ t('detail.factorCount', { count: factorSummary.available }) }}</span>
                                <span v-if="factorSummary.categories && factorSummary.categories.length" class="factor-summary-cats">{{ factorSummary.categories.join(' / ') }}</span>
                            </div>
                            <!-- v3.18 (FR-3.18.7): 因子有效性 IC/IR 标注 (数据不可达优雅降级) -->
                            <div v-if="factorIc !== null" class="factor-summary">
                                <span class="factor-summary-count">因子有效性</span>
                                <template v-if="Object.keys(factorIc).length">
                                    <span v-for="(r, fk) in factorIc" :key="fk" class="factor-summary-cats">{{ fk }}: {{ factorIcGrade(r) }}</span>
                                </template>
                                <span v-else class="factor-summary-cats">数据不可达</span>
                            </div>
                            <div v-for="g in factorGroups" :key="g.category" class="factor-group">
                                <div class="factor-group-title">{{ g.category }}</div>
                                <div class="factor-grid">
                                    <div v-for="f in g.items" :key="f.key" class="factor-card">
                                        <div class="factor-label">{{ f.label }}</div>
                                        <div class="factor-value-row">
                                            <span class="factor-value">{{ f.value != null ? f.value : '—' }}<span v-if="f.unit" class="factor-unit">{{ f.unit }}</span></span>
                                            <span v-if="f.semantic" class="factor-semantic" :class="factorSemClass(f.semantic)">{{ f.semantic }}</span>
                                            <span v-else class="factor-semantic factor-sem-none">{{ t('detail.factorNoData') }}</span>
                                        </div>
                                        <div v-if="f.percentile != null" class="factor-percentile">{{ t('detail.factorPercentile', { pct: Math.round(f.percentile * 100) }) }}</div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>  <!-- close factor tab -->
                    <div v-if="stockDetailTab === 'performance'">
                        <!-- V5.3.10: 业绩预告/快报 (sxsc forecast/express) -->
                        <qc-state-panel v-if="perfLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="perfError" type="empty" icon="bar-chart" :title="t('detail.perfEmpty')" action-text="重试" action-key="refresh" @retry="loadPerformance"></qc-state-panel>
                        <div v-else-if="perfForecast.length || perfExpress.length">
                            <div v-if="perfForecast.length" class="perf-block">
                                <div class="perf-block-title">{{ t('detail.perfForecast') }}</div>
                                <el-table :data="perfForecast" size="small" border>
                                    <el-table-column prop="ann_date" :label="t('detail.perfAnnDate')" width="100"></el-table-column>
                                    <el-table-column prop="end_date" :label="t('detail.perfEndDate')" width="100"></el-table-column>
                                    <el-table-column prop="type" :label="t('detail.perfType')" width="80"></el-table-column>
                                    <el-table-column :label="t('detail.perfChange')">
                                        <template #default="{ row }">
                                            <span v-if="row.p_change_min != null">{{ row.p_change_min }}% ~ {{ row.p_change_max }}%</span>
                                            <span v-else>—</span>
                                        </template>
                                    </el-table-column>
                                    <el-table-column :label="t('detail.perfNetProfit')">
                                        <template #default="{ row }">
                                            <span v-if="row.net_profit_min != null">{{ fmtY(row.net_profit_min) }} ~ {{ fmtY(row.net_profit_max) }}</span>
                                            <span v-else>—</span>
                                        </template>
                                    </el-table-column>
                                </el-table>
                            </div>
                            <div v-if="perfExpress.length" class="perf-block">
                                <div class="perf-block-title">{{ t('detail.perfExpress') }}</div>
                                <el-table :data="perfExpress" size="small" border>
                                    <el-table-column prop="ann_date" :label="t('detail.perfAnnDate')" width="100"></el-table-column>
                                    <el-table-column prop="end_date" :label="t('detail.perfEndDate')" width="100"></el-table-column>
                                    <el-table-column prop="revenue" :label="t('detail.perfRevenue')">
                                        <template #default="{ row }"><span v-if="row.revenue != null">{{ fmtY(row.revenue) }}</span><span v-else>—</span></template>
                                    </el-table-column>
                                    <el-table-column prop="n_income" :label="t('detail.perfIncome')">
                                        <template #default="{ row }"><span v-if="row.n_income != null">{{ fmtY(row.n_income) }}</span><span v-else>—</span></template>
                                    </el-table-column>
                                </el-table>
                            </div>
                        </div>
                        <qc-state-panel v-else type="empty" icon="bar-chart" :title="t('detail.perfEmpty')" action-text="刷新数据" action-key="refresh"></qc-state-panel>
                    </div>

                    <!-- v7.11 (FR-7.11-6): 五维分析报告 — 技术/资金/基本/板块/事件, 缺维不猜分 -->
                    <div v-if="stockDetailTab === 'report'">
                        <qc-stock-report :symbol="stockDetail.stock || ''" :name="stockDetail.name || ''"></qc-stock-report>
                    </div>
                </div>
            </div>
        </el-dialog>
    `,
    setup() {
      const state = inject('qcState');
      if (!state) return {};
      // v3.15 (15.3): 诚实进度 — 阶段文案由 aiEvalStage 映射, 非假定时器
      const STAGE_TEXT = {
        fetching: '正在获取行情数据',
        calculating: '正在计算评分',
        analyzing: '正在生成分析报告',
        done: '评估完成',
      };
      const aiStageText = computed(() => STAGE_TEXT[state.aiEvalStage.value] || '');
      // v3.15 (15.3): 评分环颜色按等级映射主题变量（暗色可用）
      const levelRingColor = computed(() => {
        const lv = state.aiResult && state.aiResult.value && state.aiResult.value.result && state.aiResult.value.result.level;
        if (!lv) return 'var(--color-primary)';
        if (lv === '强烈推荐' || lv === '推荐') return 'var(--success-text)';
        if (lv === '谨慎推荐') return 'var(--warning-text)';
        if (lv === '中性' || lv === '观望') return 'var(--text-secondary)';
        if (lv === '评估失败' || lv === '无可用模型') return 'var(--danger-text)';
        return 'var(--color-primary)';
      });
      // v3.15 (15.3): 复制报告 — detailed_report + 九维度评分
      function _copyFallback(text) {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
      }
      async function copyAiReport() {
        const r = state.aiResult && state.aiResult.value;
        if (!r || !r.result) return;
        const dims = r.result.dimensions || {};
        const dimText = Object.entries(dims).map(([k, v]) => `${k} ${Math.round(v)}分`).join('\n');
        const text = `【AI 智能评估】${r.result.level || ''} ${r.result.total_score != null ? r.result.total_score : '—'}分\n` +
          `模型：${r.model_used || r.result.provider || '—'}\n\n` +
          `${r.result.detailed_report || ''}\n\n九维度评分：\n${dimText || '无'}`;
        try {
          await navigator.clipboard.writeText(text);
          ElementPlus.ElMessage.success('报告已复制到剪贴板');
        } catch (e) {
          try { _copyFallback(text); ElementPlus.ElMessage.success('报告已复制到剪贴板'); }
          catch (e2) { ElementPlus.ElMessage.error('复制失败，请手动复制'); }
        }
      }
      // v3.17 (FR-3.17.3): 多因子体检面板 — 按 category 分组展示因子 + 语义色标注
      // 语义色惯例：偏低=绿(低估/便宜)、中性=灰、偏高=红（与 AI 评估优势/风险配色一致）
      const factorLoading = ref(false);
      const factorError = ref(false);
      const factorSummary = ref(null);
      const factorGroups = ref([]);
      const FACTOR_SEM_CLASS = { '偏低': 'factor-sem-low', '中性': 'factor-sem-mid', '偏高': 'factor-sem-high' };
      function factorSemClass(sem) {
        return FACTOR_SEM_CLASS[sem] || 'factor-sem-none';
      }
      async function loadFactorPanel() {
        const code = state.stockDetail.value && state.stockDetail.value.stock;
        if (!code) return;
        factorLoading.value = true;
        factorError.value = false;
        factorGroups.value = [];
        factorSummary.value = null;
        try {
          const q = state.selectedDate.value ? `?date=${state.selectedDate.value}` : '';
          const data = await fetch(`/api/calendar/stock/${code}/factors${q}`).then(r => r.json());
          const list = (data && Array.isArray(data.factors)) ? data.factors : [];
          const groups = [];
          const seen = {};
          list.forEach(f => {
            if (!seen[f.category]) {
              seen[f.category] = { category: f.category, items: [] };
              groups.push(seen[f.category]);
            }
            seen[f.category].items.push(f);
          });
          factorGroups.value = groups;
          factorSummary.value = (data && data.summary) || null;
        } catch (e) {
          factorError.value = true;
        } finally {
          factorLoading.value = false;
        }
      }
      // 切到"多因子体检"Tab 时惰性加载（每次进入拉取最新，避免陈旧数据）
      watch(state.stockDetailTab, (tab) => {
        if (tab === 'factor' && state.stockDetail.value && state.stockDetailVisible.value) {
          loadFactorPanel();
          loadFactorIc();
        }
      });
      // v3.18 (FR-3.18.7): 因子有效性 IC/IR (数据不可达优雅降级为空)
      const factorIc = ref(null);
      async function loadFactorIc() {
        try {
          const data = await fetch('/api/market/factor-ic').then(r => r.json());
          factorIc.value = (data && data.success && data.data) ? data.data : {};
        } catch (e) {
          factorIc.value = {};
        }
      }
      function factorIcGrade(r) {
        if (!r || !r.n5) return '—';
        const icir = (r.n5.icir != null) ? 'ICIR ' + r.n5.icir : 'ICIR —';
        return r.n5.grade + ' (' + icir + ')';
      }
// V5.3.10: 业绩预告/快报 (sxsc forecast/express) — 组件内自管理
      const perfLoading = ref(false);
      const perfError = ref(false);
      const perfForecast = ref([]);
      const perfExpress = ref([]);
      function fmtY(v) {
        if (v == null) return '—';
        const n = Number(v);
        if (Number.isNaN(n)) return '—';
        if (Math.abs(n) >= 1e8) return (n / 1e8).toFixed(2) + '亿';
        if (Math.abs(n) >= 1e4) return (n / 1e4).toFixed(1) + '万';
        return String(n);
      }
      async function loadPerformance() {
        const code = state.stockDetail && state.stockDetail.value && state.stockDetail.value.stock;
        if (!code) return;
        perfLoading.value = true;
        perfError.value = false;
        try {
          const res = await fetch('/api/market/performance/' + encodeURIComponent(code)).then(r => r.json());
          if (res && res.success) {
            perfForecast.value = res.forecast || [];
            perfExpress.value = res.express || [];
          } else {
            perfError.value = true;
          }
        } catch (e) {
          perfError.value = true;
        } finally {
          perfLoading.value = false;
        }
      }
      watch(state.stockDetailTab, (tab) => {
        if (tab === 'performance') loadPerformance();
      });
      // V5.4.1 (R3): 自选/入池状态 + 入池历史 (重点跟踪弹窗信息, FR-5.4.9)
      const poolInfo = ref(null);
      async function loadPoolInfo() {
        const code = state.stockDetail && state.stockDetail.value && state.stockDetail.value.stock;
        if (!code) { poolInfo.value = null; return; }
        try {
          const res = await fetch('/api/focus/stock/' + encodeURIComponent(code) + '/pool').then(r => r.json());
          poolInfo.value = (res && res.success && res.data) ? res.data : null;
        } catch (e) {
          poolInfo.value = null;
        }
      }
      // 弹窗打开/切换股票时加载池状态 (弹窗复用, 每次打开刷新)
      watch(() => state.stockDetail && state.stockDetail.value && state.stockDetail.value.stock, (code) => {
        if (code && state.stockDetailVisible.value) loadPoolInfo();
        else poolInfo.value = null;
      });
      watch(() => state.stockDetailVisible.value, (vis) => {
        if (vis) loadPoolInfo();
        else poolInfo.value = null;
      });
      // v7.17 (FR-401 / D-04): 持仓天数缺失时曾直接插值, 界面出现「策略持仓 undefined 天」。
      // 统一走 fmt 层: 缺失输出 '—' (不带单位), 有值才走 i18n 模板, 保证中英日韩文案一致。
      function fmtHoldDays(h) {
        var F = window.QuantFmt || {};
        var n = h && h.hold_count;
        if (typeof F.isNil === 'function' && F.isNil(n)) return F.EMPTY || '\u2014';
        var i18n = window.__quantModules && window.__quantModules.i18n;
        if (i18n && typeof i18n.t === 'function') return i18n.t('detail.holdDays', { days: n });
        return n + ' \u5929';
      }

      // v7.17 (FR-401 / D-04): 「策略持仓 undefined 天」的真正来源是 detail.subtitle 直插 total_days。
      // 缺失时输出 '—' (不拼单位), 有值才走 i18n 模板。
      function fmtTotalDays() {
        var F = window.QuantFmt || {};
        var n = state.stockDetail && state.stockDetail.value ? state.stockDetail.value.total_days : null;
        if (typeof F.isNil === 'function' && F.isNil(n)) return F.EMPTY || '\u2014';
        var i18n = window.__quantModules && window.__quantModules.i18n;
        if (i18n && typeof i18n.t === 'function') return i18n.t('detail.subtitle', { days: n });
        return '\u7b56\u7565\u6301\u4ed3 ' + n + ' \u5929';
      }

      // v7.39 (FR-13): 行情卡 6+4 两行重排 — 指标合并同卡、不可用即隐藏、daily_data 缺失只留空态条
      function _qFixed(v, digits) {
        if (v === null || v === undefined || v === '') return '';
        const n = Number(v);
        return Number.isNaN(n) ? '' : n.toFixed(digits);
      }
      const hasDailyQuote = computed(() => {
        const d = state.stockDetail && state.stockDetail.value;
        return !!(d && d.daily_data);
      });
      const quoteEmptyReason = computed(() => {
        const sd = state.selectedDate && state.selectedDate.value;
        return (sd ? sd + ' · ' : '') + state.t('detail.quoteEmptyReason');
      });
      const quoteTodayCards = computed(() => {
        const tt = state.t;
        const detail = (state.stockDetail && state.stockDetail.value) || {};
        const d = detail.daily_data || null;
        if (!d) return [];
        const sum = (state.stockQuoteSummary && state.stockQuoteSummary.value) || null;
        const ma = detail.ma_data || {};
        const cards = [];
        const close = _qFixed(d.close, 2);
        const pct = _qFixed(d.pct_chg, 2);
        if (close) {
          cards.push({
            key: 'price', label: tt('detail.lastPrice'), value: close,
            sub: pct ? (Number(d.pct_chg) >= 0 ? '+' : '') + pct + '%' : '',
            subTone: pct ? (Number(d.pct_chg) >= 0 ? 'is-up' : 'is-down') : '',
          });
        }
        const high = _qFixed(d.high, 2);
        const low = _qFixed(d.low, 2);
        if (high || low) {
          cards.push({ key: 'highLow', label: tt('detail.highLow'), value: (high || '—') + ' / ' + (low || '—') });
        }
        const vol = _qFixed(d.vol, 0);
        const amount = sum && sum.amount_yi != null ? _qFixed(sum.amount_yi, 2) : '';
        if (vol || amount) {
          const volText = vol ? Math.round(Number(vol) / 10000).toLocaleString() + '万' : '';
          const amtText = amount ? amount + '亿' : '';
          cards.push({ key: 'volAmount', label: tt('detail.volAmount'), value: [volText, amtText].filter(Boolean).join(' / ') });
        }
        const turn = _qFixed(d.turnover_rate, 2);
        const amp = (d.high != null && d.low != null && d.pre_close)
          ? _qFixed((Number(d.high) - Number(d.low)) / Number(d.pre_close) * 100, 2) : '';
        if (turn || amp) {
          cards.push({ key: 'turnAmp', label: tt('detail.turnoverAmp'),
            value: (turn ? turn + '%' : '—') + ' / ' + (amp ? amp + '%' : '—') });
        }
        if (sum && sum.total_mv_yi != null) {
          cards.push({ key: 'totalMv', label: tt('detail.totalMv'),
            value: sum.total_mv_text || (_qFixed(sum.total_mv_yi, 2) + '亿') });
        }
        const dev = (ma.ma20 && d.close != null)
          ? _qFixed((Number(d.close) - Number(ma.ma20)) / Number(ma.ma20) * 100, 2) : '';
        if (dev) {
          cards.push({ key: 'ma20', label: tt('detail.ma20Dev'),
            value: (Number(dev) >= 0 ? '+' : '') + dev + '%',
            sub: 'MA20 ' + _qFixed(ma.ma20, 2),
            tone: Number(dev) >= 0 ? 'is-up' : 'is-down' });
        }
        return cards;
      });
      const quoteRangeCards = computed(() => {
        const tt = state.t;
        const sum = (state.stockQuoteSummary && state.stockQuoteSummary.value) || null;
        if (!sum || !sum.changes) return [];
        const defs = [['week', 'detail.chgWeek'], ['month', 'detail.chgMonth'],
                      ['quarter', 'detail.chgQuarter'], ['year', 'detail.chgYear']];
        const out = [];
        defs.forEach(function (p) {
          const v = sum.changes[p[0]];
          if (v === null || v === undefined) return;
          const text = (sum.changes_text && sum.changes_text[p[0]]) || _qFixed(v, 2) + '%';
          out.push({ key: p[0], label: tt(p[1]), value: text,
            tone: Number(v) >= 0 ? 'is-up' : 'is-down', title: tt(p[1]) + ' ' + text });
        });
        return out;
      });

      // v7.58 (FR-759-U08): 实时行情条 — 全局 store + 订阅生命周期 (打开/切股订, 关闭/卸载退订)
      const _rtStore = () => (window.__quantModules && window.__quantModules.realtimeQuotesStore) || null;
      const _rtDigits = (v) => { const n = Number(v); return isNaN(n) ? '' : n.toFixed(2); };
      const _rtCode = () => (state.stockDetail && state.stockDetail.value && state.stockDetail.value.stock) || '';
      const rtQuote = computed(() => { const st = _rtStore(); const code = _rtCode(); return st && code ? st.quote(code) : null; });
      const rtQuoteUp = computed(() => { const q = rtQuote.value; const n = q ? Number(q.change_pct) : NaN; return !isNaN(n) && n >= 0; });
      const rtQuotePriceText = computed(() => _rtDigits(rtQuote.value && rtQuote.value.price));
      const rtQuotePctText = computed(() => {
        const q = rtQuote.value; if (!q) return '';
        const n = Number(q.change_pct); if (isNaN(n)) return '';
        return (n > 0 ? '+' : '') + n.toFixed(2) + '%';
      });
      const rtQuoteVolText = computed(() => { const q = rtQuote.value; return (q && q.volume_ratio != null) ? _rtDigits(q.volume_ratio) : ''; });
      const rtQuoteRiseText = computed(() => { const q = rtQuote.value; return (q && q.rise_speed != null) ? _rtDigits(q.rise_speed) : ''; });
      const rtQuoteSignal = computed(() => {
        const st = _rtStore(); const code = _rtCode();
        const sig = st && code ? st.signal(code) : null;
        return sig ? sig.text : '';
      });
      const rtQuoteTimeText = computed(() => {
        const q = rtQuote.value; if (!q) return '';
        const ms = q.ts || q._srv || q._at; if (!ms) return '';
        const d = new Date(Number(ms) + 8 * 3600 * 1000);
        const p2 = (n) => (n < 10 ? '0' : '') + n;
        return '更新 ' + p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()) + ':' + p2(d.getUTCSeconds());
      });
      function _rtSyncSub() {
        const st = _rtStore(); if (!st) return;
        const vis = state.stockDetailVisible && state.stockDetailVisible.value;
        const code = vis && _rtCode();
        if (code) st.subscribe('stock-detail', [code]);
        else st.unsubscribe('stock-detail');
      }
      watch(() => state.stockDetailVisible && state.stockDetailVisible.value, _rtSyncSub);
      watch(_rtCode, _rtSyncSub, { immediate: true });
      if (typeof onUnmounted === 'function') {
        onUnmounted(() => { const st = _rtStore(); if (st) st.unsubscribe('stock-detail'); });
      }

      return { ...state, aiStageText, levelRingColor, copyAiReport, factorLoading, factorError, factorSummary, factorGroups, factorSemClass, loadFactorPanel, factorIc, loadFactorIc, factorIcGrade,
        perfLoading, perfError, perfForecast, perfExpress, fmtY, loadPerformance, poolInfo, loadPoolInfo, fmtHoldDays, fmtTotalDays,
        rtQuote, rtQuoteUp, rtQuotePriceText, rtQuotePctText, rtQuoteVolText, rtQuoteRiseText, rtQuoteSignal, rtQuoteTimeText,
        hasDailyQuote, quoteEmptyReason, quoteTodayCards, quoteRangeCards };
    },
  };
})();
