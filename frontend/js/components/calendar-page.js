// quant-calendar: CalendarPage 组件 (v3.6.0-T6 / FR-3.6.2)
// 量化日历页: 单根div, 内部两个 template 分支 (视图 + 股票池管理)
(function () {
  const { inject } = Vue;

  window.__quantComponents = window.__quantComponents || {};

  window.__quantComponents.CalendarPage = {
    name: 'qc-calendar-page',
    template: `
                <div v-if="currentPage === 'calendar'" key="calendar" data-cal-root class="qc-density-compact" @touchstart="onCalTouchStart" @touchend="onCalTouchEnd">

                    <!-- v3.17.8 (FR-3.17.8): 下拉刷新指示器（页面顶部下拉时显示） -->
                    <div class="pull-refresh-indicator" :class="{'is-active': pullRefreshing}">
                        <span class="pull-refresh-spinner"></span>
                        <span>{{ t('common.refreshing') }}</span>
                    </div>

                    <!-- 日/周/月/年视图 -->
                    <template v-if="currentSubPage !== 'pool'">
                        <!-- 6.4.1 (FR-642b): 结论页陈旧护栏 — 仅陈旧时渲染 -->
                        <qc-page-stale-bar></qc-page-stale-bar>
                        <!-- V6.1 (PRD-6.1 F3): 日历操作区 — 工作区内容顶部工具栏 (原 SubNav 顶部 Tab 形态迁出) -->
                        <div class="qc-page-tools">
                            <!-- V6.9.3 (F7): 三段重排 — 视图切换器最左, 日期/刷新/导出居中, 上一/下一最右 -->
                            <div class="flex-c-gap-6" role="tablist" aria-label="视图切换">
                                <el-button v-for="v in ['day','week','month','year']" :key="v" size="small"
                                    :type="currentView === v ? 'primary' : ''"
                                    @click="switchViewLocal(v)">{{ viewLabel(v) }}</el-button>
                            </div>
                            <div class="flex-c-gap-12">
                                <el-date-picker v-if="calType === 'date'" v-model="selectedDate" type="date"
                                    format="YYYY-MM-DD" value-format="YYYY-MM-DD" :placeholder="t('calendar.selectDate')"
                                    :disabled-date="disabledDate" size="small" @change="onDateChange"></el-date-picker>
                                <el-date-picker v-else-if="calType === 'week'" v-model="selectedDate" type="week"
                                    format="YYYY 第w周" value-format="YYYY-MM-DD" :placeholder="t('calendar.selectWeek')"
                                    :disabled-date="disabledDate" size="small" @change="onDateChange"></el-date-picker>
                                <el-date-picker v-else-if="calType === 'month'" v-model="selectedDate" type="month"
                                    format="YYYY-MM" value-format="YYYY-MM-DD" :placeholder="t('calendar.selectMonth')"
                                    :disabled-date="disabledDate" size="small" @change="onDateChange"></el-date-picker>
                                <el-date-picker v-else v-model="selectedDate" type="year"
                                    format="YYYY" value-format="YYYY-MM-DD" :placeholder="t('calendar.selectYear')"
                                    :disabled-date="disabledDate" size="small" @change="onDateChange"></el-date-picker>
                                <el-button size="small" :loading="loading" :title="t('calendar.refreshData')" @click="refreshCalendarData">
                                    <span aria-hidden="true"><qc-icon name="refresh" :size="14" /></span> {{ t('common.refresh') }}
                                </el-button>
                                <el-button size="small" :title="t('calendar.exportCsv')" @click="exportCSV">
                                    <span aria-hidden="true"><qc-icon name="download" :size="14" /></span> {{ t('common.export') }}
                                </el-button>
                                <span class="qc-subnav-lastload" v-if="lastLoadTime">{{ lastLoadTime }}</span>
                            </div>
                            <div class="flex-c-gap-12">
                                <el-button size="small" @click="navigateDate(-1)" :disabled="!canNavPrev">« {{ t('calendar.prev') }}{{ viewUnit }}</el-button>
                                <el-button size="small" @click="navigateDate(1)" :disabled="!canNavNext">{{ t('calendar.next') }}{{ viewUnit }} »</el-button>
                                <el-button v-if="['day','week'].includes(currentView)" size="small" type="primary" plain @click="openStrategyCompare">{{ t('calendar.strategyCompare') }}</el-button>
                            </div>
                        </div>

                        <div class="card">
                            <div class="card-title">
                                <qc-icon name="gem" :size="16" /> {{ t('calendar.poolTitle') }}
                                <!-- v7.27 (FR-6): 补生成角标 -->
                                <span v-if="viewInherited && viewInherited.backfilled" class="qc-chip is-info">{{ t('calendar.backfilled') }}</span>
                                <!-- 对比基准/沿用说明：视觉上收进通知面板，保留读屏播报 -->
                                <span v-if="viewNote" class="visually-hidden" role="status">{{ viewNote }}</span>
                                <!-- v7.29.2: 沿用持仓/数据缺口改为标题行紧凑角标，明细统一进顶栏通知中心，
                                     不再让两条整行提示条常驻占用工作区高度。 -->
                                <span v-if="viewInherited && viewInherited.inherited" class="qc-chip is-warning cal-title-chip"
                                      :title="t('calendar.inheritedHint', { date: viewInherited.from })">沿用 {{ viewInherited.from }} 持仓</span>
                                <span v-if="dataGapList.length" class="qc-chip is-warning cal-title-chip cal-title-chip--clickable"
                                      role="button" tabindex="0"
                                      :title="'数据缺口 ' + dataGapList.length + ' 段：' + gapText"
                                      @click="jumpToGap(dataGapList[0])"
                                      @keydown.enter.prevent="jumpToGap(dataGapList[0])"
                                      @keydown.space.prevent="jumpToGap(dataGapList[0])">缺口 {{ dataGapList.length }} 段</span>
                                <el-button v-if="viewInherited && viewInherited.inherited" size="small" text type="primary"
                                           :loading="calGenerating" @click="generateTodayHoldings">{{ t('calendar.generateToday') }}</el-button>
                            </div>

                            <!-- v7.27 (FR-6): 继承/缺失日明确提示「待生成」并提供一键补生成(不再只在空池时显示) -->
                            <!-- v7.29.2: 沿用持仓/数据缺口信息已迁至标题角标与顶栏通知中心 -->


                            <!-- v7.28 (FR-7.28-B3/B8): 交易日缺口提示 — 缺口日不再显示"新入池 0" -->


                            <!-- V5.16.1: 四大池标签横跨双栏顶部公用空间 (全部/新入池/当前持仓/已出池) —
                                 移出中栏列表, 置于中栏+右栏详情之上 -->
                            <!-- 状态筛选 -->
                            <div class="status-tabs" role="tablist">
                                <div class="status-tab" :class="{active: statusFilter === 'all'}" tabindex="0" role="tab" :aria-selected="statusFilter === 'all'" @click="statusFilter = 'all'" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)"><qc-icon name="file-text" :size="14" /> {{ t('calendar.all') }} <span class="count">{{ statusCounts.all }}</span></div>
                                <div class="status-tab" :class="{active: statusFilter === 'new'}" tabindex="0" role="tab" :aria-selected="statusFilter === 'new'" @click="statusFilter = 'new'" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)"><qc-icon name="badge-check" :size="14" /> {{ t('calendar.newPool') }} <span class="count" :title="(statusCounts.pending || dateInGap) ? t('calendar.pendingGenerate') : ''">{{ (statusCounts.pending || dateInGap) ? '—' : statusCounts.newCount }}</span></div>
                                <div class="status-tab" :class="{active: statusFilter === 'current'}" tabindex="0" role="tab" :aria-selected="statusFilter === 'current'" @click="statusFilter = 'current'" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)"><qc-icon name="pin" :size="14" /> {{ t('calendar.currentHold') }} <span class="count">{{ statusCounts.current }}</span></div>
                                <div class="status-tab" :class="{active: statusFilter === 'out'}" tabindex="0" role="tab" :aria-selected="statusFilter === 'out'" @click="statusFilter = 'out'" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)"><qc-icon name="upload" :size="14" /> {{ t('calendar.outPool') }} <span class="count">{{ statusCounts.out }}</span></div>
                            </div>

                            <!-- v7.28 (FR-7.28-A5/A6): 策略标签由接口驱动; >6 个折叠「更多策略」, 核心策略常显 -->
                            <div class="cal-strategy-chips" v-if="strategyChips.length > 1" role="group" aria-label="策略筛选">
                                <span class="cal-strategy-chip" v-for="c in visibleStrategyChips" :key="c.name"
                                      role="button" tabindex="0" :title="c.name"
                                      :class="{active: isStrategyChipActive(c.name)}"
                                      @click="toggleStrategyChip(c.name)"
                                      @keydown.enter.prevent="toggleStrategyChip(c.name)"
                                      @keydown.space.prevent="toggleStrategyChip(c.name)">
                                    {{ c.short_name }}<span class="count" v-if="c.count">{{ c.count }}</span>
                                </span>
                                <button v-if="strategyChips.length > maxStrategyChips" type="button"
                                        class="cal-strategy-chip more" @click="showAllStrategyChips = !showAllStrategyChips">
                                    {{ showAllStrategyChips ? '收起' : ('更多策略 +' + collapsedStrategyChips.length) }}
                                </button>
                            </div>

                            <!-- v7.28 (FR-7.28-B1/B7/D1/D2): 来源/ST/版本标识 + 口径卡入口 -->
                            <div class="cal-provenance-bar" v-if="provenanceInfo" role="status">
                                <span class="cal-prov-item">来源：{{ provenanceInfo.sourceLabel }}</span>
                                <span class="cal-prov-item">ST：{{ provenanceInfo.stLabel }}</span>
                                <span class="cal-prov-item" v-if="provenanceInfo.version">引擎 {{ provenanceInfo.version }}</span>
                                <el-button size="small" text type="primary" @click="openStrategyCard">策略口径</el-button>
                            </div>

                            <!-- v7.28 (FR-7.28-F1): 四池并列 — 当日各策略池规模/新进/退出 -->
                            <div class="cal-pool-strip" v-if="currentView === 'day' && strategyPools.length">
                                <div class="cal-pool-card" v-for="p in strategyPools" :key="p.name">
                                    <div class="cal-pool-name">
                                        {{ p.name }}
                                        <span class="cal-pool-source" v-if="p.status === 'inherited'">沿用</span>
                                    </div>
                                    <div class="cal-pool-counts">
                                        <span class="cal-pool-total">{{ p.count }}</span>
                                        <template v-if="p.status === 'inherited' || p.in_count === null">
                                            <span class="cal-pool-delta">—</span>
                                        </template>
                                        <template v-else>
                                            <span class="cal-pool-delta in" v-if="p.in_count">+{{ p.in_count }}</span>
                                            <span class="cal-pool-delta out" v-if="p.out_count">-{{ p.out_count }}</span>
                                        </template>
                                    </div>
                                </div>
                            </div>

                            <!-- V5.16 (F1): 股票池 中栏+右栏详情工作区 (弹窗模式时仅中栏全宽, 面板不渲染) -->
                            <qc-detail-split :enabled="detailSplitEnabled" root-class="stock-pool-body">
                            <template #list>
                            <div class="search-box">
                                <el-input class="w-100" v-model="searchKeyword" :placeholder="t('common.searchPlaceholder')" clearable/>
                            </div>

                            <!-- v3.11 (FR-3.11.5): 统一四态组件（加载/空态） -->
                            <qc-state-panel v-if="loading" type="loading"></qc-state-panel>

                            <qc-state-panel v-else-if="stockPool.length === 0" type="empty"
                                :title="(calEmptyStatus && calEmptyStatus.status === 'non_trading_day') ? '非交易日'
                                    : ((calEmptyStatus && calEmptyStatus.status === 'empty') ? '当日无入选（已生成）'
                                    : ((calEmptyStatus && calEmptyStatus.status === 'failed') ? '持仓生成失败' : '尚未生成今日持仓'))">
                                <template #action>
                                    <div class="qc-example-pool-actions">
                                        <template v-if="calEmptyStatus && calEmptyStatus.status === 'non_trading_day'">
                                            <span class="bt-form-hint">所选日期为非交易日，无需生成持仓。</span>
                                        </template>
                                        <template v-else-if="calEmptyStatus && calEmptyStatus.status === 'empty'">
                                            <span class="bt-form-hint">当日无入选（已生成），入池/出池均为 0。</span>
                                        </template>
                                        <template v-else>
                                            <el-button v-if="!calEmptyStatus || calEmptyStatus.can_generate" size="small" type="primary"
                                                :loading="calGenerating" @click="generateTodayHoldings">立即生成今日持仓</el-button>
                                            <span v-if="calEmptyStatus && calEmptyStatus.status === 'failed'" class="bt-form-hint">{{ calEmptyStatus.reason || '上次生成失败，可重新生成' }}</span>
                                            <el-button size="small" @click="loadExamplePool">载入示例组合（6 只）</el-button>
                                            <el-button size="small" @click="goDatasource">去配置数据池</el-button>
                                        </template>
                                    </div>
                                </template>
                            </qc-state-panel>
                            
                            <div v-else class="stock-list">
                                <!-- V6.9.3 (F1.4): 统一 StockList 组件 (虚拟滚动 + name-suffix 图标 + footer 信号行) -->
                                <!-- v7.18 (FR-1101 个股列表统一): 图标收口组件内建 row-ops — 收藏/AI/K线/手动勾选
                                     位置·顺序·热区·a11y·i18n 单一来源, 与策略概览/共识榜一致 -->
                                <qc-stock-list
                                  class="h-calc-250 stock-pool-wide"
                                  :items="stockPool"
                                  :virtual="true"
                                  :copy-code="true"
                                  show-rank
                                  show-strategy-count
                                  :active-code="detailSplitEnabled ? (stockDetail && stockDetail.stock) : ''"
                                  @select="(item) => showStockDetail(item.code)"
                                  :ops="{ watch: true, ai: true, kline: true, manual: true }"
                                  :manual-state="isManual"
                                  :manual-busy-code="manualBusy"
                                  @manual="toggleManualSelection"
                                >
                                  <!-- v7.30.2: 进出池状态统一由行内徽标表达(新入池/已出池), 不再重复渲染原因标签；
                                       AI 入池信号保留为页脚内容图标 + hover 提示(v7.18 门禁允许), 不再额外占位 -->
                                  <template #footer="{ item }">
                                    <span v-if="poolSignals[item.code]" class="cal-ai-signal"
                                      :title="poolSignals[item.code]" :aria-label="poolSignals[item.code]">
                                      <qc-icon name="bot" :size="14" />
                                    </span>
                                  </template>
                                </qc-stock-list>
                            </div>
                            </template>
                            <template #pane>
                                <qc-stock-detail-dialog :embedded="true"></qc-stock-detail-dialog>
                            </template>
                            </qc-detail-split>

                            <!-- v7.28 (FR-7.28-D4): 数据截止日与生成时间 -->
                            <div class="cal-data-footer" v-if="provenanceInfo">
                                <span>数据截止：{{ provenanceInfo.asOf || '未知' }}</span>
                                <span v-if="provenanceInfo.generated">生成：{{ provenanceInfo.generated }}</span>
                                <span v-if="provenanceInfo.version">口径版本：{{ provenanceInfo.version }}</span>
                                <span v-if="viewInherited && viewInherited.revision">修订：{{ viewInherited.revision }}</span>
                                <span v-if="viewInherited && viewInherited.inherited" class="cal-footer-warn">当日为继承展示</span>
                            </div>
                        </div>
                    </template>

                    <!-- 股票池管理视图 -->
                    <template v-else>
                        <div class="card">
                            <div class="card-title"><qc-icon name="gem" :size="16" /> {{ t('calendar.poolManage') }}</div>
                            <div class="cal-provenance-bar" v-if="provenanceInfo" role="status">
                                <span class="cal-prov-item">来源：{{ provenanceInfo.sourceLabel }}</span>
                                <span class="cal-prov-item">ST：{{ provenanceInfo.stLabel }}</span>
                                <span class="cal-prov-item" v-if="provenanceInfo.version">引擎 {{ provenanceInfo.version }}</span>
                                <el-button size="small" text type="primary" @click="openStrategyCard">策略口径</el-button>
                            </div>
                            <!-- v7.29 (DS2 M3): 指标卡走 StatCard 契约 (紧凑档, 值+标签同排) -->
                            <div class="qc-stat-row">
                                <qc-stat-card size="compact" :value="statusCounts.all" :label="t('calendar.totalStocks')"></qc-stat-card>
                                <qc-stat-card size="compact" tone="success" :value="statusCounts.pending ? '—' : statusCounts.newCount" :label="statusCounts.pending ? t('calendar.pendingGenerate') : t('calendar.newPool')"></qc-stat-card>
                                <qc-stat-card size="compact" tone="brand" :value="statusCounts.current" :label="t('calendar.currentHold')"></qc-stat-card>
                                <qc-stat-card size="compact" tone="danger" :value="statusCounts.out" :label="t('calendar.outPool')"></qc-stat-card>
                            </div>
                        </div>

                        <div class="card mt-4">
                            <div class="card-title"><qc-icon name="file-text" :size="16" /> {{ t('calendar.strategyDist') }}</div>
                            <qc-state-panel v-if="strategyDistribution.length === 0" type="empty" :title="t('common.empty')" action-text="刷新数据" action-key="refresh"></qc-state-panel>
                            <div v-else>
                                <div class="cal-note-box" v-for="item in strategyDistribution" :key="item.strategy">
                                    <div class="flex-c-gap-8-mb8">
                                        <span class="text-base-semibold">{{ item.strategy }}</span>
                                        <span class="cal-count-badge">{{ item.count }}</span>
                                    </div>
                                    <div class="flex-wrap-gap-6">
                                        <template v-for="(stock, si) in item.names" :key="stock.code">
                                            <span class="inline-tag" v-if="si < 5 || expandedStrategies[item.strategy]" :title="stock.code + ' ' + stock.name">
                                                <span class="text-semibold-primary">{{ stock.code }}</span>
                                                <span class="color-tertiary">{{ stock.name }}</span>
                                                <span class="gold-link watch-star" @click.stop="toggleWatchlist(stock.code, stock.name)" :title="watchlistCodes.has(stock.code)?t('calendar.unwatch'):t('calendar.watch')"><qc-icon name="star" :size="13" :class="watchlistCodes.has(stock.code) ? 'is-watched' : ''" /></span><span class="text-xs-ml2" v-if="evaluatedCodes.has(stock.code)" :title="t('calendar.aiEvaluated')"><qc-icon name="bot" :size="13" /></span><span class="text-xs-ml2" v-if="klineLoadedCodes.has(stock.code)" :title="t('calendar.klineLoaded')"><qc-icon name="trending-up" :size="13" /></span>
                                            </span>
                                        </template>
                                        <span class="text-xs-tag-tertiary" v-if="item.names.length> 5 && !expandedStrategies[item.strategy]" tabindex="0" role="button" :aria-expanded="false" @click="expandedStrategies[item.strategy] = true" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)">
                                            +{{ item.names.length - 5 }}{{ t('common.unitStock') }} {{ t('calendar.expand') }} <qc-icon name="chevron-down" :size="12" />
                                        </span>
                                        <span class="text-xs-tag-primary" v-if="item.names.length> 5 && expandedStrategies[item.strategy]" tabindex="0" role="button" :aria-expanded="true" @click="expandedStrategies[item.strategy] = false" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)">
                                            {{ t('calendar.collapse') }} <qc-icon name="chevron-up" :size="12" />
                                        </span>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </template>


                <!-- V5.3.14 (T-SP.P0.1): 多策略并集/交集对比弹窗 -->
                <el-dialog v-model="compareVisible" :title="t('calendar.strategyCompare')" width="800px" top="8vh">
                    <div v-if="compareLoading" style="padding:24px;text-align:center;">{{ t('common.loading') }}</div>
                    <div v-else-if="compareError" class="cal-compare-error">{{ compareError }}</div>
                    <div v-else-if="compareData && compareData.comparison">
                        <div v-if="compareData.comparison.all_intersection && compareData.comparison.all_intersection.length" class="cal-compare-section">
                            <div class="cal-compare-title">{{ t('calendar.allIntersection') }} ({{ compareData.comparison.all_intersection.length }})</div>
                            <div class="cal-compare-codes">{{ compareData.comparison.all_intersection.join(', ') }}</div>
                        </div>
                        <div v-else class="cal-compare-section">
                            <div class="cal-compare-title">{{ t('calendar.allIntersection') }} (0)</div>
                            <div class="cal-compare-codes">{{ t('calendar.noCommon') }}</div>
                        </div>
                        <!-- v7.31 (B2): 策略对比表走 DataTable 契约（表头/行高/空态统一） -->
                        <qc-data-table :rows="comparePairs" title="策略两两对比" max-height="380" border>
                            <el-table-column prop="label" :label="t('calendar.pair')" min-width="170" />
                            <el-table-column prop="interCount" :label="t('calendar.intersection')" min-width="90" />
                            <el-table-column prop="inter" :label="t('calendar.intersectionCodes')" min-width="160" show-overflow-tooltip />
                            <el-table-column prop="onlyS1Count" :label="t('calendar.onlyFirst')" min-width="90" />
                            <el-table-column prop="onlyS1" :label="t('calendar.onlyFirstCodes')" min-width="140" show-overflow-tooltip />
                            <el-table-column prop="onlyS2Count" :label="t('calendar.onlySecond')" min-width="90" />
                            <el-table-column prop="onlyS2" :label="t('calendar.onlySecondCodes')" min-width="140" show-overflow-tooltip />
                        </qc-data-table>
                    </div>
                    <div v-else style="padding:12px;">{{ t('calendar.noCompareData') }}</div>
                </el-dialog>

                <!-- v7.28 (FR-7.28-D1/D2): 策略口径卡抽屉 (≤1 次点击可达) -->
                <el-drawer v-model="cardDrawerVisible" title="策略口径卡" size="440px">
                    <div v-for="s in cardList" :key="s.id" class="cal-card-item">
                        <div class="cal-card-head">
                            <span class="cal-card-name">{{ s.name }}</span>
                            <span class="qc-chip is-info">{{ s.engine_version }}</span>
                        </div>
                        <div class="cal-card-row"><b>股票池</b>{{ s.universe }}</div>
                        <div class="cal-card-row"><b>持仓数</b>{{ s.top_n || '未配置' }}</div>
                        <div class="cal-card-row"><b>调仓</b>{{ s.rebalance }}</div>
                        <div class="cal-card-row"><b>基准</b>{{ s.benchmark }}</div>
                        <div class="cal-card-row"><b>因子</b>{{ (s.factors || []).join(' / ') }}</div>
                        <div class="cal-card-row" v-if="(s.template_only_params || []).length">
                            <b>仅实盘模板</b>{{ s.template_only_params.join(', ') }}
                        </div>
                        <div class="cal-card-limits" v-if="(s.known_limits || []).length">
                            <div class="cal-card-limit-title">已知限制</div>
                            <div v-for="(l, li) in s.known_limits" :key="li">· {{ l }}</div>
                        </div>
                    </div>
                </el-drawer>
                </div>`,
    setup() {
      const state = inject('qcState');
      if (!state) return {};
      // v3.11 (FR-3.11.5): 日历页手势翻日期（水平滑动切上一/下一交易日）
      // 仅移动端；纵向滚动/点击忽略；消费手势后 stopPropagation 避免触发上层 main-content 的翻页
      // v3.17.8 (FR-3.17.8): 叠加下拉刷新 — 页面顶部下拉超过阈值触发 refreshCalendarData
      const { ref, computed, watch } = Vue;
      const calTouchX = ref(0);
      const calTouchY = ref(0);
      const pullRefreshing = ref(false);
      // V6.1 (PRD-6.1 F3): 日历工具栏日期选择器类型 (由当前视图推导, 原 SubNav 迁出)
      // V6.6.1 (PRD F-6.6.7): 4 视图已合并为单子页, 类型改由 currentView 驱动
      const calType = computed(() => {
        const map = { day: 'date', week: 'week', month: 'month', year: 'year' };
        const v = (state.currentView && state.currentView.value) || 'day';
        return map[v] || 'date';
      });
      // V6.6.1: 页内视图切换 (日/周/月/年)
      const VIEW_LABELS = { day: '日', week: '周', month: '月', year: '年' };
      function viewLabel(v) {
        const lbl = state.t && state.t('view.' + v);
        return lbl || VIEW_LABELS[v] || v;
      }
      function switchViewLocal(v) {
        if (state.switchView) state.switchView(v);
        else if (state.currentView) state.currentView.value = v;
      }
      let _pullTimer = null;
      function onCalTouchStart(e) {
        const t = e.touches && e.touches[0];
        if (!t) return;
        calTouchX.value = t.clientX;
        calTouchY.value = t.clientY;
      }
      async function doPullRefresh() {
        if (pullRefreshing.value) return;
        pullRefreshing.value = true;
        try {
          await state.refreshCalendarData();
        } catch (err) {
          // 数据源不可达时优雅降级（后台已 catch），指示器照常收尾
        }
        if (_pullTimer) clearTimeout(_pullTimer);
        _pullTimer = setTimeout(() => { pullRefreshing.value = false; }, 500);
      }
      function onCalTouchEnd(e) {
        if (!(window.innerWidth <= 768)) return;
        const t = e.changedTouches && e.changedTouches[0];
        if (!t) return;
        // 下拉刷新: 页面处于顶部 + 纵向下拉超过阈值（优先于横向翻日期判定）
        const G = (window.__quantModules && window.__quantModules.gestures) || {};
        const pullOk = (typeof G.judgePullToRefresh === 'function')
          ? G.judgePullToRefresh(calTouchY.value, t.clientY)
          : (t.clientY - calTouchY.value >= 60);
        if (pullOk && (window.scrollY || 0) <= 0) {
          e.stopPropagation();
          doPullRefresh();
          return;
        }
        if (state.currentSubPage.value === 'pool') return;
        const dx = t.clientX - calTouchX.value;
        const dy = t.clientY - calTouchY.value;
        if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.2) {
          state.navigateDate(dx < 0 ? 1 : -1);
          e.stopPropagation();
        }
      }
      // V5.3.14 (T-SP.P0.1): 多策略并集/交集对比
      const compareVisible = ref(false);
      const compareLoading = ref(false);
      const compareError = ref('');
      const compareData = ref(null);
      const comparePairs = ref([]);
      // v7.28 (FR-7.28-A5): 策略元信息由 /api/calendar/strategies 驱动, 不再维护前端名称表
      const calendarStrategies = ref([]);
      const showAllStrategyChips = ref(false);
      const maxStrategyChips = 6;
      function loadCalendarStrategies() {
        return fetch('/api/calendar/strategies')
          .then(function (r) { return r.ok ? r.json() : null; })
          .then(function (data) {
            const items = (data && data.strategies) || [];
            calendarStrategies.value = items.filter(function (s) {
              return (s.type || 'pool') === 'pool' && (s.status || 'active') === 'active';
            });
          })
          .catch(function () { /* 接口不可达: 保留 compare 接口的 strategies_meta 兜底 */ });
      }
      loadCalendarStrategies();
      function _dispName(sid, meta) {
        const hit = (meta && meta[sid]) || calendarStrategies.value.filter(function (s) {
          return s.id === sid || s.strategy_id === sid || (s.aliases || []).indexOf(sid) >= 0;
        })[0];
        return hit ? (hit.short_name || hit.name || sid) : sid;
      }
      const strategyChips = computed(function () {
        const items = (state.consensus && state.consensus.value) || [];
        return calendarStrategies.value.map(function (s) {
          const count = items.filter(function (it) {
            const labels = it.strategy_names || it.strategies || [];
            return labels.some(function (n) { return n === s.name; });
          }).length;
          return {
            name: s.name,
            short_name: s.short_name || s.name,
            order: (s.calendar && s.calendar.order) || 999,
            core: (s.calendar && s.calendar.group) === 'core',
            count: count,
          };
        }).sort(function (a, b) { return a.order - b.order; });
      });
      const visibleStrategyChips = computed(function () {
        const all = strategyChips.value;
        if (showAllStrategyChips.value || all.length <= maxStrategyChips) return all;
        const core = all.filter(function (c) { return c.core; }).slice(0, maxStrategyChips);
        const extra = all.filter(function (c) { return !c.core; });
        return core.concat(extra.slice(0, Math.max(0, maxStrategyChips - core.length)));
      });
      const collapsedStrategyChips = computed(function () {
        const shown = visibleStrategyChips.value;
        return strategyChips.value.filter(function (c) { return shown.indexOf(c) < 0; });
      });
      function isStrategyChipActive(name) {
        const sel = (state.strategyFilter && state.strategyFilter.value.selected) || [];
        return sel.indexOf(name) >= 0;
      }
      function toggleStrategyChip(name) {
        if (!state.strategyFilter) return;
        const sel = (state.strategyFilter.value.selected || []).slice();
        const i = sel.indexOf(name);
        if (i >= 0) sel.splice(i, 1); else sel.push(name);
        state.strategyFilter.value.selected = sel;
        if (typeof state.saveStrategyFilter === 'function') state.saveStrategyFilter();
      }
      // ── v7.28 (FR-7.28-B1/B3/B7/D1/D2/D4/F1): 元信息/缺口/口径卡/四池 ──
      function _viewMeta() {
        return (state.viewInherited && state.viewInherited.value) || {};
      }
      const dataGapList = computed(function () { return _viewMeta().data_gaps || []; });
      const gapText = computed(function () {
        const g = dataGapList.value;
        if (!g.length) return '';
        return g[0].from + ' ~ ' + g[0].to + (g.length > 1 ? (' 等 ' + g.length + ' 段') : '');
      });
      function jumpToGap(gap) {
        if (!gap) return;
        if (state.currentView) state.currentView.value = 'day';
        if (state.selectedDate) state.selectedDate.value = gap.from;
      }
      // v7.29.2: 工作区提示条收敛 —— 沿用持仓/数据缺口/视图说明统一发布到顶栏通知面板
      function _noticeText() {
        return (state.viewNote && state.viewNote.value) || '';
      }
      watch(function () {
        return [_viewMeta(), dataGapList.value, _noticeText()];
      }, function () {
        if (!state.pageNotices || !state.pageNotices.value) return;
        var meta = _viewMeta() || {};
        var items = [];
        if (meta.inherited) {
          items.push({
            id: 'calendar-inherited', level: 'warning',
            title: '当日持仓尚未生成',
            desc: '当前沿用 ' + (meta.from || '上一交易日') + ' 持仓；20:00 定时运行后自动更新',
          });
        }
        if (meta.backfilled) {
          items.push({ id: 'calendar-backfilled', level: 'info', title: '已自动补生成持仓', desc: '' });
        }
        var gaps = dataGapList.value;
        if (gaps.length) {
          items.push({
            id: 'calendar-gap', level: 'warning',
            title: '数据缺口 ' + gaps.length + ' 段',
            desc: gapText.value + '，可点击股票池标题行「缺口」角标定位',
          });
        } else if (!meta.inherited && _noticeText()) {
          items.push({ id: 'calendar-note', level: 'info', title: '视图说明', desc: _noticeText() });
        }
        state.pageNotices.value = items;
      }, { immediate: true });
      const provenanceInfo = computed(function () {
        const meta = _viewMeta();
        const prov = meta.provenance || {};
        const list = Object.keys(prov).map(function (k) { return prov[k] || {}; });
        if (!list.length) return null;
        const external = list.filter(function (p) { return p.provenance === 'external'; }).length;
        const total = list.length;
        const sourceLabel = external === 0 ? '引擎生成'
          : (external === total ? '外部源历史' : '混合（引擎+外部）');
        const fallback = list.filter(function (p) { return p.st_fallback; }).length;
        const stFiltered = list.filter(function (p) { return p.st_filtered; }).length;
        const stLabel = fallback ? ('未剔除（回退 ' + fallback + ' 项）')
          : (stFiltered === total ? '已剔除' : '部分剔除');
        const versions = [];
        list.forEach(function (p) {
          if (p.engine_version && versions.indexOf(p.engine_version) < 0) versions.push(p.engine_version);
        });
        const generated = list.map(function (p) { return p.generated_at; })
          .filter(function (g) { return !!g; }).sort().pop() || '';
        const asOf = list.map(function (p) { return p.as_of; })
          .filter(function (d) { return !!d; }).sort().pop() || meta.view_date || '';
        return {
          sourceLabel: sourceLabel,
          stLabel: stLabel,
          version: versions.join(' / '),
          generated: generated,
          asOf: asOf,
          inherited: !!meta.inherited
        };
      });
      const strategyPools = computed(function () {
        return _viewMeta().strategy_pools || [];
      });
      // v7.28 (FR-7.28-F3): 缺口日/缺失日不显示"新入池 0"误导信息
      const dateInGap = computed(function () {
        const meta = _viewMeta();
        if (meta.data_missing) return true;
        const d = (state.selectedDate && state.selectedDate.value) || '';
        if (!d) return false;
        const day = String(d).slice(0, 10);
        return dataGapList.value.some(function (g) {
          return day >= g.from && day <= g.to;
        });
      });
      const cardDrawerVisible = ref(false);
      const cardList = computed(function () {
        return calendarStrategies.value.map(function (s) { return s.card || {}; })
          .filter(function (c) { return c && c.id; });
      });
      function openStrategyCard() { cardDrawerVisible.value = true; }
      async function openStrategyCompare() {
        if (!state.selectedDate.value) return;
        compareVisible.value = true;
        compareLoading.value = true;
        compareError.value = '';
        compareData.value = null;
        comparePairs.value = [];
        try {
          const res = await fetch('/api/calendar/' + state.selectedDate.value + '/compare');
          const data = await res.json();
          if (!res.ok) throw new Error(data.detail || ('HTTP ' + res.status));
          compareData.value = data;
          const comp = (data && data.comparison) || {};
          const meta = (data && data.strategies_meta) || {};
          const pairs = [];
          for (const k of Object.keys(comp)) {
            if (k === 'all_intersection') continue;
            const v = comp[k] || {};
            const parts = k.split('_vs_');
            pairs.push({
              label: _dispName(parts[0], meta) + ' ↔ ' + _dispName(parts[1], meta),
              interCount: v.intersection_count || 0,
              inter: (v.intersection || []).join(', '),
              onlyS1Count: v.only_s1_count || 0,
              onlyS1: (v.only_s1 || []).join(', '),
              onlyS2Count: v.only_s2_count || 0,
              onlyS2: (v.only_s2 || []).join(', '),
            });
          }
          comparePairs.value = pairs;
        } catch (e) {
          compareError.value = String(e && e.message ? e.message : e);
        } finally {
          compareLoading.value = false;
        }
      }
      // V5.16 (F1/D2): 双栏模式默认选中第一条 — 列表就绪且无当前股时自动打开首条
      let _autoOpened = '';
      Vue.watch(() => {
        const pool = state.stockPool;
        const list = (pool && pool.value) || [];
        return { n: list.length, first: list[0] && list[0].code, split: !!state.detailSplitEnabled.value };
      }, (v, old) => {
        if (!v.split) return;                       // 仅双栏模式
        if (!v.first || v.n === 0) return;          // 列表为空
        const cur = state.stockDetail && state.stockDetail.value && state.stockDetail.value.stock;
        const inList = (state.stockPool.value || []).some(s => s.code === cur);
        // 外部显式目标 (全局搜索直开个股): 目标未决时不自动开首条; 正展示外部目标时不回退首条
        // (搜索股未必在当日股票池 — 否则会被首条覆盖, 如 000001 平安银行)
        if (state.externalStockActive) {
          if (!cur && state.externalStockActive(null)) return;
          if (cur && state.externalStockActive(cur)) return;
        }
        // 无当前股 或 当前股不在本列表(filter 切换) → 自动打开第一条
        if (!cur || !inList) {
          if (_autoOpened === v.first && cur && inList === false && v.n > 1) return;
          _autoOpened = v.first;
          if (state.showStockDetail) state.showStockDetail(v.first);
        }
      }, { immediate: true });
      // 6.4.2 (FR-644): 空态主行动 — 载入示例组合 / 去配置数据池
      function loadExamplePool() {
        return fetch('/api/data-refresh/example-pool/load', { method: 'POST' })
          .then(function (res) { return res.json(); })
          .then(function (data) {
            if (data.success) {
              ElementPlus.ElMessage.success('已载入示例组合（6 只），可立即刷新数据');
              if (typeof state.loadStockPool === 'function') state.loadStockPool();
              else if (typeof state.loadCalendarData === 'function') state.loadCalendarData();
            } else {
              ElementPlus.ElMessage.warning(data.message || '载入示例组合失败');
            }
          })
          .catch(function (e) {
            console.warn('[calendar] 载入示例组合失败', e);
            ElementPlus.ElMessage.error('载入示例组合失败，请检查网络后重试');
          });
      }
      function goDatasource() {
        if (typeof window.__quantGoPage === 'function') window.__quantGoPage('system', 'datasource');
      }
      // ===== v7.12 (PRD §6.5.2 / FR-7.4-9 增强): 股票级受控入库 =====
      // 勾选落 custom_selections, 读侧由 /api/view/* 与 /api/calendar/{date} 合并成"手动勾选"分组。
      // 未登录时接口 401 —— 静默降级(不影响日历浏览), 勾选时再明确报错。
      const manualCodes = ref([]);
      const manualBusy = ref('');
      function _manualHeaders() {
        let token = '';
        try { token = localStorage.getItem('quant_token') || ''; } catch (e) { token = ''; }
        return token ? { 'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json' }
                     : { 'Content-Type': 'application/json' };
      }
      function isManual(code) { return manualCodes.value.indexOf(code) >= 0; }
      async function loadManualSelections() {
        const d = state.selectedDate && state.selectedDate.value;
        if (!d) return;
        try {
          const res = await fetch('/api/calendar/custom-selection?date=' + encodeURIComponent(d),
                                  { headers: _manualHeaders() });
          if (!res.ok) return;
          const data = await res.json();
          const codes = [];
          (data.items || []).forEach(function (it) {
            (it.symbols || []).forEach(function (s) { if (codes.indexOf(s) < 0) codes.push(s); });
          });
          manualCodes.value = codes;
        } catch (e) {
          // 网络异常/无权限: 保持上一次已知状态, 不阻塞日历
        }
      }
      async function toggleManualSelection(item) {
        const d = state.selectedDate && state.selectedDate.value;
        const code = item && item.code;
        if (!d || !code || manualBusy.value) return;
        const was = isManual(code);
        manualBusy.value = code;
        try {
          let res;
          if (was) {
            res = await fetch('/api/calendar/custom-selection?date=' + encodeURIComponent(d)
                              + '&symbol=' + encodeURIComponent(code),
                              { method: 'DELETE', headers: _manualHeaders() });
          } else {
            res = await fetch('/api/calendar/custom-selection', {
              method: 'POST',
              headers: _manualHeaders(),
              body: JSON.stringify({ date: d, symbols: manualCodes.value.concat([code]), note: '' }),
            });
          }
          const data = await res.json().catch(function () { return {}; });
          if (!res.ok) throw new Error(data.detail || ('HTTP ' + res.status));
          await loadManualSelections();
          ElementPlus.ElMessage.success(was ? '已移出手动勾选' : '已加入手动勾选');
          if (typeof state.refreshCalendarData === 'function') await state.refreshCalendarData();
        } catch (e) {
          ElementPlus.ElMessage.error('勾选失败: ' + (e && e.message ? e.message : e));
        } finally {
          manualBusy.value = '';
        }
      }
      Vue.watch(function () { return state.selectedDate && state.selectedDate.value; },
                function () { loadManualSelections(); }, { immediate: true });
      return { ...state, calType, pullRefreshing, onCalTouchStart, onCalTouchEnd,
               viewLabel, switchViewLocal, loadExamplePool, goDatasource,
               manualCodes, manualBusy, isManual, loadManualSelections, toggleManualSelection,
               calendarStrategies, strategyChips, visibleStrategyChips, collapsedStrategyChips,
               showAllStrategyChips, maxStrategyChips, isStrategyChipActive, toggleStrategyChip,
               dataGapList, gapText, jumpToGap, provenanceInfo, strategyPools, dateInGap,
               cardDrawerVisible, cardList, openStrategyCard,
               compareVisible, compareLoading, compareError, compareData, comparePairs, openStrategyCompare };
    },
  };
})();
