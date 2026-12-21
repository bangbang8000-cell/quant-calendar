// 6.3.0 (T-6.3.0.5): 系统页模板片段 一 —— 由 system-page.js 原内联模板逐字符切出
// 装配见同目录 view.js（按 + 顺序拼接 = 拆分前原模板，指纹逐项对拍）
window.__quantModules = window.__quantModules || {};
window.__quantModules.systemPage = window.__quantModules.systemPage || {};
window.__quantModules.systemPage.part1 = `
                <div v-if="currentPage === 'system' || currentPage === 'ops'" key="system" class="system-page-root qc-density-compact">
                    <div v-if="currentSubPage === 'status'" class="card system-status-card">
                        <div class="card-title flex-between">
                            <span>状态概览</span>
                            <div class="flex-c-gap-8">
                                <span class="text-sm-secondary" v-if="dashboardData.latest_date"><qc-icon name="calendar" :size="14" /> {{ dashboardData.latest_date }}</span>
                            </div>
                        </div>
                        <!-- v7.36 (R3 / PAG-08): 系统健康总分 + 4 个关键状态 -->
                        <div class="health-dashboard" :class="'is-' + healthDashboard.key">
                            <div class="health-score">
                                <div class="health-score-value">{{ healthDashboard.score }}</div>
                                <div class="health-score-label">系统健康 · {{ healthDashboard.level }}</div>
                            </div>
                            <div class="health-status-grid">
                                <div v-for="h in healthDashboard.items" :key="h.label" class="health-status-item" :class="{ 'is-ok': h.ok }">
                                    <span class="health-status-dot" aria-hidden="true"></span>
                                    <span class="health-status-label">{{ h.label }}</span>
                                    <b>{{ h.text }}</b>
                                </div>
                            </div>
                        </div>
                        <div class="status-grid">
                            <div class="status-item">
                                <div class="status-icon"><qc-icon name="trending-up" :size="18" /></div>
                                <div class="status-info">
                                    <div class="status-label">{{ t('system.stockData') }}</div>
                                    <div class="status-value color-primary">{{ stockCount || '---' }} {{ t('common.unitStock') }}</div>
                                </div>
                            </div>
                            <div class="status-item">
                                <div class="status-icon"><qc-icon name="target" :size="18" /></div>
                                <div class="status-info">
                                    <div class="status-label">{{ t('system.strategyData') }}</div>
                                    <div class="status-value color-primary">{{ dashboardData.stats?.strategy_count || '---' }} 个</div>
                                </div>
                            </div>
                            <div class="status-item clickable" @click="currentSubPage = 'autoeval'" title="点击配置 AI 自动评估">
                                <div class="status-icon"><qc-icon name="bot" :size="18" /></div>
                                <div class="status-info">
                                    <div class="status-label">{{ t('system.aiService') }}</div>
                                    <!-- V6.6: 已配置/未配置 品牌强调色，非语义三态，保留内联 -->
                                    <div class="status-value" :style="{color: aiStatus === 'ok' ? 'var(--primary-text)' : 'var(--text-secondary)'}">
                                        {{ aiStatus === 'ok' ? t('system.ok') : t('system.needsConfig') }}
                                    </div>
                                </div>
                            </div>
                            <div class="status-item clickable" @click="currentSubPage = 'config'" title="点击配置飞书推送">
                                <div class="status-icon"><qc-icon name="message-circle" :size="18" /></div>
                                <div class="status-info">
                                    <div class="status-label">{{ t('system.feishuPush') }}</div>
                                    <!-- V6.6: 已配置/未配置 品牌强调色，非语义三态，保留内联 -->
                                    <div class="status-value" :style="{color: feishuConfig.webhook_url ? 'var(--primary-text)' : 'var(--text-secondary)'}">
                                        {{ feishuConfig.webhook_url ? t('system.configured') : t('system.notConfigured') }}
                                    </div>
                                </div>
                            </div>
                            <div class="status-item clickable" @click="currentSubPage = 'datasource'" title="点击配置数据源">
                                <div class="status-icon"><qc-icon name="bar-chart-3" :size="18" /></div>
                                <div class="status-info">
                                    <div class="status-label">{{ t('system.tushare') }}</div>
                                    <!-- V6.6: 已连接/未连接 品牌强调色，非语义三态，保留内联 -->
                                    <div class="status-value" :style="{color: tushareStatus === 'connected' ? 'var(--primary-text)' : 'var(--text-secondary)'}">
                                        {{ tushareStatus === 'connected' ? t('system.connected') : t('system.notConnected') }}
                                    </div>
                                </div>
                            </div>
                            <div class="status-item">
                                <div class="status-icon"><qc-icon name="calendar" :size="18" /></div>
                                <div class="status-info">
                                    <div class="status-label">{{ t('system.tradeCalendar') }}</div>
                                    <div class="status-value color-primary">{{ tradeDateCount || '---' }} {{ t('system.unitDays') }}</div>
                                </div>
                            </div>
                            <div class="status-item">
                                <div class="status-icon"><qc-icon name="sparkles" :size="18" /></div>
                                <div class="status-info">
                                    <div class="status-label">{{ t('system.poolStocks') }}</div>
                                    <div class="status-value color-primary">{{ currentPoolSize }} {{ t('common.unitStock') }}</div>
                                </div>
                            </div>
                            <!-- v7.37 (R4 / R4-15): 补第 8 张指标卡, 4 列栅格不再出现尾行空洞 -->
                            <div class="status-item">
                                <div class="status-icon"><qc-icon name="database" :size="18" /></div>
                                <div class="status-info">
                                    <div class="status-label">数据日期</div>
                                    <div class="status-value color-primary">{{ dashboardData.latest_date || '---' }}</div>
                                </div>
                            </div>
                        </div>

                        <!-- V5.0 (T-5.0.6): 健康与可靠性面板 — 数据新鲜度/自愈时间线/启动自检/数据源可用性 -->
                        <div class="card mt-24">
                            <div class="card-title flex-between">
                                <span><qc-icon name="activity" :size="14" /> 健康与可靠性 <span class="text-xs-tertiary" v-if="healthUpdatedAt">· 更新于 {{ healthUpdatedAt }}</span></span>
                                <el-button size="small" :loading="healthLoading" @click="refreshHealth">刷新</el-button>
                            </div>
                            <qc-state-panel v-if="healthError" type="error" :title="healthError" :desc="t('state.descRetryHealth')" @retry="refreshHealth"></qc-state-panel>
                            <!-- v7.37 (R4 / R4-15): 三段空态垂直堆叠占满整页 — 全部为空时合并为一张面板 -->
                            <qc-state-panel v-else-if="healthAllEmpty" type="empty" icon="activity" :title="t('common.emptyTitle')" action-text="刷新" @action="refreshHealth" @retry="refreshHealth"></qc-state-panel>
                            <template v-else>

                            <!-- 启动自检摘要 -->
                            <div class="flex-c-gap-8 mb-12" v-if="startupReport">
                                <span class="health-badge qc-text-success">自检 ok {{ startupReport.ok_count }}</span>
                                <span class="health-badge qc-text-warning" v-if="startupReport.warn_count">warn {{ startupReport.warn_count }}</span>
                                <span class="health-badge qc-text-error" v-if="startupReport.fail_count">fail {{ startupReport.fail_count }}</span>
                                <span class="health-badge" :class="startupReport.healthy ? 'qc-text-success' : 'qc-text-error'">{{ startupReport.healthy ? '健康' : '不健康' }}</span>
                                <span class="text-xs-tertiary" v-if="startupReport.ts">· {{ startupReport.ts }}</span>
                            </div>
                            <div class="text-sm-tertiary mb-12" v-else>启动自检报告尚未生成（服务重启后自动生成）</div>

                            <!-- 数据新鲜度 -->
<!-- 数据新鲜度 -->
                            <!-- V5.3.0 (T-5.3.6.2): 数据旧了 告警条 -->
                            <div v-if="staleAssetCount > 0" class="health-stale-banner">
                                <qc-icon name="alert-triangle" :size="14" /> 数据已过期: {{ staleAssetCount }} 项资产 (点击刷新数据源)
                                <el-button size="small" class="ml-8" @click="refreshHealth">重新检查</el-button>
                            </div>
                            <div class="health-section-title"><qc-icon name="calendar" :size="14" /> 数据新鲜度</div>
                            <el-table v-if="freshnessData.items && freshnessData.items.length" :data="freshnessData.items" size="small" v-loading="healthLoading" max-height="360" class="health-freshness-table" style="width:100%">
                                <el-table-column prop="name" label="资产" min-width="150" />
                                <el-table-column label="状态" width="90">
                                    <template #default="{ row }">
                                        <!-- V6.6: statusColor() 函数枚举映射色，保留内联 -->
                                        <span :style="{color: statusColor(row.status)}">{{ statusLabel(row.status) }}</span>
                                    </template>
                                </el-table-column>
                                <el-table-column prop="latest_date" label="最新日期" width="120" />
                                <el-table-column prop="last_update" label="最后更新" min-width="160" />
                                <el-table-column prop="age_hours" label="距今(时)" width="90" />
                            </el-table>
                            <qc-state-panel v-else type="empty" icon="calendar" :title="t('common.emptyTitle')" action-text="刷新" @action="refreshHealth" @retry="refreshHealth"></qc-state-panel>

                            <!-- 自愈时间线 -->
                            <div class="health-section-title mt-20"><qc-icon name="settings" :size="14" /> 自愈时间线（最近 {{ healHistory.length }} 次）</div>
                            <div v-if="healHistory.length" class="heal-list">
                                <div v-for="(h, i) in healHistory" :key="i" class="heal-row">
                                    <span class="text-xs-tertiary heal-ts">{{ h.ts }}</span>
                                    <span class="heal-action">{{ h.action }}</span>
                                    <span class="text-xs-tertiary">{{ h.target }}</span>
                                    <span :class="h.ok ? 'qc-text-success' : 'qc-text-error'"><qc-icon :name="h.ok ? 'check' : 'x'" :size="14" /></span>
                                    <span class="text-xs-tertiary heal-summary">{{ h.summary }}</span>
                                </div>
                            </div>
                            <qc-state-panel v-else type="empty" icon="activity" :title="t('common.emptyTitle')" action-text="刷新" @action="refreshHealth" @retry="refreshHealth"></qc-state-panel>

                            <!-- 数据源可用性 -->
                            <div class="health-section-title mt-20"><qc-icon name="radio-tower" :size="14" /> 数据源可用性</div>
                            <div class="flex-c-gap-12-wrap" v-if="sourceHealth.data_sources && sourceHealth.data_sources.length">
                                <div v-for="s in sourceHealth.data_sources" :key="s.name" class="health-source-item">
                                    <span class="source-name">{{ s.name }}</span>
                                    <span :class="sourceOk(s) ? 'qc-text-success' : 'qc-text-error'">{{ sourceOk(s) ? '正常' : '降级' }}</span>
                                    <span class="text-xs-tertiary" v-if="s.success_rate != null">成功率 {{ s.success_rate }}%</span>
                                    <span class="text-xs-tertiary" v-if="s.avg_ms != null">· {{ s.avg_ms }}ms</span>
                                </div>
                            </div>
                            <qc-state-panel v-else type="empty" icon="database" :title="t('common.emptyTitle')" action-text="刷新" @action="refreshHealth" @retry="refreshHealth"></qc-state-panel>
                            </template>
                        </div>

                        <!-- V6.6.1 (PRD F-6.6.8 方案A): 操作审计 — 自 about 归位至运行监控 (仅管理员可见) -->
                        <div class="card mt-24" v-if="currentUser?.role === 'admin'">
                            <div class="card-title flex-between">
                                <span><qc-icon name="shield" :size="14" /> 操作审计 <span class="text-sm-tertiary">(管理员)</span></span>
                                <el-button size="small" @click="loadAuditLogs" :loading="auditLoading">刷新</el-button>
                            </div>
                            <!-- 6.4.3 (FR-648 第 2 条): 审计记录条数无上限, 改用虚拟滚动 -->
                            <qc-virtual-list v-if="auditLogs.length" class="audit-list-vlist vlist-max-h-420"
                                             :items="auditLogs" :row-height="38" aria-label="操作审计记录">
                                <template #default="{ item: l }">
                                    <div class="audit-row">
                                        <span class="audit-action">{{ l.action }}</span>
                                        <span class="text-sm">{{ l.username }}</span>
                                        <span class="text-sm-tertiary">{{ l.ts }}</span>
                                        <span class="text-sm-tertiary audit-detail">{{ l.detail }}</span>
                                    </div>
                                </template>
                            </qc-virtual-list>
                            <div v-else class="text-sm-tertiary m-0-0-12">暂无审计记录</div>
                        </div>

                    </div>

                    <!-- v7.28.1: 「系统配置」与「基础配置」合并 — 配置管理/限速已并入 feature 同页渲染,
                         此处不再保留独立 config 分支 (旧深链 #system/feature 由 LEGACY_SUB 重定向) -->

                    <!-- V6.0 (P1-3): health — 数据源健康独立子页 -->
                    <div v-else-if="currentSubPage === 'health'">
                        <div class="card">
                            <div class="card-title flex-between">
                                <span><qc-icon name="bar-chart-3" :size="14" /> 数据源健康</span>
                                <el-button size="small" :loading="healthLoading" @click="refreshHealth">刷新</el-button>
                            </div>
                            <qc-state-panel v-if="healthError" type="error" :title="healthError" :desc="t('state.descRetryHealth')" @retry="refreshHealth"></qc-state-panel>
                            <template v-else>
                            <div class="section-block-top">
                                <div class="section-title-base"><qc-icon name="radio-tower" :size="14" /> 数据源可用性</div>
                                <div class="flex-c-gap-12-wrap" v-if="sourceHealth.data_sources && sourceHealth.data_sources.length">
                                    <div v-for="s in sourceHealth.data_sources" :key="s.name" class="health-source-item">
                                        <span class="source-name">{{ s.name }}</span>
                                        <span :class="sourceOk(s) ? 'qc-text-success' : 'qc-text-error'">{{ sourceOk(s) ? '正常' : '降级' }}</span>
                                        <span class="text-xs-tertiary" v-if="s.success_rate != null">成功率 {{ s.success_rate }}%</span>
                                        <span class="text-xs-tertiary" v-if="s.avg_ms != null">· {{ s.avg_ms }}ms</span>
                                    </div>
                                </div>
                                <!-- v7.57.3: 数据源健康空态给出具体标题；描述随加载态切换，避免用户误判为无数据 -->
                                <qc-state-panel v-else type="empty" icon="database" title="暂无数据源健康数据" :desc="healthLoading ? t('common.loading') : t('common.emptyDesc')" action-text="刷新" @action="refreshHealth" @retry="refreshHealth"></qc-state-panel>
                            </div>
                            <div class="section-block-top">
                                <div class="section-title-base"><qc-icon name="refresh" :size="14" /> 路由状态</div>
                                <div class="usage-src-grid" v-if="(healthDetail.data_sources || []).length">
                                    <div class="usage-src-card" :class="ds.routing_status === 'cooling' ? 'is-degraded' : ''" v-for="(ds, i) in healthDetail.data_sources" :key="i">
                                        <div class="usage-src-head">
                                            <span class="usage-src-name">{{ ds.name }}</span>
                                            <span :class="ds.routing_status === 'cooling' ? 'chip-warning' : 'chip-success'">{{ ds.routing_status === 'cooling' ? '冷却中' : '参与路由' }}</span>
                                        </div>
                                        <div class="usage-src-row">
                                            <span class="usage-src-row-label">成功率</span>
                                            <span class="usage-src-row-value">{{ ds.success_rate != null ? ds.success_rate + '%' : '—' }}</span>
                                        </div>
                                        <div class="usage-src-row">
                                            <span class="usage-src-row-label">平均延迟</span>
                                            <span class="usage-src-row-value">{{ ds.avg_latency_ms ?? '--' }}ms</span>
                                        </div>
                                        <div class="usage-src-row" v-if="ds.consecutive_failures">
                                            <span class="usage-src-row-label">连续失败</span>
                                            <span class="usage-src-row-value">{{ ds.consecutive_failures }} 次</span>
                                        </div>
                                        <div class="usage-src-row" v-if="ds.switch_reason">
                                            <span class="usage-src-row-label">最近切换</span>
                                            <span class="usage-src-row-value" :title="ds.last_switch_at">{{ ds.switch_reason }}</span>
                                        </div>
                                    </div>
                                </div>
                                <div class="usage-ai-empty" v-else>暂无数据源调用记录（服务刚重启时为空，随调用自动累计）</div>
                            </div>
                            <div class="section-block-top">
                                <div class="section-title-base"><qc-icon name="activity" :size="14" /> 数据健康度</div>
                                <div class="today-health-strip">
                                    <div v-if="healthRows.length === 0" class="today-health-empty">{{ t('strategies.noSourceCall') }}</div>
                                    <div v-for="s in healthRows" :key="s.source" class="today-health-item" :class="{ 'is-stale': s.stale }" :title="s.last_fetch ? '最近成功: ' + s.last_fetch : '尚无成功调用'">
                                        <span class="today-health-dot" :class="healthClass(s)"></span>
                                        <span class="today-health-name">{{ s.name }}</span>
                                        <span class="today-health-rate">{{ s.success_rate != null ? s.success_rate + '%' : '—' }}</span>
                                        <span class="today-health-lat" v-if="s.avg_latency_ms != null">{{ s.avg_latency_ms }}ms</span>
                                        <span class="today-health-age" v-if="s.data_age_hours != null" :class="{ 'is-stale': s.stale }">{{ fmtAge(s.data_age_hours) }}</span>
                                        <span class="today-health-calls">{{ s.calls }}次</span>
                                        <span v-if="s.degraded" class="today-health-badge">degraded</span>
                                        <span v-if="s.stale" class="today-health-badge is-stale"><qc-icon name="clock" :size="12" /> 超期</span>
                                    </div>
                                </div>
                            </div>
                            </template>
                        </div>
                        <!-- v7.37 (R4 / R4-10): 健康判定说明, 补足半屏空白 -->
                        <div class="qc-page-note">
                            <div class="qc-page-note-title"><qc-icon name="info" :size="14" /> 判定说明</div>
                            <ul class="qc-page-note-list">
                                <li>成功率 = 最近窗口内成功调用 / 总调用；平均延迟为成功调用的均值，不含超时请求。</li>
                                <li>「冷却中」表示连续失败达到阈值，路由会暂时跳过该源，恢复后自动重新参与。</li>
                                <li>数据健康度中的「超期」按资产最近更新距今计算，可点击刷新重新检查。</li>
                            </ul>
                        </div>
                    </div>
                    <div v-else-if="currentSubPage === 'schedule'">
                        <qc-state-panel v-if="healthDetailError" type="error" :title="t('state.healthDetailError')" :desc="t('state.descService')" @retry="loadHealthDetail"></qc-state-panel>
                        <template v-else>
                        <div class="card">
                            <div class="card-title flex-between">
                                <span><qc-icon name="layers" :size="14" /> 调度任务</span>
                                <el-button size="small" @click="loadHealthDetail">刷新</el-button>
                            </div>
                            <div class="sys-health-grid" v-if="Object.keys(healthDetail.scheduler_tasks || {}).length">
                                <div class="sys-health-card" v-for="(t, k) in healthDetail.scheduler_tasks" :key="k">
                                    <div class="sys-health-card-head">
                                        <span class="sys-health-name">{{ t.name || k }}</span>
                                        <span :class="t.last_status === 'success' ? 'chip-success' : t.last_status === 'failed' ? 'chip-danger' : 'chip-info'">{{ t.last_status === 'success' ? '正常' : t.last_status === 'failed' ? '失败' : '未运行' }}</span>
                                    </div>
                                    <div class="sys-health-row">
                                        <span class="text-sm-tertiary">最近运行</span>
                                        <span class="sys-health-meta">{{ t.last_run || '—' }}</span>
                                    </div>
                                    <div class="sys-health-row">
                                        <span class="text-sm-tertiary">最近成功</span>
                                        <span class="sys-health-meta">{{ t.last_success || '—' }}</span>
                                    </div>
                                    <div class="sys-health-row" v-if="t.last_status === 'failed'">
                                        <span class="text-sm-tertiary">连续失败</span>
                                        <span class="sys-health-meta">{{ t.consecutive_failures || 0 }} 次</span>
                                    </div>
                                    <div class="sys-health-row" v-if="t.last_status === 'failed' && t.detail">
                                        <span class="text-sm-tertiary">失败原因</span>
                                        <span class="sys-health-meta" :title="t.detail">{{ (t.detail || '').slice(0, 60) }}{{ (t.detail || '').length > 60 ? '…' : '' }}</span>
                                    </div>
                                </div>
                            </div>
                            <div class="text-sm-tertiary" v-else>暂无调度任务运行记录（服务刚重启时为空，随定时任务自动填充）</div>
                        </div>
                        <div class="card mt-14">
                            <div class="card-title flex-between">
                                <span><qc-icon name="layers" :size="14" /> 任务队列</span>
                                <el-button size="small" text @click="loadJobQueue">刷新</el-button>
                            </div>
                            <!-- v7.37 (R4 / R4-16): 16 张同名失败卡合并为汇总表, 展开看明细 -->
                            <el-table v-if="jobQueue.length" :data="jobQueueGroups" size="small" row-key="task_type" class="job-queue-table">
                                <el-table-column type="expand">
                                    <template #default="{ row }">
                                        <div class="job-queue-detail">
                                            <div v-for="j in row.items" :key="j.job_id" class="job-queue-detail-row">
                                                <span class="job-queue-id">{{ j.job_id }}</span>
                                                <span :class="j.status === 'completed' ? 'chip-success' : (j.status === 'running' || j.status === 'pending') ? 'chip-info' : 'chip-danger'">{{ jobStatusText(j.status) }}</span>
                                                <span class="text-sm-tertiary">{{ Number(j.progress) || 0 }}%</span>
                                                <span class="text-sm-tertiary job-queue-msg">{{ j.message || '—' }}</span>
                                                <span class="text-sm-tertiary">{{ (j.finished_at || j.created_at || '').replace('T', ' ').slice(0, 19) }}</span>
                                                <el-button v-if="j.status === 'running' || j.status === 'pending'" size="small" type="text" @click="cancelJob(j.job_id)">取消</el-button>
                                            </div>
                                        </div>
                                    </template>
                                </el-table-column>
                                <el-table-column prop="task_type" label="任务名" min-width="160" />
                                <el-table-column label="状态汇总" min-width="200">
                                    <template #default="{ row }">
                                        <span class="text-sm">失败 {{ row.failed }} · 进行中 {{ row.running }} · 完成 {{ row.completed }}</span>
                                    </template>
                                </el-table-column>
                                <el-table-column label="最近失败" width="180">
                                    <template #default="{ row }">
                                        {{ row.lastFailedAt ? row.lastFailedAt.replace('T', ' ').slice(0, 19) : '—' }}
                                    </template>
                                </el-table-column>
                                <el-table-column label="操作" width="100">
                                    <template #default="{ row }">
                                        <el-button v-if="row.failed" size="small" type="primary" text @click="retryJob(row)">重试</el-button>
                                        <span v-else class="text-sm-tertiary">—</span>
                                    </template>
                                </el-table-column>
                            </el-table>
                            <div class="text-sm-tertiary" v-else>暂无队列任务（批量评估/回测等长任务会出现在这里）</div>
                        </div>
                        </template>
                    </div>

                    <!-- V6.0 (P1-3): guard — AI 事实护栏独立子页 -->
                    <div v-else-if="currentSubPage === 'guard'">
                        <qc-state-panel v-if="factCheckError" type="error" :title="t('state.factCheckError')" :desc="t('state.descService')" @retry="loadFactCheck"></qc-state-panel>
                        <template v-else>
                        <div class="card">
                            <div class="card-title flex-between">
                                <span><qc-icon name="search" :size="14" /> AI 事实护栏审计</span>
                                <el-button size="small" :loading="factCheckRunning" @click="triggerFactCheck">立即抽查</el-button>
                            </div>
                            <div v-if="factCheck" class="sys-health-grid">
                                <div class="sys-health-card">
                                    <div class="sys-health-card-title">抽查日期</div>
                                    <div class="sys-health-big">{{ factCheck.date || '—' }}</div>
                                </div>
                                <div class="sys-health-card">
                                    <div class="sys-health-card-title">检查数字</div>
                                    <div class="sys-health-big">{{ factCheck.checked ?? 0 }}</div>
                                </div>
                                <div class="sys-health-card">
                                    <div class="sys-health-card-title">通过率</div>
                                    <div class="sys-health-big" :class="(factCheck.pass_rate ?? 100) >= 90 ? 'color-primary' : ''">{{ factCheck.pass_rate != null ? factCheck.pass_rate + '%' : '—' }}</div>
                                </div>
                                <div class="sys-health-card">
                                    <div class="sys-health-card-title">未验证</div>
                                    <div class="sys-health-big">{{ factCheck.unverified ?? 0 }}</div>
                                </div>
                            </div>
                            <div class="text-sm-tertiary" v-else>暂无事实护栏审计报告（点击"立即抽查"生成）</div>
                            <div v-if="factCheck" class="mt-8">
                                <div v-if="factCheck.failures && factCheck.failures.length" class="sys-health-row">
                                    <span class="text-sm-tertiary">失败明细</span>
                                    <span class="sys-health-meta">{{ factCheck.failures.length }} 条 · 以下数值未在数据卡中找到</span>
                                </div>
                                <!-- v7.37 (R4 / R4-03): 明细必须可见 — 原实现只显示条数, 卡内无表格 -->
                                <!-- v7.39 (FR-7.39-07): 增加股票/日期两列, 便于定位是哪只票哪一天的数字 -->
                                <el-table v-if="factCheck.failures && factCheck.failures.length" :data="factCheck.failures" size="small" max-height="360">
                                    <el-table-column type="index" label="#" width="56" />
                                    <el-table-column label="股票" min-width="150" show-overflow-tooltip>
                                        <template #default="{ row }">
                                            <span>{{ row.stock_name || '—' }}</span>
                                            <span v-if="row.stock_code" class="text-xs-tertiary"> {{ row.stock_code }}</span>
                                        </template>
                                    </el-table-column>
                                    <el-table-column label="日期" width="110">
                                        <template #default="{ row }">{{ row.date || '—' }}</template>
                                    </el-table-column>
                                    <el-table-column prop="number" label="未匹配数值" />
                                </el-table>
                                <div v-else class="text-sm-tertiary">本次抽查无失败明细：抽取到的数值均能在数据卡中匹配。</div>
                            </div>
                        </div>
                        <!-- v7.37 (R4 / R4-10): 校验口径说明 -->
                        <div class="qc-page-note">
                            <div class="qc-page-note-title"><qc-icon name="info" :size="14" /> 校验说明</div>
                            <ul class="qc-page-note-list">
                                <li>抽查会从 AI 评估结果中抽取数值，与当日数据卡逐项比对；未匹配的数值列入「失败明细」。</li>
                                <li>通过率 = 已验证数值 / 检查数值；未验证表示数据卡未提供可比对字段，不计入通过率。</li>
                                <li>失败明细展示股票、评估日期与抽取到的原始数值，便于回溯 AI 输出与数据源是否一致。</li>
                            </ul>
                        </div>
                        </template>
                    </div>
                    <div v-else-if="currentSubPage === 'autoeval'">
                        <!-- v7.37 (R4 / R4-11b): 两张半宽表单卡桌面并排, 窄屏单列; 下方模型表保持全宽 -->
                        <div class="qc-settings-grid">
                        <div class="card is-half">
                            <div class="card-title"><qc-icon name="bot" :size="14" /> 自动评估配置</div>
                            <el-form label-width="auto">
                                <el-form-item label="启用">
                                    <el-switch v-model="autoEvaluateConfig.enabled" active-text="已开启" inactive-text="已关闭" @change="saveAutoEvaluateConfig" />
                                </el-form-item>
                                <template v-if="autoEvaluateConfig.enabled">
                                    <el-form-item label="调度频率">
                                        <el-select class="w-select-md" v-model="autoEvaluateConfig.schedule_type" @change="saveAutoEvaluateConfig">
                                            <el-option label="每个交易日" value="daily" />
                                            <el-option label="每周一" value="weekly" />
                                            <el-option label="每月1号" value="monthly" />
                                        </el-select>
                                    </el-form-item>
                                    <el-form-item label="执行时间">
                                        <el-time-picker class="w-160" v-model="autoEvaluateConfig.schedule_time" format="HH:mm" value-format="HH:mm" @change="saveAutoEvaluateConfig"/>
                                    </el-form-item>
                                    <el-form-item label="评估范围">
                                        <el-radio-group v-model="autoEvaluateScope" @change="saveAutoEvaluateConfig">
                                            <el-radio value="watchlist">我的自选</el-radio>
                                            <el-radio value="new_entries">最新交易日新入池</el-radio>
                                        </el-radio-group>
                                    </el-form-item>
                                    <el-form-item label="结果推送">
                                        <el-switch v-model="autoEvaluateConfig.push_to_feishu" active-text="推送到飞书" inactive-text="不推送" @change="saveAutoEvaluateConfig" />
                                    </el-form-item>
                                    <el-form-item v-if="autoEvaluateConfig.push_to_feishu" label="Webhook">
                                        <el-input class="w-100-max420" v-model="autoEvaluateConfig.feishu_webhook" placeholder="https://open.feishu.cn/open-apis/bot/v2/hook/..." @change="saveAutoEvaluateConfig"/>
                                    </el-form-item>
                                </template>
                            </el-form>
                        </div>

                    <!-- v3.16 (FR-3.16.1): 飞书推送配置 — 独立 Webhook 配置 + 测试发送 -->
                    <div class="card is-half">
                        <div class="card-title"><qc-icon name="message-circle" :size="14" /> 飞书推送配置</div>
                        <el-form label-width="auto">
                            <el-form-item label="Webhook">
                                <el-input class="max-w-460" v-model="feishuConfig.webhook_url" placeholder="https://open.feishu.cn/open-apis/bot/v2/hook/..."/>
                            </el-form-item>
                            <el-form-item>
                                <el-button type="primary" size="small" @click="saveFeishuConfig" :loading="feishuSaving"><qc-icon name="hard-drive" :size="14" /> 保存配置</el-button>
                                <el-button size="small" @click="testFeishuWebhook" :loading="feishuTestStatus === 'testing'"><qc-icon name="flask-conical" :size="14" /> 测试发送</el-button>
                                <span class="ml-10-sm" v-if="feishuTestMessage" :class="feishuTestMessage.includes('成功') || feishuTestMessage.includes('已发送') ? 'qc-text-success' : 'qc-text-error'">{{ feishuTestMessage }}</span>
                            </el-form-item>
                        </el-form>
                    </div>
                    </div>

                    <!-- AI 模型管理 (v3.14 厂商化: 以厂商为主配置卡, 卡内配 API 后管理多个模型名) -->
                    <div class="card mt-4">
                        <div class="card-title"><qc-icon name="bot" :size="14" /> AI 模型管理</div>
                        <p class="text-sm-secondary-m0-16">按数组顺序（厂商 → 模型）串行调用，首个可用模型返回结果；拖拽表格调整降级顺序，点「编辑」在抽屉中配置密钥与模型。</p>
                        <div class="flex-gap-8-mb16-wrap">
                            <el-button size="small" type="primary" @click="loadAiVendors"><qc-icon name="refresh" :size="14" /> 刷新</el-button>
                            <el-button size="small" type="primary" @click="testAllVendorModels" :loading="testingAllModels"><qc-icon name="flask-conical" :size="14" /> 探测全部</el-button>
                            <!-- v3.16 (FR-3.16.1): AI 连接测试入口 (testAiApi) -->
                            <el-button size="small" type="primary" @click="testAiApi" :loading="aiLoading"><qc-icon name="zap" :size="14" /> 连接测试</el-button>
                            <el-button size="small" type="primary" @click="saveAiVendors" :loading="savingAiModels"><qc-icon name="hard-drive" :size="14" /> 保存</el-button>
                            <el-dropdown class="ml-auto" trigger="click" @command="(cmd) => cmd === '__custom__' ? addCustomVendor() : addVendorFromCatalog(cmd)">
                                <el-button size="small" type="primary"><qc-icon name="plus" :size="14" /> 新增厂商</el-button>
                                <template #dropdown>
                                    <el-dropdown-menu>
                                        <el-dropdown-item v-if="!aiCatalog.vendors || aiCatalog.vendors.length===0" disabled>加载目录中…</el-dropdown-item>
                                        <el-dropdown-item v-for="(c,i) in aiCatalog.vendors" :key="c.vendor_key" :command="c.vendor_key" :divided="i>0 && c.kind !== aiCatalog.vendors[i-1].kind">{{ c.name }} <el-tag class="ml-6" size="small">{{ c.kind }}</el-tag></el-dropdown-item>
                                        <el-dropdown-item command="__custom__" divided>自定义厂商</el-dropdown-item>
                                    </el-dropdown-menu>
                                </template>
                            </el-dropdown>
                        </div>
                        <!-- v7.26 (FR-15): AI 总览表 — 一屏看全状态/顺位, 拖拽调整降级顺序, 行内抽屉编辑 -->
                        <div class="ai-overview mb-12" v-if="!aiModelsError && aiVendors.length">
                            <div class="text-sm-tertiary mb-6">拖拽「⋮⋮」调整降级顺序（自上而下 = 厂商 → 模型串行调用）；列表只显示状态，密钥在抽屉中掩码编辑。</div>
                            <el-table :data="aiVendors" size="small" row-key="vendor_key">
                                <el-table-column label="" width="42">
                                    <template #default="{ $index }">
                                        <span class="ai-drag-handle" draggable="true" title="拖拽调整顺位"
                                              @dragstart="aiDragStart($index)" @dragover.prevent @drop="aiDrop($index)">⋮⋮</span>
                                    </template>
                                </el-table-column>
                                <el-table-column label="顺位" width="58"><template #default="{ $index }">{{ $index + 1 }}</template></el-table-column>
                                <el-table-column label="启用" width="64">
                                    <template #default="{ row }">
                                        <span :class="aiVendorEnabled(row) ? 'qc-text-success' : 'qc-text-muted'">{{ aiVendorEnabled(row) ? '启用' : '停用' }}</span>
                                    </template>
                                </el-table-column>
                                <el-table-column prop="name" label="厂商" min-width="120" />
                                <el-table-column prop="kind" label="类型" width="100" />
                                <el-table-column label="模型数" width="74"><template #default="{ row }">{{ (row.models || []).length }}</template></el-table-column>
                                <el-table-column label="最近调用" width="86"><template #default="{ row }">{{ aiVendorCalls(row) }}</template></el-table-column>
                                <el-table-column label="成功率" width="76"><template #default>{{ '—' }}</template></el-table-column>
                                <el-table-column label="延迟" width="76"><template #default>{{ '—' }}</template></el-table-column>
                                <el-table-column label="操作" width="110" fixed="right">
                                    <template #default="{ row }">
                                        <el-button size="small" type="text" @click="openAiDrawer(row)">编辑</el-button>
                                    </template>
                                </el-table-column>
                            </el-table>
                        </div>

                        <!-- 编辑抽屉: 密钥掩码输入 + 模型启停; 保存分组化 (仅写 AI 配置) -->
                        <el-drawer v-model="aiDrawerOpen" :title="aiDrawerVendor ? ('编辑厂商 · ' + aiDrawerVendor.name) : '编辑厂商'" size="480px"
                                   append-to-body class="qc-config-drawer" modal-class="qc-config-drawer-overlay">
                            <div v-if="aiDrawerVendor">
                                <el-form label-width="82px" size="small">
                                    <el-form-item label="厂商名"><el-input v-model="aiDrawerVendor.name" :disabled="aiDrawerVendor.locked" /></el-form-item>
                                    <el-form-item label="类型">
                                        <el-select class="w-select-md" v-model="aiDrawerVendor.kind" :disabled="aiDrawerVendor.locked">
                                            <el-option label="国内" value="国内" /><el-option label="国外" value="国外" />
                                            <el-option label="CodingPlan" value="CodingPlan" /><el-option label="自定义" value="自定义" />
                                        </el-select>
                                    </el-form-item>
                                    <el-form-item label="套餐档位"><el-input class="w-220" v-model="aiDrawerVendor.tier" placeholder="CodingPlan: Lite/Pro" /></el-form-item>
                                    <el-form-item label="官网"><el-input v-model="aiDrawerVendor.website" placeholder="https://..." /></el-form-item>
                                    <el-form-item label="Base URL"><el-input v-model="aiDrawerVendor.base_url" placeholder="https://.../v1" /></el-form-item>
                                    <el-form-item label="API Key">
                                        <div class="key-field-row">
                                            <el-input :model-value="(aiDrawerVendor._editing || aiDrawerVendor._revealed) ? aiDrawerVendor.api_key : aiDrawerVendor._masked"
                                                      :disabled="!aiDrawerVendor._editing" placeholder="掩码显示，解锁后可编辑"
                                                      @update:model-value="val => { if (aiDrawerVendor._editing) { aiDrawerVendor.api_key = val; } else { aiDrawerVendor._masked = val; } }" />
                                            <span class="key-reveal-toggle" :title="aiDrawerVendor._revealed ? '收起（重新掩码）' : '查看完整密钥（需密码）'"
                                                  @click="toggleVendorKeyReveal(aiDrawerVendor)" v-html="sanitizeHtml(viewIcon(aiDrawerVendor._revealed))"></span>
                                        </div>
                                    </el-form-item>
                                    <el-form-item label="超时(秒)"><el-input-number v-model="aiDrawerVendor.timeout" :min="10" :max="300" /></el-form-item>
                                    <el-form-item label="模型列表">
                                        <div class="w-100">
                                            <div class="model-row" v-for="(m, mi) in (aiDrawerVendor.models || [])" :key="aiDrawerVendor.vendor_key + '-' + mi">
                                                <span class="model-index">{{ mi + 1 }}</span>
                                                <el-switch v-model="m.enabled" size="small" />
                                                <el-input class="w-220" v-model="m.name" :disabled="m.locked" size="small" placeholder="模型名" />
                                                <span class="text-sm-ellipsis" v-if="m.testResult !== undefined" :class="m.testResult.success ? 'qc-text-success' : 'qc-text-error'">
                                                    <qc-icon :name="m.testResult.success ? 'check' : 'x'" :size="13" /> {{ m.testResult.message }}
                                                </span>
                                                <el-button size="small" type="primary" :loading="m._testing" @click="testVendorModel(aiDrawerVendor, m)"><qc-icon name="flask-conical" :size="14" /> 测试</el-button>
                                                <el-button v-if="!m.locked" size="small" type="danger" @click="removeVendorModel(aiDrawerVendor, mi)"><qc-icon name="x" :size="14" /></el-button>
                                            </div>
                                            <div class="flex-gap-8-mt8">
                                                <el-button size="small" @click="addVendorModel(aiDrawerVendor)"><qc-icon name="plus" :size="14" /> 添加模型</el-button>
                                                <el-button size="small" :loading="aiDrawerVendor._fetching" @click="fetchVendorModels(aiDrawerVendor)"><qc-icon name="radio-tower" :size="14" /> 获取模型列表</el-button>
                                            </div>
                                        </div>
                                    </el-form-item>
                                </el-form>
                                <div class="flex-c-gap-8">
                                    <el-button size="small" @click="toggleVendorEdit(aiDrawerVendor)">{{ aiDrawerVendor._editing ? '锁定密钥' : '解锁密钥' }}</el-button>
                                    <el-button size="small" type="primary" :loading="savingAiModels" @click="saveAiVendors">保存</el-button>
                                    <el-button v-if="!aiDrawerVendor.locked" size="small" type="danger" @click="deleteDrawerVendor()">删除厂商</el-button>
                                </div>
                            </div>
                        </el-drawer>

                        <qc-state-panel v-if="aiModelsError" type="error" :title="aiModelsError" :desc="t('state.descAiModels')" @retry="loadAiVendors"></qc-state-panel>
                        <div class="text-center-tertiary-pad20" v-if="!aiModelsError && aiVendors.length===0">暂无厂商，点击「新增厂商」开始配置</div>
                    </div>
                    </div>

                    <!-- V6.6.1 (PRD F-6.6.8 方案A): notification — 通知中心独立子页 (自 autoeval 拆出, 逻辑不变) -->
                    <div v-else-if="currentSubPage === 'notification'">
                        <qc-state-panel v-if="ncError" type="error" :title="t('state.notificationError')" :desc="t('state.descService')" @retry="loadNotificationData"></qc-state-panel>
                        <div class="card">
                            <div class="card-title flex-between">
                                <span><qc-icon name="bell" :size="14" /> 通知中心 <span class="text-sm-tertiary">自定义预警规则 · 投递历史 · 通道与静默</span></span>
                                <span class="text-sm-tertiary" v-if="ncMsg">{{ ncMsg }}</span>
                            </div>
                            <div class="flex-gap-8-mb16">
                                <el-button :type="ncTab === 'rules' ? 'primary' : ''" size="small" @click="onNcTab('rules')"><qc-icon name="scroll-text" :size="14" /> 通知规则</el-button>
                                <el-button :type="ncTab === 'history' ? 'primary' : ''" size="small" @click="onNcTab('history')"><qc-icon name="radio-tower" :size="14" /> 投递历史</el-button>
                                <el-button :type="ncTab === 'channels' ? 'primary' : ''" size="small" @click="onNcTab('channels')"><qc-icon name="moon" :size="14" /> 通道与静默</el-button>
                            </div>

                            <!-- 通知规则 Tab -->
                            <div v-if="ncTab === 'rules'">
                                <div class="flex-gap-12-mb12">
                                    <el-input class="w-140" v-model="ncNewCode" ref="ncCodeInput" placeholder="股票代码 600519" clearable size="small"/>
                                    <el-select class="w-select" v-model="ncNewType" size="small">
                                        <el-option label="价格突破" value="price_above" />
                                        <el-option label="价格跌破" value="price_below" />
                                        <el-option label="涨跌幅超" value="pct_change" />
                                        <el-option label="量比异动" value="volume_surge" />
                                        <el-option label="入选股票池" value="new_pool" />
                                    </el-select>
                                    <el-input class="w-120" v-model="ncNewThreshold" placeholder="阈值" size="small"/>
                                    <el-button type="primary" size="small" @click="addAlertRule" :loading="ncLoading">+ 添加规则</el-button>
                                </div>
                                <el-table v-if="ncRules.length" :data="ncRules" size="small" v-loading="ncLoading" style="width:100%">
                                    <el-table-column prop="stock_code" label="股票" width="110" />
                                    <el-table-column label="类型" width="110">
                                        <template #default="s">
                                            {{ ncTypeLabel(s.row.rule_type) }}
                                        </template>
                                    </el-table-column>
                                    <el-table-column prop="threshold" label="阈值" width="100" />
                                    <el-table-column label="启用" width="90">
                                        <template #default="s">
                                            <el-switch :model-value="s.row.enabled" size="small" @change="toggleAlertRule(s.row)" />
                                        </template>
                                    </el-table-column>
                                    <el-table-column prop="created_at" label="创建时间" min-width="150" />
                                    <el-table-column label="操作" width="80">
                                        <template #default="s">
                                            <el-button size="small" type="danger" text @click="removeAlertRule(s.row)">删除</el-button>
                                        </template>
                                    </el-table-column>
                                </el-table>
                                <!-- v7.37 (R4 / R4-18): 无规则时用统一空态(图标+说明+行动), 不再只有表格空行 -->
                                <qc-state-panel v-else-if="!ncLoading" type="empty" icon="bell" :title="t('common.emptyTitle')">
                                    <template #action>
                                        <el-button size="small" type="primary" @click="$refs.ncCodeInput && $refs.ncCodeInput.focus()">添加规则</el-button>
                                    </template>
                                </qc-state-panel>
                                <qc-state-panel v-else type="loading"></qc-state-panel>
                            </div>

                            <!-- 投递历史 Tab -->
                            <div v-if="ncTab === 'history'">
                                <el-table :data="ncHistory" size="small" v-loading="ncLoading" style="width:100%">
                                    <el-table-column prop="created_at" label="时间" width="150" />
                                    <el-table-column prop="event_type" label="类型" width="90" />
                                    <el-table-column prop="title" label="标题" min-width="180" show-overflow-tooltip />
                                    <el-table-column prop="channel" label="通道" width="90" />
                                    <el-table-column prop="recipient" label="收件人" width="120" />
                                    <el-table-column label="结果" width="90">
                                        <template #default="s">
                                            <span :class="s.row.ok ? 'qc-text-success' : 'qc-text-error'">
                                                {{ s.row.ok ? '成功' : '失败' }}
                                            </span>
                                        </template>
                                    </el-table-column>
                                </el-table>
                                <p class="text-sm-tertiary mt-8" v-if="ncHistory.length === 0 && !ncLoading">暂无投递记录</p>
                            </div>

                            <!-- 通道与静默 Tab -->
                            <div v-if="ncTab === 'channels'">
                                <el-table :data="ncChannels" size="small" v-loading="ncLoading" style="width:100%" class="mb-12">
                                    <el-table-column prop="name" label="通道" width="120" />
                                    <el-table-column label="状态" width="140">
                                        <template #default="s">
                                            <span :class="s.row.available ? 'qc-text-success' : 'qc-text-muted'">
                                                {{ s.row.available ? '可用' : '未配置' }}
                                            </span>
                                        </template>
                                    </el-table-column>
                                    <el-table-column prop="configured" label="已配置" width="90">
                                        <template #default="s">
                                            <span :class="s.row.configured ? 'qc-text-success' : 'qc-text-muted'">{{ s.row.configured ? '是' : '否' }}</span>
                                        </template>
                                    </el-table-column>
                                </el-table>
                                <div class="flex-gap-12-mb12">
                                    <el-switch v-model="ncSilence" active-text="静默预警" inactive-text="正常推送" @change="applySilence"/>
                                    <span class="text-sm-secondary">静默时长(分钟):</span>
                                    <el-input-number v-model="ncSilenceMinutes" :min="1" :max="1440" size="small" />
                                    <el-button size="small" @click="applySilence"><qc-icon name="moon" :size="14" /> 静默 {{ ncSilenceMinutes }} 分钟</el-button>
                                    <el-button size="small" v-if="ncSilence" @click="clearSilence">恢复推送</el-button>
                                </div>
                            </div>
                        </div>
                        <!-- v7.37 (R4 / R4-10): 规则与通道说明 -->
                        <div class="qc-page-note">
                            <div class="qc-page-note-title"><qc-icon name="info" :size="14" /> 通知说明</div>
                            <ul class="qc-page-note-list">
                                <li>价格突破 / 跌破按最近成交价判断，涨跌幅与量比按当日行情计算；规则启用后由后台定时检查。</li>
                                <li>投递历史记录每次触发与发送结果；通道未配置时规则仍保留，但不会外发。</li>
                                <li>静默期内触发的规则会跳过推送，恢复后不再补发历史通知。</li>
                            </ul>
                        </div>
                    </div>

`;
