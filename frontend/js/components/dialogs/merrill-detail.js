// quant-calendar: MerrillDetailDialog 组件 (v3.11 / FR-3.11.2)
// 美林时钟阶段详情报告对话框 — 从 index.html 拆出独立组件。
// 状态经 inject('qcState') 共享（提供方：app-logic.js setup）。
// v7.38 (R6): 重排为「阶段判断 + 资产配置」两列首屏，历史轮次折叠，去掉与页面重复的多维评分。
(function () {
  const { inject, ref, watch, nextTick } = Vue;

  window.__quantComponents = window.__quantComponents || {};

  window.__quantComponents.MerrillDetailDialog = {
    name: 'qc-merrill-detail-dialog',
    // V5.19 (F5): 支持内嵌右栏工作区 (embedded=true → 渲染为普通块, 无遮罩/浮层/关闭按钮)
    // 与 stock-detail.js / index-detail.js 同模式 (见 layout.css 的 .qc-embedded-dialog 规则)
    props: {
      embedded: { type: Boolean, default: false },
    },
    template: `
        <el-dialog v-model="showMerrillDetail" custom-class="merrill-detail-dialog"
            title="阶段详情"
            width="800px" class="merrill-detail-dialog"
            :append-to-body="!embedded" :modal="!embedded" :show-close="!embedded"
            :close-on-click-modal="!embedded" :lock-scroll="!embedded"
            :class="{ 'qc-embedded-dialog': embedded }">
            <!-- 骨架屏加载 -->
            <div v-if="!merrillDetailData.name" class="skeleton-loader">
                <div class="skeleton-header"></div>
                <div class="skeleton-grid">
                    <div class="skeleton-item" v-for="i in 5" :key="i"></div>
                </div>
                <div class="skeleton-large"></div>
            </div>
            <!-- 完整内容 -->
            <div class="md-doc" v-else>
                <div class="merrill-detail-header" :style="{backgroundColor: merrillDetailData.bg_color, borderLeftColor: merrillDetailData.color}">
                    <div class="md-head-main">
                        <h2 class="merrill-title">{{ merrillDetailData.name }}</h2>
                        <p class="text-base-secondary-m0">{{ merrillDetailData.description }}</p>
                    </div>
                    <div class="stage-badge" :style="{backgroundColor: merrillDetailData.color}">
                        {{ merrillDetailData.criteria?.growth }} / {{ merrillDetailData.criteria?.inflation }}
                    </div>
                </div>
                <!-- 经济特征：全宽 chips，避免与两列抢高度 -->
                <div class="md-fact-row" v-if="merrillDetailData.characteristics && Object.keys(merrillDetailData.characteristics).length">
                    <span class="md-fact-label"><qc-icon name="bar-chart-3" :size="13" /> 经济特征</span>
                    <span class="md-char-chip" v-for="(value, key) in merrillDetailData.characteristics" :key="key">
                        <b>{{ getCharLabel(key) }}</b>{{ value }}
                    </span>
                </div>
                <!-- 首屏：阶段判断 + 资产配置 -->
                <div class="md-grid-2">
                    <section class="detail-section md-card">
                        <!-- 活跃阶段：实时进度 -->
                        <div v-if="merrillDetailData._isCurrent && merrillDetailData._currentTiming" class="md-block">
                            <div class="section-title"><qc-icon name="map-pin" :size="14" /> 当前周期实时进度</div>
                            <div class="md-stat-grid">
                                <div class="md-stat">
                                    <div class="md-stat-value">{{ merrillDetailData._currentTiming.current_stage_start_date || '—' }}</div>
                                    <div class="md-stat-label">周期起始日</div>
                                </div>
                                <div class="md-stat">
                                    <div class="md-stat-value">{{ merrillDetailData._currentTiming.duration_days }}天</div>
                                    <div class="md-stat-label">已持续</div>
                                </div>
                                <div class="md-stat">
                                    <div class="md-stat-value" :style="{color: merrillDetailData.color}">{{ merrillDetailData._currentTiming.maturity || '—' }}</div>
                                    <div class="md-stat-label">成熟度</div>
                                </div>
                                <div class="md-stat">
                                    <div class="md-stat-value">{{ merrillDetailData._currentTiming.predicted_end?.base || merrillDetailData._currentTiming.predicted_end || '—' }}</div>
                                    <div class="md-stat-label">预测结束日</div>
                                </div>
                            </div>
                            <div class="md-meta-line">
                                <span v-if="merrillDetailData._confidence">置信度：<b :style="{color: confidenceColor}">{{ merrillDetailData._confidence.level }}</b></span>
                                <span v-if="merrillDetailData._currentTiming.progress_percent > 0">进度：<b>{{ fmtPct(merrillDetailData._currentTiming.progress_percent) }}</b></span>
                                <span class="text-warning-semibold" v-if="merrillDetailData._nextPrediction?.next_stage">
                                    <qc-icon name="arrow-right" :size="13" /> →{{ merrillDetailData._nextPrediction.next_stage_name }} {{ (merrillDetailData._nextPrediction.transition_probability*100)?.toFixed(2) || 0 }}%
                                </span>
                            </div>
                            <div class="warning-banner" v-if="merrillDetailData._currentTiming.progress_percent> 80 && merrillDetailData._nextPrediction?.transition_probability> 0.15">
                                <b class="color-badge-warning"><qc-icon name="alert-triangle" :size="13" /> 周期切换预警</b>
                                <span class="color-secondary-ml8">
                                    当前{{ merrillDetailData.name }}已进入后期（{{ fmtPct(merrillDetailData._currentTiming.progress_percent) }}），
                                    预测下一阶段为<b class="color-warning">{{ merrillDetailData._nextPrediction.next_stage_name }}</b>
                                    （概率 {{ (merrillDetailData._nextPrediction.transition_probability*100)?.toFixed(2) || 0 }}%）
                                </span>
                            </div>
                        </div>

                        <!-- 非活跃阶段：最近一轮摘要 -->
                        <div v-else-if="merrillDetailData._lastPeriod" class="md-block">
                            <div class="section-title"><qc-icon name="calendar-days" :size="14" /> 最近一轮</div>
                            <div class="md-stat-grid">
                                <div class="md-stat">
                                    <div class="md-stat-value">{{ merrillDetailData._lastPeriod.start || '—' }}</div>
                                    <div class="md-stat-label">开始</div>
                                </div>
                                <div class="md-stat">
                                    <div class="md-stat-value">{{ merrillDetailData._lastPeriod.end || '—' }}</div>
                                    <div class="md-stat-label">结束</div>
                                </div>
                                <div class="md-stat">
                                    <div class="md-stat-value">{{ merrillDetailData._lastPeriod.duration || '—' }}</div>
                                    <div class="md-stat-label">持续</div>
                                </div>
                                <div class="md-stat">
                                    <div class="md-stat-value" :style="{color: merrillDetailData.color}">{{ merrillDetailData._lastPeriod.cycle_label || '—' }}</div>
                                    <div class="md-stat-label">周期</div>
                                </div>
                            </div>
                        </div>
                    </section>

                    <!-- 资产配置建议 -->
                    <section class="detail-section md-card">
                        <div class="section-title"><qc-icon name="wallet" :size="14" /> 资产配置建议</div>
                        <div class="md-asset-grid">
                            <div v-for="(info, asset) in merrillDetailData.allocation" :key="asset" class="md-asset">
                                <div class="md-asset-head">
                                    <span class="md-asset-name">{{ getAssetName(asset) }}</span>
                                    <span class="asset-rank" :style="{backgroundColor: getRankColor(info.rank)}">#{{ info.rank }}</span>
                                </div>
                                <div class="md-asset-advice">{{ info.advice }}</div>
                                <div class="md-asset-return" v-if="info.expected_return">预期收益 {{ info.expected_return }}</div>
                            </div>
                        </div>
                    </section>
                </div>

                <!-- 策略建议 -->
                <section class="detail-section md-card" v-if="merrillDetailData.strategy_mapping">
                    <div class="section-title"><qc-icon name="sliders-horizontal" :size="14" /> 策略建议</div>
                    <div class="md-strategy-grid">
                        <div class="md-strategy">
                            <div class="allocation-header"><qc-icon name="trophy" :size="14" /> 主推策略</div>
                            <div class="allocation-advice color-token-primary">{{ (merrillDetailData.strategy_mapping.primary || []).join(' · ') }}</div>
                        </div>
                        <div class="md-strategy">
                            <div class="allocation-header"><qc-icon name="pin" :size="14" /> 次选策略</div>
                            <div class="allocation-advice color-el-warning">{{ (merrillDetailData.strategy_mapping.secondary || []).join(' · ') }}</div>
                        </div>
                    </div>
                    <div class="note-box-sm">
                        <qc-icon name="lightbulb" :size="14" /> {{ merrillDetailData.strategy_mapping.rationale }}
                    </div>
                </section>

                <!-- 行业配置 + 历史统计 -->
                <div class="md-grid-2">
                    <section class="detail-section md-card">
                        <div class="section-title"><qc-icon name="factory" :size="14" /> 行业配置建议</div>
                        <div class="sector-list">
                            <div v-for="(advice, index) in merrillDetailData.sector_advice" :key="index" class="sector-item">
                                {{ advice }}
                            </div>
                        </div>
                    </section>
                    <section class="detail-section md-card">
                        <div class="section-title"><qc-icon name="scroll-text" :size="14" /> 历史统计</div>
                        <div class="md-stat-grid">
                            <div class="md-stat">
                                <div class="md-stat-value">{{ fmtNum(merrillDetailData.historical_stats?.avg_duration_months) }}个月</div>
                                <div class="md-stat-label">历史平均持续时间</div>
                            </div>
                            <div class="md-stat">
                                <div class="md-stat-value">{{ merrillDetailData.historical_stats?.stock_avg_return != null ? (merrillDetailData.historical_stats.stock_avg_return * 100).toFixed(2) + '%' : '—' }}</div>
                                <div class="md-stat-label">股票平均年化收益</div>
                            </div>
                            <div class="md-stat">
                                <div class="md-stat-value">{{ merrillDetailData.historical_stats?.bond_avg_return != null ? (merrillDetailData.historical_stats.bond_avg_return * 100).toFixed(2) + '%' : '—' }}</div>
                                <div class="md-stat-label">债券平均年化收益</div>
                            </div>
                            <div class="md-stat">
                                <div class="md-stat-value">{{ merrillDetailData.historical_stats?.best_sector }}</div>
                                <div class="md-stat-label">历史表现最佳板块</div>
                            </div>
                        </div>
                    </section>
                </div>

                <!-- 风险提示（合规内容，不折叠） -->
                <section class="detail-section md-card risk-section">
                    <div class="section-title"><qc-icon name="alert-triangle" :size="14" /> 风险提示</div>
                    <div class="risk-list">
                        <div v-for="(risk, index) in merrillDetailData.risks" :key="index" class="risk-item">
                            {{ risk }}
                        </div>
                    </div>
                </section>

                <!-- 更多：历史轮次 + 典型案例（默认收起，避免挤占首屏） -->
                <section class="detail-section md-card" v-if="(!merrillDetailData._isCurrent && merrillDetailData._history && merrillDetailData._history.length) || (merrillDetailData.case_studies && merrillDetailData.case_studies.length)">
                    <button type="button" class="md-collapse-toggle" @click="moreOpen = !moreOpen">
                        <span><qc-icon name="calendar-days" :size="14" /> 更多历史与案例</span>
                        <span class="md-collapse-action">{{ moreOpen ? '收起' : '展开' }}</span>
                    </button>
                    <div v-if="!moreOpen && merrillDetailData._lastPeriod" class="text-sm-tertiary">
                        最近一轮：{{ merrillDetailData._lastPeriod.start || '—' }} → {{ merrillDetailData._lastPeriod.end || '—' }}（{{ merrillDetailData._lastPeriod.duration || '—' }}）
                    </div>
                    <div v-show="moreOpen" class="md-history-list">
                        <div v-if="merrillDetailData._history && merrillDetailData._history.length" class="md-sub-title">
                            <qc-icon name="calendar-days" :size="14" /> 历史轮次（共 {{ merrillDetailData._history.length }} 轮）
                        </div>
                        <div class="merrill-dim-row" v-for="(h, hIdx) in (merrillDetailData._history || [])" :key="hIdx" :style="{borderLeftColor: merrillDetailData.color}">
                            <div class="flex-between-mb6">
                                <span class="text-base-semibold">
                                    <span class="stage-chip">{{ h.cycle_label || '—' }}</span>
                                    {{ h.start || '—' }} → {{ h.end || '—' }}
                                </span>
                                <span class="text-sm-secondary">{{ h.duration || '—' }}</span>
                            </div>
                            <div class="text-sm-secondary-lh">
                                <qc-icon name="key" :size="13" /> {{ h.trigger || '—' }}
                            </div>
                            <div class="flex-gap-10-mt6-xs" v-if="h.key_indicators && Object.keys(h.key_indicators).length">
                                <span v-if="h.key_indicators.gdp_growth">GDP {{ h.key_indicators.gdp_growth }}%</span>
                                <span v-if="h.key_indicators.cpi">CPI {{ h.key_indicators.cpi }}%</span>
                                <span v-if="h.key_indicators.pmi">PMI {{ h.key_indicators.pmi }}</span>
                                <span v-if="h.key_indicators.ppi">PPI {{ h.key_indicators.ppi }}%</span>
                            </div>
                        </div>
                        <div class="md-sub-title" v-if="merrillDetailData.case_studies && merrillDetailData.case_studies.length">
                            <qc-icon name="book-open" :size="14" /> 典型历史案例
                        </div>
                        <div class="case-list" v-if="merrillDetailData.case_studies && merrillDetailData.case_studies.length">
                            <div v-for="(cs, index) in merrillDetailData.case_studies" :key="index" class="case-item">
                                <qc-icon name="pin" :size="13" /> {{ cs }}
                            </div>
                        </div>
                    </div>
                </section>
                <div v-else-if="!merrillDetailData._isCurrent" class="text-sm-tertiary">暂无历史轮次记录</div>
            </div>

            <template #footer v-if="!embedded">
                <span class="text-xs-tertiary">美林时钟仅供参考，不构成投资建议</span>
                <el-button size="small" @click="showMerrillDetail = false">关闭</el-button>
            </template>
        </el-dialog>
    `,
    setup() {
      const state = inject('qcState');
      const moreOpen = ref(false);
      // 每次打开详情都回到“收起”态并回到顶部，避免上一个阶段的展开/滚动位置串台
      if (state && state.showMerrillDetail) {
        watch(() => state.showMerrillDetail.value, (val) => {
          if (!val) return;
          moreOpen.value = false;
          nextTick(() => {
            const body = document.querySelector('.el-dialog.merrill-detail-dialog .el-dialog__body');
            if (body) body.scrollTop = 0;
          });
        });
      }
      if (!state) return { moreOpen };
      return { ...state, moreOpen };
    },
  };
})();
