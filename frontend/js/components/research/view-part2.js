// 6.3.0 (T-6.3.0.6): 页面模板片段 二 —— 由 research-page.js 原内联模板逐字符切出
// 装配见同目录 view.js（按 + 顺序拼接 = 拆分前原模板，指纹逐项对拍）
window.__quantModules = window.__quantModules || {};
window.__quantModules.researchPage = window.__quantModules.researchPage || {};
window.__quantModules.researchPage.part2 = `                            </div>
                            <div v-if="aiCode" class="ptrade-code-pre">{{ aiCode }}</div>
                        </div>
                        </template>
                        <template v-else>
                        <!-- v3.22 (I3B): 第1步 AI 代写 -->
                        <div class="strategy-params">
                            <div class="flex-wrap-gap-12-mb16-c">
                                <el-input class="w-180" size="small" v-model="customName" placeholder="策略名(如 均线突破)" />
                                <el-button size="small" type="primary" @click="genCustomCode" :loading="customGenLoading"><qc-icon name="bot" :size="14" /> AI 代写</el-button>
                                <el-button size="small" @click="loadCustoms"><qc-icon name="refresh" :size="14" /> 刷新列表</el-button>
                            </div>
                            <el-input type="textarea" :rows="3" size="small" v-model="customPrompt"
                                placeholder="描述策略思路, 如: 双均线金叉买入, 死叉卖出, 单只仓位20%, 止损8%" class="w-full" />
                        </div>
                        <!-- 自定义策略列表 -->
                        <div v-if="customs.length" class="strategy-params flex-wrap-gap-12-mb16-c">
                            <span class="strategy-param-label">自定义策略</span>
                            <el-select class="w-select-lg" size="small" v-model="customSelected" placeholder="选择策略">
                                <el-option v-for="c in customs" :key="c.id" :label="(c.name || c.id) + ' (' + c.id + ')'" :value="c.id" />
                            </el-select>
                            <el-button size="small" @click="loadCustomCode" :disabled="!customSelected"><qc-icon name="file-text" :size="14" /> 读取代码</el-button>
                            <el-button size="small" type="warning" @click="runCustomBacktest" :loading="customBtLoading"><qc-icon name="zap" :size="14" /> 本地回测</el-button>
                            <el-button size="small" type="primary" @click="runCustomOptimize" :loading="customOptLoading"><qc-icon name="brain" :size="14" /> AI 优化</el-button>
                        </div>
                        <div v-if="customMsg" class="text-sm-primary mt-8">{{ customMsg }}</div>
                        <!-- 代码区 -->
                        <div v-if="customCode" class="strategy-params">
                            <div class="section-title-base mt-8"><qc-icon name="code" :size="16" /> 策略代码 <span class="text-sm-tertiary">PTrade 兼容</span></div>
                            <pre class="ptrade-code-pre">{{ customCode }}</pre>
                            <div class="flex-wrap-gap-12-mb16-c">
                                <el-button size="small" @click="copyCustomCode"><qc-icon name="file-text" :size="14" /> 复制代码</el-button>
                            </div>
                        </div>
                        <!-- 回测结果 -->
                        <div v-if="customBtResult" class="strategy-params">
                            <div class="section-title-base mt-8"><qc-icon name="bar-chart-3" :size="16" /> 回测结果</div>
                            <!-- v7.14 (FR-9): 静态持仓近似回测警示 -->
                            <div class="qr-degraded-banner" role="note">
                                <qc-icon name="alert-triangle" :size="14" /> 静态持仓近似回测（未逐日执行策略逻辑），仅供方向性参考
                            </div>
                            <div class="custom-bt-grid">
                                <div class="custom-bt-item"><span class="text-sm-tertiary">标的</span><b>{{ customBtResult.symbols.length }}</b></div>
                                <div class="custom-bt-item"><span class="text-sm-tertiary">区间</span><b>{{ customBtResult.dates[0] }} → {{ customBtResult.dates[1] }}</b></div>
                                <div v-if="customBtResult.metrics" class="custom-bt-item"><span class="text-sm-tertiary">年化</span><b>{{ fmtPct(customBtResult.metrics.annual_return_pct) }}</b></div>
                                <div v-if="customBtResult.metrics" class="custom-bt-item"><span class="text-sm-tertiary">最大回撤</span><b>{{ fmtPct(customBtResult.metrics.max_drawdown_pct) }}</b></div>
                                <div v-if="customBtResult.metrics" class="custom-bt-item"><span class="text-sm-tertiary">夏普</span><b>{{ fmtNum(customBtResult.metrics.sharpe) }}</b></div>
                                <div v-if="customBtResult.metrics" class="custom-bt-item"><span class="text-sm-tertiary">胜率</span><b>{{ fmtPct(customBtResult.metrics.win_rate_pct) }}</b></div>
                            </div>
                        </div>
                        </template>
                    </div>
                    <!-- v7.31 (B2): 策略工作台页面级容器走 PageShell 契约 -->
                    <qc-page-shell v-else-if="currentSubPage === 'strategy-workbench' && workbenchTab === 'backtest'"
                                   title="策略工作台" subtitle="管理：模板编辑 / 全新创建 · 回测：选策略跑净值曲线" density="compact">
                        <div class="flex-wrap-gap-12-mb16-c" role="tablist" aria-label="策略工作台视图">
                            <el-button size="small" :type="workbenchTab === 'manage' ? 'primary' : 'default'" :plain="workbenchTab !== 'manage'" role="tab" :aria-selected="workbenchTab === 'manage'" @click="workbenchTab = 'manage'"><qc-icon name="settings" :size="14" /> 策略管理</el-button>
                            <el-button size="small" :type="workbenchTab === 'backtest' ? 'primary' : 'default'" :plain="workbenchTab !== 'backtest'" role="tab" :aria-selected="workbenchTab === 'backtest'" @click="workbenchTab = 'backtest'"><qc-icon name="play" :size="14" /> 策略回测</el-button>
                        </div>
                        <!-- v7.19 (T3.2): 策略工作台 —— 先罗列，再在列表上操作 (PRD 需求 ⑧) -->
                        <!-- v7.29: 回测页签开启多选 —— 勾选/全选后一键批量回测 -->
                        <qc-strategy-board
                            :rows="strategyCardRows" :loading="strategyOverviewLoading"
                            :error="strategyOverviewError" :degraded="strategyOverviewDegraded"
                            :keyword="overviewKeyword" :sort-key="overviewSortKey" :only-enabled="overviewOnlyEnabled"
                            :selectable="true" :selected="backtestSelected"
                            @update:keyword="overviewKeyword = $event"
                            @update:sortKey="overviewSortKey = $event"
                            @update:onlyEnabled="overviewOnlyEnabled = $event"
                            @update:selected="backtestSelected = $event"
                            @backtest="goBacktestFor" @detail="openStrategyManageFor"
                            @retry="loadStrategyOverview(true)"></qc-strategy-board>

                        <!-- v3.2.0-T21: 回测参数 (v7.14 FR-1: 下拉动态拉取注册表) -->
                        <div class="card-title"><qc-icon name="sliders-horizontal" :size="14" /> 回测设置</div>
                        <!-- v7.31 (B2): 回测参数走 FilterBar 契约 — 标签/字段/动作区对齐全站 -->
                        <qc-filter-bar :fields="[{ key: 'strategy', label: '策略' }, { key: 'range', label: '回测区间' }, { key: 'capital', label: '初始资金（元）' }]">
                            <template #strategy>
                                <el-select class="w-select-md" v-model="backtestStrategy" size="small" placeholder="单选策略" :loading="!backtestStrategies.length" @change="pickBacktestStrategy">
                                    <el-option v-for="s in backtestStrategies" :key="s.id" :label="s.name + ' (' + s.id + ')'" :value="s.id" />
                                </el-select>
                            </template>
                            <template #range>
                                <div class="qc-filter-inline">
                                    <el-date-picker class="w-260" v-model="backtestRange" type="daterange" size="small" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" value-format="YYYY-MM-DD"/>
                                    <!-- v7.19 (T3.1): 快捷档 — 默认 18 个月，一键切换常用窗口，避免每次手点日历 -->
                                    <div class="qc-bt-quick" role="group" aria-label="回测区间快捷档">
                                        <el-button v-for="m in [6, 12, 18, 36]" :key="m" size="small"
                                                   :type="backtestMonths === m ? 'primary' : 'default'"
                                                   :plain="backtestMonths !== m" @click="setBacktestMonths(m)">{{ m }}个月</el-button>
                                    </div>
                                </div>
                            </template>
                            <template #capital>
                                <el-input-number class="w-140" v-model="backtestCapital" size="small" :min="10000" :step="100000"/>
                            </template>
                            <template #actions>
                                <el-button type="primary" size="small" @click="runBacktest" :loading="backtestRunning" :disabled="backtestRunning || (!backtestSelected.length && !backtestStrategy)">
                                    <qc-icon name="play" :size="14" /> {{ backtestSelected.length > 1 ? ('批量回测 (' + backtestSelected.length + ')') : '运行回测' }}
                                </el-button>
                                <el-button v-if="backtestRunning" size="small" @click="cancelBacktest">取消</el-button>
                            </template>
                        </qc-filter-bar>
                        <!-- v7.29: 任务进度 —— 重计算在独立子进程运行, 页面可继续操作 · v7.31 (B2): TaskProgress 契约 -->
                        <qc-task-progress v-if="backtestRunning" class="mb-12"
                                          label="回测计算中" :detail="backtestMessage || '独立子进程运行，可继续操作页面'"
                                          :percent="backtestProgress" status="running"
                                          @cancel="cancelBacktest"></qc-task-progress>
                        <!-- v7.19 (T3.1): 参数回显 — 让用户核对「我选的区间/资金」是否真被采用 -->
                        <div class="text-sm-tertiary-mt8" v-if="backtestResult && backtestResult.used_range">
                            本次回测口径：区间 {{ backtestResult.used_range }} · 初始资金
                            {{ backtestResult.initial_capital != null ? fmtNum(backtestResult.initial_capital) : '—' }} 元
                            <!-- v7.32 FR-1: 费用逐项来自后端 cost_profile，不再前端硬编码（原写死"费率0.03%/滑点0.1%"，与模型实际值不符） -->
                            <template v-if="backtestResult.cost_profile">
                                · 档位 {{ backtestResult.cost_profile.name }}
                                · 佣金 {{ fmtPct(backtestResult.cost_profile.commission_rate * 100, 3) }}
                                · 印花 {{ fmtPct(backtestResult.cost_profile.stamp_duty_rate * 100, 3) }}（仅卖）
                                · 过户 {{ fmtPct(backtestResult.cost_profile.transfer_fee_rate * 100, 4) }}
                                · 滑点 {{ fmtPct(backtestResult.cost_profile.slippage * 100, 3) }}
                                · 冲击 {{ fmtPct(backtestResult.cost_profile.impact * 100, 3) }}
                                · 往返成本 <b>{{ fmtPct(backtestResult.cost_profile.round_trip_rate * 100, 3) }}</b>
                            </template>
                            <span v-if="backtestResult.data_lag_days" class="qc-chip is-warning">
                                行情末端滞后 {{ backtestResult.data_lag_days }} 天
                            </span>
                        </div>
                        <!-- v7.14 (FR-3): 数据降级持久警示条 (不可作为研究结论) -->
                        <div v-if="backtestDegraded" class="qr-degraded-banner" role="alert">
                            <qc-icon name="alert-triangle" :size="14" /> 数据源不可达，以下结果基于模拟数据，不可作为研究结论
                        </div>
                        <!-- v7.24 FR-3: 可信度门禁未通过（未来函数/样本/口径）→ 阻断正常展示 -->
                        <div v-if="backtestResult && backtestResult.credible === false" class="qr-degraded-banner" role="alert">
                            <qc-icon name="alert-triangle" :size="14" /> 结论不可信：{{ (backtestResult.credibility_reasons || []).join('；') }}
                        </div>
                        <!-- 回测结果 -->
                        <!-- v7.29: 批量回测时指标卡只代表首个成功策略, 明确提示去看对比表 -->
                        <div v-if="backtestResult && backtestBatchRows.length > 1" class="text-sm-tertiary-mt8">
                            指标卡为首个成功策略（共 {{ backtestBatchRows.length }} 个），分策略对比与等权组合见下方
                        </div>
                        <template v-if="backtestResult">
                            <!-- v7.31 (FR-B3): 一级指标（决策用）带图标 + 标准尺寸；二级指标（金额解释）走 compact，
                                 形成「先看收益率/风险，再看金额」的阅读顺序。 -->
                            <div class="grid-auto-fit-140-mb16">
                                <qc-stat-card :value="fmtPct(backtestResult.total_return_pct)" label="总收益率 ⓘ" icon="trending-up" tone="brand"><el-tooltip content="区间累计收益率 = (期末净值 / 期初净值 - 1) × 100%" placement="top"></el-tooltip></qc-stat-card>
                                <qc-stat-card icon="calendar"><div class="stat-value text-lg" :title="backtestResult.annual_return_reason || ''">{{ backtestResult.sample_insufficient ? '样本不足（<18个月）' : fmtPct(backtestResult.annual_return_pct) }}</div>
                                    <el-tooltip content="年化收益 = 区间收益折算为 1 年期复利收益; 样本不足 18 个月时不输出年化" placement="top"></el-tooltip>
<div class="stat-label">年化收益 ⓘ</div></qc-stat-card>
                                <qc-stat-card :value="fmtPct(backtestResult.max_drawdown_pct)" label="最大回撤 ⓘ" icon="activity" tone="warning"><el-tooltip content="最大回撤 = 净值从峰值到谷底的最大跌幅, 负值表示亏损幅度" placement="top"></el-tooltip></qc-stat-card>
                                <qc-stat-card :value="fmtNum(backtestResult.sharpe_ratio)" label="夏普比率 ⓘ" icon="target"><el-tooltip content="夏普比率 = 年化超额收益 / 年化波动率; >1 较好, >2 优秀; 样本内交易数不足时 profit_factor 与 Kelly 仓位建议会显示 0.0(非异常)" placement="top"></el-tooltip></qc-stat-card>
                            </div>
                            <!-- v7.19 (T3.1): 金额口径的两张卡 — 「赚了多少钱」比百分比更直观；v7.31: 降为二级 compact -->
                            <div class="grid-auto-fit-140-mb16" v-if="backtestResult.final_equity !== ''">
                                <qc-stat-card size="compact" :value="fmtNum(backtestResult.final_equity)" label="期末权益（元）"></qc-stat-card>
                                <qc-stat-card size="compact"><div class="stat-value" :class="Number(backtestResult.total_pnl) >= 0 ? 'qc-pnl-up' : 'qc-pnl-down'">{{ Number(backtestResult.total_pnl) >= 0 ? '+' : '' }}{{ fmtNum(backtestResult.total_pnl) }}</div>
<div class="stat-label">总盈亏（元）</div></qc-stat-card>
                            </div>
                            <!-- v7.31 (FR-C3): 可信度审计 — DSR 剔除多重检验 / PBO 检验选择偏差 / Bootstrap 区间。
                                 不通过时必须在标题处显著标注，不允许只展示好看的指标。 -->
                            <div class="card mt-14 qc-audit">
                                <div class="card-title">
                                    <qc-icon name="shield" :size="16" /> 可信度审计
                                    <span class="text-sm-tertiary">DSR 剔除多重检验 · PBO 检验选择偏差 · Bootstrap 置信区间</span>
                                    <span v-if="credibilityAudit && credibilityAudit.conclusion" class="qc-chip qc-audit__verdict"
                                          :class="{ 'is-success': credibilityAudit.conclusion.level === '可用',
                                                    'is-warning': credibilityAudit.conclusion.level === '观察',
                                                    'is-danger': credibilityAudit.conclusion.level === '不可用',
                                                    'is-info': credibilityAudit.conclusion.level === '不足以判定' }">
                                        {{ credibilityAudit.conclusion.level }}
                                    </span>
                                </div>
                                <!-- v7.31 (FR-C4): 结论句 —— 系统直接给「能不能用」，并附判据，不让人自己猜 -->
                                <div v-if="credibilityAudit && credibilityAudit.conclusion" class="qc-audit__headline"
                                     :class="{ 'is-success': credibilityAudit.conclusion.level === '可用',
                                               'is-warning': credibilityAudit.conclusion.level === '观察',
                                               'is-danger': credibilityAudit.conclusion.level === '不可用' }">
                                    {{ credibilityAudit.conclusion.headline }}
                                </div>
                                <qc-state-panel v-if="credibilityAuditLoading" type="loading" size="sm"></qc-state-panel>
                                <qc-state-panel v-else-if="credibilityAuditError" type="error" size="sm"
                                                :title="credibilityAuditError"></qc-state-panel>
                                <template v-else-if="credibilityAudit">
                                    <div class="grid-auto-fit-140-mb16">
                                        <qc-stat-card :value="fmtNum(credibilityAudit.dsr && credibilityAudit.dsr.dsr, 3)"
                                                      label="DSR（需 ≥ 0.95）"
                                                      :tone="credibilityAudit.dsr && credibilityAudit.dsr.pass ? 'success' : 'warning'"
                                                      :icon="credibilityAudit.dsr && credibilityAudit.dsr.pass ? 'check' : 'alert-triangle'"></qc-stat-card>
                                        <qc-stat-card :value="credibilityAudit.pbo && credibilityAudit.pbo.pbo != null ? fmtNum(credibilityAudit.pbo.pbo, 3) : '未测'"
                                                      label="PBO（需 ≤ 0.5）"
                                                      :tone="credibilityAudit.pbo && credibilityAudit.pbo.pbo != null ? (credibilityAudit.pbo.pass ? 'success' : 'warning') : ''"
                                                      icon="layers"></qc-stat-card>
                                        <qc-stat-card :value="fmtNum(credibilityAudit.dsr && credibilityAudit.dsr.sharpe, 2)"
                                                      label="年化 Sharpe"
                                                      icon="trending-up"></qc-stat-card>
                                        <qc-stat-card :value="fmtNum(credibilityAudit.dsr && credibilityAudit.dsr.sr0, 2)"
                                                      label="零假设门槛 SR₀"
                                                      icon="target"></qc-stat-card>
                                    </div>
                                    <div v-if="credibilityAudit.bootstrap && credibilityAudit.bootstrap.annual_return" class="grid-auto-fit-140-mb16">
                                        <qc-stat-card :value="fmtPct(credibilityAudit.bootstrap.annual_return[0] * 100) + ' ~ ' + fmtPct(credibilityAudit.bootstrap.annual_return[1] * 100)"
                                                      label="年化 95% 区间" icon="bar-chart-3"></qc-stat-card>
                                        <qc-stat-card :value="fmtPct(credibilityAudit.bootstrap.max_drawdown[0] * 100) + ' ~ ' + fmtPct(credibilityAudit.bootstrap.max_drawdown[1] * 100)"
                                                      label="最大回撤 95% 区间" icon="activity"></qc-stat-card>
                                    </div>
                                    <div class="text-sm-tertiary-mt8">
                                        {{ credibilityAudit.note }}
                                        <template v-if="credibilityAudit.dsr && credibilityAudit.dsr.reason"> · {{ credibilityAudit.dsr.reason }}</template>
                                        <template v-if="credibilityAudit.pbo && credibilityAudit.pbo.reason"> · {{ credibilityAudit.pbo.reason }}</template>
                                        <template v-if="credibilityAudit.bootstrap && credibilityAudit.bootstrap.reason"> · {{ credibilityAudit.bootstrap.reason }}</template>
                                    </div>
                                    <div class="text-xs-tertiary mt-4">
                                        样本 {{ credibilityAudit.n_obs }} 日 · 试验次数 {{ credibilityAudit.n_trials }}（本次回测的策略数）
                                    </div>
                                </template>
                            </div>
                            <!-- v7.29: 多策略分策略对比 + 等权组合汇总 -->
                            <!-- v7.31 (B2): 批量回测对比表走 DataTable 契约 -->
                            <qc-data-table v-if="backtestBatchRows.length > 1" class="mb-12" :rows="backtestBatchRows"
                                           title="分策略对比" max-height="260">
                                <el-table-column prop="name" label="策略" min-width="160" show-overflow-tooltip></el-table-column>
                                <el-table-column label="状态" width="80">
                                    <template #default="p">
                                        <span v-if="p.row.ok" class="qc-pnl-up">成功</span>
                                        <span v-else class="qc-pnl-down" :title="p.row.error">失败</span>
                                    </template>
                                </el-table-column>
                                <el-table-column label="总收益" width="100">
                                    <template #default="p">{{ p.row.total_return_pct === '' ? '—' : fmtPct(p.row.total_return_pct) }}</template>
                                </el-table-column>
                                <el-table-column label="年化" width="100">
                                    <template #default="p">{{ p.row.annual_return_pct === '' ? '样本不足' : fmtPct(p.row.annual_return_pct) }}</template>
                                </el-table-column>
                                <el-table-column label="最大回撤" width="100">
                                    <template #default="p">{{ p.row.max_drawdown_pct === '' ? '—' : fmtPct(p.row.max_drawdown_pct) }}</template>
                                </el-table-column>
                                <el-table-column label="夏普" width="90">
                                    <template #default="p">{{ fmtNum(p.row.sharpe_ratio) }}</template>
                                </el-table-column>
                                <el-table-column label="期末权益" width="130">
                                    <template #default="p">{{ fmtNum(p.row.final_equity) }}</template>
                                </el-table-column>
                                <el-table-column label="总盈亏" width="130">
                                    <template #default="p">{{ fmtNum(p.row.total_pnl) }}</template>
                                </el-table-column>
                            </qc-data-table>
                            <div v-if="backtestBatchRows.length > 1 && backtestPortfolio && backtestPortfolio.ok" class="grid-auto-fit-140-mb16">
                                <qc-stat-card :value="fmtPct(backtestPortfolio.metrics.total_return)" label="等权组合总收益"></qc-stat-card>
                                <qc-stat-card :value="backtestPortfolio.metrics.annual_return == null ? '样本不足' : fmtPct(backtestPortfolio.metrics.annual_return)" label="等权组合年化"></qc-stat-card>
                                <qc-stat-card :value="fmtPct(backtestPortfolio.metrics.max_drawdown)" label="等权组合最大回撤"></qc-stat-card>
                                <qc-stat-card :value="fmtNum(backtestPortfolio.metrics.sharpe_ratio)" label="等权组合夏普"></qc-stat-card>
                            </div>
                            <div class="w-100-h320" id="backtestEquityChart"></div>
                            <div class="text-sm-tertiary-mt8">
                                {{ backtestResult.message || '' }}
                            </div>
                        </template>
                        <qc-state-panel v-else-if="backtestError" type="error" :title="t('state.backtestError')" :desc="t('state.descBacktest')" @retry="runBacktest"></qc-state-panel>
                        <qc-state-panel v-else type="empty" icon="bar-chart-3" title="准备开始回测" desc="选择策略和日期范围后点击「运行回测」" action-text="去选择策略" action-key="go_strategy"></qc-state-panel>
                    </qc-page-shell>
                    <!-- 5.1.0 (T-5.1.4): 研究历史子页 (实验持久化列表/对比) -->
                    <qc-page-shell v-else-if="currentSubPage === 'research-history'"
                                   title="研究记录" subtitle="因子 IC / 分层 / 扫描 / 回测 的统一实验入口" density="compact">
                        <!-- 类型过滤 -->
                        <div class="flex-wrap-gap-12-mb16-c">
                            <el-radio-group v-model="researchHistoryType" size="small" @change="loadResearchHistory">
                                <el-radio-button value="">全部</el-radio-button>
                                <el-radio-button value="factor_ic">因子IC</el-radio-button>
                                <el-radio-button value="layer">分层</el-radio-button>
                                <el-radio-button value="sweep">扫描</el-radio-button>
                                <el-radio-button value="backtest">回测</el-radio-button>
                                <el-radio-button value="timing_matrix">择时矩阵</el-radio-button>
                                <el-radio-button value="timing">择时</el-radio-button>
                                <el-radio-button value="market_state">市场状态</el-radio-button>
                            </el-radio-group>
                            <span class="text-sm-tertiary">勾选 ≤10 条可对比</span>
                            <el-button size="small" :loading="researchExportLoading" @click="exportResearchHistory"><qc-icon name="download" :size="14" /> 导出 CSV</el-button>
                        </div>
                        <qc-state-panel v-if="researchHistoryLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="researchHistoryError" type="error" title="研究记录加载失败" :desc="t('state.descNetwork')" @retry="loadResearchHistory"></qc-state-panel>
                        <qc-state-panel v-else-if="!researchHistory.length" type="empty" icon="flask-conical" title="暂无研究实验" desc="运行因子IC / 分层 / 参数扫描 / 回测后，结果将自动记录在此" action-text="刷新数据" action-key="refresh"></qc-state-panel>
                        <template v-else>
                            <!-- 对比按钮 -->
                            <div v-if="researchHistorySelected.length >= 2" class="flex-c-gap-8 mb-12">
                                <el-button size="small" type="primary" :loading="researchCompareLoading" @click="runResearchCompare"><qc-icon name="bar-chart-3" :size="14" /> 对比所选 ({{ researchHistorySelected.length }})</el-button>
                                <el-button size="small" @click="researchHistorySelected = []">清空选择</el-button>
                            </div>
                            <!-- 对比结果 -->
                            <div v-if="researchCompareRows.length" class="card mb-12">
                                <div class="card-title"><qc-icon name="trending-up" :size="16" /> 实验对比</div>
                                <div class="table-container">
                                    <table class="bt-compare-table">
                                        <thead>
                                            <tr>
                                                <th>实验</th>
                                                <th>类型</th>
                                                <th>IC均值</th>
                                                <th>ICIR</th>
                                                <th>胜率</th>
                                                <th>年化</th>
                                                <th>回撤</th>
                                                <th>夏普</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            <tr v-for="row in researchCompareRows" :key="row.id">
                                                <td>{{ researchSubjectLabel(row) }}</td>
                                                <td>{{ researchTypeLabel(row.type) }}</td>
                                                <td>{{ row.summary.ic_mean != null ? fmtNum(row.summary.ic_mean) : '—' }}</td>
                                                <td>{{ row.summary.icir != null ? fmtNum(row.summary.icir) : '—' }}</td>
                                                <td>{{ row.summary.win_rate != null ? fmtNum(row.summary.win_rate) + '%' : '—' }}</td>
                                                <td>{{ row.summary.annual_return != null ? fmtNum(row.summary.annual_return) + '%' : '—' }}</td>
                                                <td>{{ row.summary.max_drawdown != null ? fmtNum(row.summary.max_drawdown) + '%' : '—' }}</td>
                                                <td>{{ row.summary.sharpe_ratio != null ? fmtNum(row.summary.sharpe_ratio) : '—' }}</td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                            <!-- 实验列表 -->
                            <div v-for="exp in researchHistory" :key="exp.id" class="card mb-12">
                                <div class="flex-between-start-wrap">
                                    <div class="flex-c-gap-8">
                                        <el-checkbox :model-value="researchHistorySelected.includes(exp.id)"
                                            @change="toggleResearchSelect(exp.id)"></el-checkbox>
                                        <span class="strategy-name">{{ researchSubjectLabel(exp) }}</span>
                                        <span class="strategy-tag">{{ researchTypeLabel(exp.type) }}</span>
                                        <span class="text-xs-tertiary ml-8">{{ exp.created_at }}</span>
                                    </div>
                                    <div class="flex-c-gap-8">
                                        <el-button size="small" link type="primary" @click="toggleResearchDetail(exp.id)">详情</el-button>
                                        <el-button size="small" link type="danger" @click="deleteResearchHistory(exp.id)">删除</el-button>
                                    </div>
                                </div>
                                <div class="flex-wrap-gap-12-mb16-c mt-8">
                                    <span v-if="exp.summary.ic_mean != null" class="text-sm-secondary">IC均值 <strong>{{ fmtNum(exp.summary.ic_mean) }}</strong></span>
                                    <span v-if="exp.summary.icir != null" class="text-sm-secondary">ICIR <strong>{{ fmtNum(exp.summary.icir) }}</strong></span>
                                    <span v-if="exp.summary.win_rate != null" class="text-sm-secondary">胜率 <strong>{{ fmtPct(exp.summary.win_rate) }}</strong></span>
                                    <span v-if="exp.summary.annual_return != null" class="text-sm-secondary">年化 <strong>{{ fmtPct(exp.summary.annual_return) }}</strong></span>
                                    <span v-if="exp.summary.max_drawdown != null" class="text-sm-secondary">回撤 <strong>{{ fmtPct(exp.summary.max_drawdown) }}</strong></span>
                                    <span v-if="exp.summary.sharpe_ratio != null" class="text-sm-secondary">夏普 <strong>{{ fmtNum(exp.summary.sharpe_ratio) }}</strong></span>
                                    <span v-if="exp.summary.monotonic != null" class="text-sm-secondary">单调 <strong>{{ exp.summary.monotonic ? '✓' : '✗' }}</strong></span>
                                    <span v-if="exp.summary.spread != null" class="text-sm-secondary">多空价差 <strong>{{ fmtPct(exp.summary.spread) }}</strong></span>
                                    <span v-if="exp.summary.best_param" class="text-sm-secondary">最优参数 <strong>{{ JSON.stringify(exp.summary.best_param) }}</strong></span>
                                </div>
                                <div v-if="exp.date_range && exp.date_range.length" class="text-xs-tertiary">区间 {{ exp.date_range.join(' → ') }} · v{{ exp.app_version }}</div>
                                <template v-if="researchDetailId === exp.id">
                                    <div class="card mt-8">
                                        <div class="card-title">实验详情 <span class="text-sm-tertiary">{{ researchTypeLabel(exp.type) }} · {{ exp.id }}</span></div>
                                        <div class="grid-auto-fit-140-mb16 mt-8">
                                            <qc-stat-card v-if="exp.summary && exp.summary.ic_mean != null" :value="fmtNum(exp.summary.ic_mean, 4)" label="IC 均值"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.icir != null" :value="fmtNum(exp.summary.icir)" label="ICIR"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.annual_return != null" :value="fmtPct(exp.summary.annual_return)" label="年化"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.max_drawdown != null" :value="fmtPct(exp.summary.max_drawdown)" label="最大回撤"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.sharpe_ratio != null" :value="fmtNum(exp.summary.sharpe_ratio)" label="夏普"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.win_rate != null" :value="fmtPct(exp.summary.win_rate)" label="胜率"></qc-stat-card>
                                        </div>
                                        <div class="text-sm-tertiary-mt8">实验 ID {{ exp.id }} · 版本 v{{ exp.app_version || '—' }}<span v-if="exp.created_at"> · 生成于 {{ exp.created_at }}</span></div>
                                        <div v-if="exp.date_range && exp.date_range.length" class="text-sm-tertiary mt-4">区间 {{ exp.date_range.join(' → ') }}</div>
                                        <div v-if="exp.params && Object.keys(exp.params).length" class="text-sm-tertiary mt-4">参数 {{ JSON.stringify(exp.params) }}</div>
                                        <el-collapse class="mt-8">
                                            <el-collapse-item name="raw" title="完整原始记录 (JSON)">
                                                <pre class="research-detail-pre">{{ JSON.stringify(exp, null, 2) }}</pre>
                                            </el-collapse-item>
                                        </el-collapse>
                                    </div>
                                </template>
                            </div>
                        </template>
                    </qc-page-shell>
                    <!-- v3.17.2 FR-3.17.2 市场复盘代码起点 -->
                    <div v-else-if="currentSubPage === 'market-review'" class="card market-review-card">
                        <!-- V6.1 (PRD-6.1 F3): 移除页内标题, 保留操作 (返回/刷新) -->
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <el-button v-if="selectedReviewDate" size="small" @click="selectedReviewDate = ''">← 返回列表</el-button>
                                <el-button size="small" @click="loadMarketReviews" aria-label="刷新市场复盘"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>

                        <!-- V5.15 (F8.2): 双栏 — 左日期中栏 (指标摘要) + 右内容 (列表/详情) -->
                        <div class="market-review-split" data-split-root>
                            <!-- 左: 日期中栏 (类似复盘日历) -->
                            <div class="market-review-date-list">
                                <div class="market-review-date-list-head">
                                    <span>复盘日期</span>
                                    <el-button size="small" text @click="loadMarketReviews" aria-label="刷新复盘日期"><qc-icon name="refresh" :size="14" /></el-button>
                                </div>
                                <div v-if="marketReviewLoading" class="color-secondary market-review-date-empty">加载中…</div>
                                <div v-else-if="!marketReviews.length" class="color-secondary market-review-date-empty">暂无复盘日期</div>
                                <!-- 6.3.1 (T-6.3.1.2): 复盘日期逐交易日累积可超 200 行 → 虚拟滚动 (行高常量 66px, 见 layout.css) -->
                                <qc-virtual-list v-else class="market-review-date-items" :items="marketReviews" :row-height="66" :aria-label="t('a11y.reviewDateList')">
                                    <template #default="{ item }">
                                    <div class="market-review-date-item"
                                         :class="{ 'is-active': item.date === selectedReviewDate }" role="button" tabindex="0"
                                         :aria-current="item.date === selectedReviewDate ? 'true' : null"
                                         @click="toggleMarketReviewDate(item.date)"
                                         @keydown.enter.prevent="toggleMarketReviewDate(item.date)"
                                         @keydown.space.prevent="toggleMarketReviewDate(item.date)">
                                        <div class="market-review-date-item-date">{{ item.date }}</div>
                                        <div class="market-review-date-item-meta">
                                            <span>赚钱 <b :class="(item.summary && item.summary.money_effect > 0) ? 'is-rise' : ((item.summary && item.summary.money_effect < 0) ? 'is-fall' : '')">{{ fmtPct(item.summary && item.summary.money_effect) }}</b></span>
                                            <span>情绪 <b :class="(item.summary && item.summary.emotion_score != null && item.summary.emotion_score >= 0.8) ? 'meta-emotion-hot' : ((item.summary && item.summary.emotion_score != null && item.summary.emotion_score < 0.6) ? 'meta-emotion-cold' : '')">{{ fmtEmotion(item.summary && item.summary.emotion_score) }}</b></span>
                                            <span>涨停 <b>{{ item.summary && item.summary.zt_count != null ? item.summary.zt_count : '—' }}</b></span>
                                        </div>
                                    </div>
                                    </template>
                                </qc-virtual-list>
                            </div>
                            <div class="split-divider" data-split-resize></div>
                            <!-- 右: 内容 (列表 / 详情) -->
                            <div class="market-review-split-content">
                            <!-- ===== 列表视图 ===== -->
                            <template v-if="!selectedReviewDate">
                                <qc-state-panel v-if="marketReviewLoading" type="loading"></qc-state-panel>
                                <qc-state-panel v-else-if="marketReviewError" type="error" title="复盘列表加载失败"
                                    :desc="t('state.descNetwork')" @retry="loadMarketReviews"></qc-state-panel>
                                <qc-state-panel v-else-if="!marketReviews.length" type="empty" icon="file-text" title="暂无市场复盘"
                                    desc="尚未生成任何市场复盘报告" action-text="刷新数据" action-key="refresh" @retry="loadMarketReviews"></qc-state-panel>
                                <div v-else>
                                    <div class="flex-wrap mb-4">
                                        <qc-stat-card icon="file-text" :value="marketReviews.length" label="复盘总数"></qc-stat-card>
                                        <qc-stat-card icon="calendar" :value="marketReviews[0] ? marketReviews[0].date : '—'" label="最新复盘"></qc-stat-card>
                                    </div>
                                    <!-- 6.3.1 (T-6.3.1.2): 复盘列表逐交易日累积可超 200 行 → 虚拟滚动 (行高常量 60px, 见 themes.css) -->
                                    <qc-virtual-list class="market-review-list market-review-list-vlist" :items="marketReviews" :row-height="60" :aria-label="t('a11y.dailyReviewList')">
                                        <template #default="{ item }">
                                        <div class="market-review-row"
                                             tabindex="0" role="button" :aria-label="t('a11y.viewMarketReview', { date: item.date })"
                                             @click="openMarketReview(item.date)"
                                             @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)">
                                            <div class="market-review-row-main">
                                                <span class="market-review-date">{{ item.date }}</span>
                                                <span class="market-review-badge market-review-ai-badge">AI 解读</span>
                                                <span v-for="(src, i) in marketReviewSrcEntries(item.data_sources)" :key="i"
                                                      class="market-review-src" :class="{ 'is-unavailable': src.unavailable }">
                                                    {{ src.label }} {{ src.value }}
                                                </span>
                                            </div>
                                            <span class="market-review-arrow">›</span>
                                        </div>
                                        </template>
                                    </qc-virtual-list>
                                </div>
                            </template>

                        <!-- ===== 详情视图 ===== -->
                        <template v-else>
                            <div class="market-review-detail-head">
                                <el-button size="small" @click="backToMarketReviewList">返回列表</el-button>
                                <span class="market-review-detail-date">{{ selectedReviewDate }}</span>
                            </div>
                            <qc-state-panel v-if="marketReviewDetailLoading" type="loading"></qc-state-panel>
                            <qc-state-panel v-else-if="marketReviewDetailError" type="error" title="复盘详情加载失败"
                                :desc="t('state.descNetwork')" @retry="loadMarketReviewDetail(selectedReviewDate)"></qc-state-panel>
                            <template v-else-if="marketReviewDetail">
                                <!-- ① 三大指数表现 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">三大指数表现</div>
                                    <div v-if="marketReviewDetail.market && marketReviewDetail.market.indexes && marketReviewDetail.market.indexes.length" class="market-review-index-grid">
                                        <div v-for="idx in marketReviewDetail.market.indexes" :key="idx.code" class="market-review-index-card">
                                            <div class="market-review-index-name">{{ idx.name }}</div>
                                            <div class="market-review-index-close">{{ idx.close != null ? Number(idx.close).toFixed(2) : '--' }}</div>
                                            <div class="market-review-index-chg" :class="marketReviewChgClass(idx.pct_chg)">{{ marketReviewChgText(idx.pct_chg) }}</div>
                                        </div>
                                    </div>
                                    <div v-else class="market-review-unavailable">指数数据不可达</div>
                                </div>

                                <!-- ② 领涨 / 领跌板块 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">板块表现</div>
                                    <div class="market-review-sector-grid">
                                        <div class="market-review-sector-col">
                                            <div class="market-review-sector-col-title up">领涨板块</div>
                                            <div v-if="marketReviewDetail.sectors && marketReviewDetail.sectors.leader && marketReviewDetail.sectors.leader.length" class="market-review-sector-list">
                                                <div v-for="s in marketReviewDetail.sectors.leader.slice(0, 3)" :key="s.name" class="market-review-sector-row">
                                                    <span class="market-review-sector-name">{{ s.name }}</span>
                                                    <span class="market-review-sector-chg" :class="marketReviewChgClass(s.pct_chg)">{{ marketReviewChgText(s.pct_chg) }}</span>
                                                </div>
                                            </div>
                                            <div v-else class="market-review-unavailable">板块数据不可达</div>
                                        </div>
                                        <div class="market-review-sector-col">
                                            <div class="market-review-sector-col-title down">领跌板块</div>
                                            <div v-if="marketReviewDetail.sectors && marketReviewDetail.sectors.laggard && marketReviewDetail.sectors.laggard.length" class="market-review-sector-list">
                                                <div v-for="s in marketReviewDetail.sectors.laggard.slice(0, 3)" :key="s.name" class="market-review-sector-row">
                                                    <span class="market-review-sector-name">{{ s.name }}</span>
                                                    <span class="market-review-sector-chg" :class="marketReviewChgClass(s.pct_chg)">{{ marketReviewChgText(s.pct_chg) }}</span>
                                                </div>
                                            </div>
                                            <div v-else class="market-review-unavailable">板块数据不可达</div>
                                        </div>
                                    </div>
                                </div>

                                <!-- ③ 资金流向 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">资金流向</div>
                                    <div v-if="marketReviewDetail.moneyflow && marketReviewDetail.moneyflow.detail && marketReviewDetail.moneyflow.detail !== '数据不可达'" class="market-review-text">
                                        {{ marketReviewDetail.moneyflow.detail }}
                                    </div>
                                    <div v-else class="market-review-unavailable">资金流向数据不可达</div>
                                </div>

                                <!-- ④ 涨跌家数 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">市场情绪</div>
                                    <div v-if="marketReviewDetail.sentiment && marketReviewDetail.sentiment.up_down" class="market-review-updown">
                                        <span class="market-review-updown-item up">上涨 {{ marketReviewDetail.sentiment.up_down.up }} 家</span>
                                        <span class="market-review-updown-item down">下跌 {{ marketReviewDetail.sentiment.up_down.down }} 家</span>
                                    </div>
                                    <div v-else class="market-review-text muted">{{ (marketReviewDetail.sentiment && marketReviewDetail.sentiment.note) || '涨跌家数暂缺' }}</div>
                                </div>

                                <!-- ⑤ AI 解读 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">AI 解读</div>
                                    <div class="market-review-ai-summary">{{ marketReviewDetail.ai_summary || '暂无解读' }}</div>
                                </div>
                            </template>
                            </template>
                            </div><!-- /.market-review-split-content -->
                            </div><!-- /.market-review-split -->
                    </div>

                    <!-- v7.11 (FR-7.11-2): 形态匹配实验室 — 消费 /api/pattern/* (v7.6 交付域的前端入口) -->
                    <div v-else-if="currentSubPage === 'pattern-lab'" class="card">
                        <qc-pattern-lab></qc-pattern-lab>
                    </div>

                    <!-- v7.11 (FR-7.11-3): 策略市场 — 消费 /api/marketplace/* (v7.10 交付域的前端入口) -->
                    <div v-else-if="currentSubPage === 'marketplace'" class="card">
                        <qc-marketplace-panel></qc-marketplace-panel>
                    </div>
                </div>`;
