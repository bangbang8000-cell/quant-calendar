window.__quantModules=window.__quantModules||{};window.__quantModules.systemPage=window.__quantModules.systemPage||{};window.__quantModules.systemPage.part1=`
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

`;window.__quantModules=window.__quantModules||{};window.__quantModules.systemPage=window.__quantModules.systemPage||{};window.__quantModules.systemPage.part1b=`
                    <!-- datasource: 多数据源配置 -->
                    <div v-else-if="currentSubPage === 'datasource'">
                    <!-- 优先级说明条 -->
                    <div class="info-banner">
                        <span><qc-icon name="bar-chart-3" :size="14" /> 数据源优先级:</span>
                        <span class="text-medium">① sxsc-tushare → ② tushare → ③ akshare</span>
                        <span class="color-tertiary-ml-auto">按优先级依次尝试</span>
                    </div>

                    <!-- v7.26 (FR-15): 数据源统一表 — 启用/名称/类型/优先级/最近成功/最近错误/操作, 支持一键全测 -->
                    <div class="card mb-14">
                        <div class="card-title flex-between">
                            <span><qc-icon name="database" :size="14" /> 数据源统一表</span>
                            <el-button size="small" type="primary" :loading="datasourceTestingAll" @click="testAllDatasources">
                                <qc-icon name="flask-conical" :size="12" /> 全部测试
                            </el-button>
                        </div>
                        <el-table :data="DATASOURCE_PRIORITY" size="small">
                            <el-table-column type="expand">
                                <template #default="{ row }">
                                    <div class="text-sm-secondary" style="padding: 4px 12px">
                                        最近测试：{{ (datasourceTestResults[row] && datasourceTestResults[row].message) || '尚未测试' }}
                                    </div>
                                </template>
                            </el-table-column>
                            <el-table-column label="启用" width="64">
                                <template #default="{ row }">
                                    <el-switch :model-value="datasourceConfig[row] && datasourceConfig[row].enabled" size="small"
                                               @change="val => { if (datasourceConfig[row]) { datasourceConfig[row].enabled = val; saveDatasourceConfig(); } }" />
                                </template>
                            </el-table-column>
                            <el-table-column label="名称" width="110"><template #default="{ row }">{{ datasourceName(row) }}</template></el-table-column>
                            <el-table-column label="类型" width="120"><template #default="{ row }">{{ row === 'akshare' ? '本地库' : (row === 'fuyao' ? 'HTTP API · T2' : 'Tushare 协议') }}</template></el-table-column>
                            <el-table-column label="优先级" width="72"><template #default="{ $index }">{{ $index + 1 }}</template></el-table-column>
                            <el-table-column label="最近成功" width="100">
                                <template #default="{ row }">
                                    <span :class="datasourceStatus[row] === 'connected' ? 'qc-text-success' : 'color-tertiary'">{{ datasourceStatus[row] === 'connected' ? '已连接' : '—' }}</span>
                                </template>
                            </el-table-column>
                            <el-table-column label="最近错误" min-width="180">
                                <template #default="{ row }">
                                    <span v-if="datasourceTestResults[row] && !datasourceTestResults[row].connected && !datasourceTestResults[row].skipped" class="qc-text-error">{{ datasourceTestResults[row].message }}</span>
                                    <span v-else class="color-tertiary">—</span>
                                </template>
                            </el-table-column>
                            <el-table-column label="操作" width="132">
                                <template #default="{ row }">
                                    <el-button size="small" type="text" :loading="datasourceStatus[row] === 'testing'" @click="testDatasource(row)">测试</el-button>
                                    <el-button size="small" type="text" @click="openDsDrawer(row)">编辑</el-button>
                                </template>
                            </el-table-column>
                        </el-table>
                    </div>

                    <!-- 6.1.2 (B5): 数据新鲜度 -->
                    <div class="card mb-14">
                        <div class="card-title flex-between">
                            <span><qc-icon name="activity" :size="14" /> 数据新鲜度</span>
                            <el-button size="small" text @click="loadFreshness"><qc-icon name="refresh" :size="12" /> 刷新</el-button>
                        </div>
                        <div v-if="freshnessLoading" class="qc-glossary-loading">加载中…</div>
                        <qc-state-panel v-else-if="freshnessError" type="error" :title="t('state.freshnessError')" :desc="t('state.descService')" @retry="loadFreshness"></qc-state-panel>
                        <qc-state-panel v-else-if="freshnessItems.length === 0" type="empty" icon="inbox" :title="t('state.emptyFreshness')" :desc="t('state.descEmptyFreshness')" action-text="去刷新数据" action-key="go_status"></qc-state-panel>
                        <!-- v7.37 (R4 / R4-01): 去掉 max-height — 7 行数据不再被卡片底边裁掉半行 -->
                        <el-table v-else :data="freshnessItems" size="small">
                            <el-table-column prop="label" label="数据表" min-width="140" />
                            <el-table-column prop="source" label="来源" min-width="120" />
                            <el-table-column label="最后成功" min-width="150">
                                <template #default="{ row }">{{ row.last_success ? row.last_success.slice(5, 16) : '-' }}</template>
                            </el-table-column>
                            <el-table-column v-if="freshnessHasRows" label="行数" width="90">
                                <template #default="{ row }">{{ row.rows != null ? row.rows : '-' }}</template>
                            </el-table-column>
                            <el-table-column label="间隔" width="80">
                                <template #default="{ row }">{{ row.expected_hours }}h</template>
                            </el-table-column>
                            <el-table-column label="状态" width="90">
                                <template #default="{ row }">
                                    <span :class="row.stale ? 'qc-text-error' : 'qc-text-success'">{{ row.stale ? '过期' : '正常' }}</span>
                                </template>
                            </el-table-column>
                        </el-table>
                    </div>

                    <!-- 数据同步入口 (syncStockData) -->
                    <div class="card mb-14">
                        <div class="card-title"><qc-icon name="refresh" :size="14" /> 数据同步</div>
                        <div class="flex-c-gap-12-wrap">
                            <el-button type="primary" :loading="syncingData" @click="syncStockData"><qc-icon name="download" :size="14" /> 同步股票数据</el-button>
                            <span class="text-sm-secondary">从 Tushare 拉取最新行情并更新本地缓存</span>
                        </div>
                    </div>

`;window.__quantModules=window.__quantModules||{};window.__quantModules.systemPage=window.__quantModules.systemPage||{};window.__quantModules.systemPage.part2=`
                    <!-- v7.26: 数据源编辑抽屉（统一表行内「编辑」进入；保留掩码/解锁/测试逻辑） -->
                    <el-drawer v-model="dsDrawerOpen" :title="dsDrawerKey ? ('编辑数据源 · ' + datasourceName(dsDrawerKey)) : '编辑数据源'" size="420px"
                               append-to-body class="qc-config-drawer" modal-class="qc-config-drawer-overlay">
                        <div v-if="dsDrawerKey && datasourceConfig[dsDrawerKey]">
                            <el-form label-width="82px" size="small">
                                <el-form-item label="启用">
                                    <el-switch v-model="datasourceConfig[dsDrawerKey].enabled" @change="saveDatasourceConfig" size="small" />
                                    <span class="text-sm-tertiary-ml4">优先级 {{ DATASOURCE_PRIORITY.indexOf(dsDrawerKey) + 1 }}（按 ①②③ 顺序回退）</span>
                                </el-form-item>
                                <el-form-item v-if="dsDrawerKey !== 'akshare' && dsDrawerKey !== 'fuyao'" label="API Token">
                                    <div class="key-field-row">
                                        <el-input :model-value="datasourceConfig[dsDrawerKey]._revealed ? datasourceConfig[dsDrawerKey].token : datasourceConfig[dsDrawerKey]._masked" :disabled="!datasourceConfig[dsDrawerKey]._editing" placeholder="输入 Token" @update:model-value="val => { const c = datasourceConfig[dsDrawerKey]; if (c._editing) { c.token = val; if (!c._revealed) c._masked = val; } }" @change="saveDatasourceConfig"></el-input>
                                        <span class="key-reveal-toggle" :title="datasourceConfig[dsDrawerKey]._editing ? '锁定（重新掩码）' : '编辑（查看完整 Token，需密码）'" @click="toggleDatasourceEdit(dsDrawerKey)" v-html="sanitizeHtml(viewIcon(datasourceConfig[dsDrawerKey]._editing))"></span>
                                    </div>
                                </el-form-item>
                                <!-- v7.27-fix: Fuyao Key 只从服务器环境变量读取, 不落配置文件, 只展示说明 -->
                                <el-form-item v-if="dsDrawerKey === 'fuyao'" label="API Key">
                                    <span class="text-sm-secondary">仅从服务器环境变量读取（FUYAO_API_KEY / HITHINK_FINANCE_API_KEY），不写入配置文件</span>
                                </el-form-item>
                                <el-form-item v-if="dsDrawerKey === 'tushare'" label="Endpoint">
                                    <el-input v-model="datasourceConfig[dsDrawerKey].endpoint" placeholder="http://api.tushare.pro" @change="saveDatasourceConfig" />
                                </el-form-item>
                                <el-form-item v-if="dsDrawerKey !== 'akshare'" label="超时 (秒)">
                                    <el-input-number v-model="datasourceConfig[dsDrawerKey].timeout" :min="5" :max="120" @change="saveDatasourceConfig" />
                                </el-form-item>
                                <el-form-item label="最近测试">
                                    <span class="text-sm-secondary">{{ (datasourceTestResults[dsDrawerKey] && datasourceTestResults[dsDrawerKey].message) || '尚未测试' }}</span>
                                </el-form-item>
                            </el-form>
                            <div class="flex-c-gap-8">
                                <el-button size="small" type="primary" :loading="datasourceStatus[dsDrawerKey] === 'testing'" @click="testDatasource(dsDrawerKey)"><qc-icon name="flask-conical" :size="14" /> 测试连接</el-button>
                                <el-button size="small" @click="saveDatasourceConfig">保存</el-button>
                            </div>
                        </div>
                    </el-drawer>
                </div>
                    <!-- 系统配置子页: v7.28.1 「系统配置」+「基础配置」合并 (配置管理/限速 + 功能开关/个性化) -->
                    <div v-else-if="currentSubPage === 'config' || currentSubPage === 'feature'">
                        <qc-state-panel v-if="feishuConfigError" type="error" :title="t('state.featureConfigError')" :desc="t('state.descService')" @retry="loadFeishuConfig"></qc-state-panel>
                        <template v-else>
                        <!-- 平铺：常规卡片纵向堆叠；各分组独立保存 (字段变更即存) -->
                        <div class="qc-settings-flat">
                        <!-- v7.28.1: 自原「系统配置」并入 — 配置管理通用操作栏 -->
                        <div class="card">
                            <div class="card-title flex-between">
                                <span>{{ t('system.configManage') }}</span>
                                <span class="text-xs-tertiary" v-if="lastSavedTime">{{ t('system.lastSaved') }}{{ lastSavedTime }}</span>
                            </div>
                            <div class="flex-wrap-gap-10">
                                <el-button type="primary" :loading="configSaving" @click="saveAllConfig">{{ t('system.saveAll') }}</el-button>
                                <el-button @click="resetAllConfig">{{ t('system.reset') }}</el-button>
                                <el-button @click="exportConfig">{{ t('system.exportConfig') }}</el-button>
                                <el-button @click="$refs.importFileInput && $refs.importFileInput.click()">{{ t('system.importConfig') }}</el-button>
                                <input class="hide" ref="importFileInput" type="file" accept=".json,application/json" @change="importConfig"/>
                            </div>
                            <div class="text-sm-tertiary-mt10">保存全部：将 AI / 数据源 / 飞书 / 限流 / 主题 / 图标等配置一并写入后端；重置：从后端重新加载已保存配置；导出 / 导入：配置文件整体备份与迁移。</div>
                        </div>
                        <!-- v7.28.1: 自原「系统配置」并入 — 访问限速 -->
                        <!-- v7.37 (R4 / R4-11b): 半宽设置卡 — 桌面两列、窄屏单列 -->
                        <div class="card is-half">
                            <div class="card-title"><qc-icon name="gauge" :size="14" /> 访问限速配置</div>
                            <el-form label-width="auto">
                                <el-form-item label="API 限流 (次/分钟/IP)">
                                    <el-input-number v-model="rateLimitConfig.api_limit" :min="10" :max="10000" :step="50" @change="saveRateLimit" />
                                    <div class="text-sm-tertiary-mt8">当前设置: 每分钟 {{ rateLimitConfig.api_limit }} 次请求</div>
                                </el-form-item>
                            </el-form>
                        </div>
                        <!-- v7.28 (FR-7.28-E5): 默认落地页开关 qc_default_page -->
                        <div class="card is-half">
                            <div class="card-title"><qc-icon name="home" :size="14" /> 默认落地页</div>
                            <div class="flex-c-gap-12-wrap-mb12"><span class="text-base-secondary">新会话打开：</span><el-select v-model="defaultLandingPage" size="small" style="width: 160px;" @change="saveDefaultLandingPage"><el-option label="量化日历" value="calendar" /><el-option label="策略概览" value="strategies" /></el-select></div>
                        </div>
                        <div class="card is-half">
                        <div class="card-title"><qc-icon name="sliders-horizontal" :size="14" /> 策略筛选</div>
                        <div class="mb-12">
                            <el-checkbox-group v-model="strategyFilter.selected" @change="saveStrategyFilter">
                                <el-checkbox class="mb-6" v-for="s in strategyFilterOptions" :key="s" :label="s" border>
                                    {{ s }}
                                </el-checkbox>
                            </el-checkbox-group>
                        </div>
                        <div class="flex-c-gap-12-wrap-mb12">
                            <span class="text-base-secondary">过滤方式：</span>
                            <el-radio-group v-model="strategyFilter.mode" @change="saveStrategyFilter">
                                <el-radio value="union">并集（任一匹配）</el-radio>
                                <el-radio value="intersection">交集（全部匹配）</el-radio>
                            </el-radio-group>
                        </div>
                        <div class="info-banner-plain">
                            <div class="mb-6-medium"><qc-icon name="search" :size="14" /> 预览匹配股票数</div>
                            <div class="flex-wrap-gap-12">
                                <span><qc-icon name="sun" :size="14" /> 日视图: <strong>{{ strategyPreviewCount.day ?? '-' }}</strong></span>
                                <span><qc-icon name="calendar" :size="14" /> 周视图: <strong>{{ strategyPreviewCount.week ?? '-' }}</strong></span>
                                <span><qc-icon name="calendar" :size="14" /> 月视图: <strong>{{ strategyPreviewCount.month ?? '-' }}</strong></span>
                                <span><qc-icon name="calendar" :size="14" /> 年视图: <strong>{{ strategyPreviewCount.year ?? '-' }}</strong></span>
                            </div>
                        </div>
                    </div>
                    <!-- v3.3.0-T8: 数据备份与恢复 -->
                    <div class="card is-half">
                        <div class="card-title"><qc-icon name="hard-drive" :size="14" /> 数据备份与恢复</div>
                        <div class="flex-wrap-gap-10-mb12">
                            <el-button size="small" type="primary" :loading="backupCreating" @click="createBackup">立即备份</el-button>
                            <el-button size="small" @click="loadBackups">刷新列表</el-button>
                        </div>
                        <div class="max-h-220-scroll" v-if="backups.length">
                            <div class="backup-row" v-for="b in backups" :key="b.name">
                                <span><qc-icon name="clock" :size="12" /> {{ b.time }} <span class="text-xs-tertiary">({{ (b.size / 1024).toFixed(0) }} KB)</span></span>
                                <el-button size="small" type="warning" plain :disabled="currentUser?.role !== 'admin'" @click="restoreBackup(b.name)">恢复</el-button>
                            </div>
                        </div>
                        <div class="text-sm-tertiary" v-else>暂无备份</div>
                    </div>
                    <!-- v2.0: 美林时钟配置 -->
                    <!-- v7.37 (R5): 与「报表导出」成对，避免短卡被高卡拉出大片留白 -->
                    <div class="card is-half">
                        <div class="card-title"><qc-icon name="clock" :size="14" /> 美林时钟</div>
                        <div class="flex-between-mb12">
                            <span class="text-base-secondary">
                                上次更新: <strong>{{ merrillClockLastUpdated || '—' }}</strong>
                            </span>
                            <el-button size="small" type="primary" @click="doMerrillReevaluate" :loading="merrillReevalLoading">
                                <qc-icon name="refresh" :size="14" /> 手动重评估
                            </el-button>
                        </div>
                        <div class="result-box" v-if="merrillReevalResult" :class="merrillReevalResult.includes('失败') ? 'qc-text-error' : 'qc-text-success'">
                            {{ merrillReevalResult }}
                        </div>
                        <div class="flex-c-gap-16">
                            <div class="flex-c-gap-6">
                                <label class="text-base-primary-nowrap">自动刷新</label>
                                <el-switch v-model="merrillClockConfig.autoRefresh" @change="saveMerrillClockConfig" size="small" />
                            </div>
                            <div class="flex-c-gap-6">
                                <label class="text-base-primary-nowrap">间隔</label>
                                <el-select class="w-100px" v-model="merrillClockConfig.refreshInterval" @change="saveMerrillClockConfig" size="small" :disabled="!merrillClockConfig.autoRefresh">
                                    <el-option :value="300" label="5分钟" />
                                    <el-option :value="600" label="10分钟" />
                                    <el-option :value="1800" label="30分钟" />
                                    <el-option :value="3600" label="1小时" />
                                </el-select>
                            </div>
                        </div>
                    </div>
                    <!-- V5.3.0 (T-5.3.5.5): 报表导出 (PDF/Excel/HTML) -->
                    <div class="card is-half">
                        <div class="card-title"><qc-icon name="file-text" :size="14" /> 报表导出</div>
                        <div class="flex-between-mb12">
                            <span class="text-base-secondary">量化选股日报 (当日) · 可导出 PDF / Excel / HTML</span>
                            <div class="flex-c-gap-8">
                                <el-button size="small" :loading="reportExporting === 'pdf'" @click="exportReport('pdf')">PDF</el-button>
                                <el-button size="small" :loading="reportExporting === 'excel'" @click="exportReport('excel')">Excel</el-button>
                                <el-button size="small" type="primary" :loading="reportExporting === 'html'" @click="exportReport('html')">HTML</el-button>
                            </div>
                        </div>
                        <div class="text-sm-tertiary" v-if="reportExportMsg">{{ reportExportMsg }}</div>
                    </div>
                    <!-- v1.8.0: 数据刷新配置 -->
                    <div class="card">
                        <div class="card-title"><qc-icon name="refresh" :size="14" /> 策略数据刷新</div>
                        <div class="flex-between-mb12">
                            <span class="text-base-secondary">
                                上次刷新: <strong>{{ dataRefreshConfig.last_refresh || '—' }}</strong>
                                <span class="ml-6-sm" v-if="dataRefreshConfig.last_refresh_status" :class="dataRefreshConfig.last_refresh_status.startsWith('failed') ? 'qc-text-error' : 'qc-text-success'">
                                    {{ dataRefreshConfig.last_refresh_status.startsWith('failed') ? '失败' : '' }}
                                </span>
                            </span>
                            <el-button size="small" type="primary" @click="triggerDataReload" :loading="dataRefreshReloading">
                                <qc-icon name="refresh" :size="14" /> 手动加载
                            </el-button>
                            <el-button size="small" type="primary" @click="triggerDataPull" :loading="dataPullRunning">
                                <qc-icon name="download" :size="14" /> 手动拉取
                            </el-button>
                        </div>
                        <div class="flex-col-gap-12">
                            <!-- 定时刷新 -->
                            <div class="flex-c-gap-16-wrap">
                                <div class="flex-c-gap-6">
                                    <label class="text-base-primary-nowrap">定时刷新</label>
                                    <el-switch v-model="dataRefreshConfig.scheduled_enabled" @change="saveDataRefreshConfig" size="small" />
                                </div>
                                <div class="flex-c-gap-6">
                                    <label class="text-base-primary-nowrap">时间</label>
                                    <el-time-picker class="w-110" v-model="dataRefreshConfig.scheduled_time" @change="saveDataRefreshConfig" size="small" format="HH:mm" value-format="HH:mm" :disabled="!dataRefreshConfig.scheduled_enabled" placeholder="22:00"/>
                                </div>
                            </div>
                            <!-- 文件变动监听 -->
                            <div class="flex-c-gap-6">
                                <label class="text-base-primary-nowrap">文件变动监听</label>
                                <el-switch v-model="dataRefreshConfig.watch_enabled" @change="saveDataRefreshConfig" size="small" />
                                <span class="text-sm-tertiary-ml4">文件变动时自动刷新</span>
                            </div>
                            <!-- v3.12 (FR-3.12.1): 定时拉取配置 -->
                            <div class="card inner-card">
                                <div class="flex-c-gap-16-wrap">
                                    <div class="flex-c-gap-6">
                                        <label class="text-base-primary-nowrap">定时拉取日线</label>
                                        <el-switch v-model="dataRefreshConfig.pull_enabled" @change="saveDataRefreshConfig" size="small" />
                                    </div>
                                    <div class="flex-c-gap-6">
                                        <label class="text-base-primary-nowrap">时间</label>
                                        <el-time-picker class="w-110" v-model="dataRefreshConfig.pull_time" @change="saveDataRefreshConfig" size="small" format="HH:mm" value-format="HH:mm" :disabled="!dataRefreshConfig.pull_enabled" placeholder="22:30"/>
                                    </div>
                                    <div class="flex-c-gap-6">
                                        <label class="text-base-primary-nowrap">频率</label>
                                        <el-select class="w-select-sm" v-model="dataRefreshConfig.pull_frequency" @change="saveDataRefreshConfig" size="small" :disabled="!dataRefreshConfig.pull_enabled">
                                            <el-option label="每日" value="daily" />
                                            <el-option label="每周" value="weekly" />
                                        </el-select>
                                    </div>
                                    <div class="flex-c-gap-6" v-if="dataRefreshConfig.pull_frequency === 'weekly'">
                                        <label class="text-base-primary-nowrap">周几</label>
                                        <el-select class="w-select-xs" v-model="dataRefreshConfig.pull_weekday" @change="saveDataRefreshConfig" size="small" :disabled="!dataRefreshConfig.pull_enabled">
                                            <el-option label="周一" value="0" />
                                            <el-option label="周二" value="1" />
                                            <el-option label="周三" value="2" />
                                            <el-option label="周四" value="3" />
                                            <el-option label="周五" value="4" />
                                        </el-select>
                                    </div>
                                </div>
                                <div class="text-sm-tertiary-mt6">
                                    拉取成功后自动刷新解析器/视图 (数据自动入库)
                                </div>
                                <!-- 6.4.1 (FR-641 第 6 条): 数据池为空必须明示引导，不得静默空跑 -->
                                <div class="qc-stale-note" v-if="dataRefreshConfig.pool_empty">
                                    <qc-icon name="alert-triangle" :size="13" />
                                    {{ dataRefreshConfig.guide_message || '尚未配置数据池，自动刷新将无标的可拉取' }}
                                </div>
                                <!-- 6.4.2 (FR-644): 空态主行动 — 示例组合一键载入/删除 -->
                                <div class="qc-example-pool-actions" v-if="dataRefreshConfig.pool_empty">
                                    <el-button size="small" type="primary" @click="loadExamplePool">一键载入示例组合（6 只）</el-button>
                                </div>
                                <div class="qc-example-pool-actions" v-else>
                                    <el-button size="small" text @click="removeExamplePool">移除示例组合</el-button>
                                </div>
                                <div class="text-sm-tertiary-mt6" v-if="dataRefreshConfig.first_run_pending">
                                    首次开启仅拉取最近 {{ dataRefreshConfig.effective_first_run_days || 5 }} 个交易日（不做全量回补）
                                </div>
                            </div>
                        </div>
                    </div>
                    <!-- V6.3 (PRD-6.3 F4): 界面与导航 — 导航形态 (V6.4: 动态页签开关已移除) -->
                    <!-- V6.6.1 (F-6.6.9): 三形态说明文案 (V6.4 P0 遗留) -->
                    <div class="card">
                        <div class="card-title"><qc-icon name="layout-dashboard" :size="14" /> 界面与导航</div>
                        <div class="flex-c-gap-12">
                            <div class="flex-c-gap-6">
                                <label class="text-base-primary-nowrap">导航形态</label>
                                <el-select class="w-select-lg" :model-value="navMode" @change="onNavModeChange" size="small">
                                    <el-option value="subnav" :label="t('navMode.subnav')" />
                                    <el-option value="tree" :label="t('navMode.tree')" />
                                    <el-option value="toptab" :label="t('navMode.toptab')" />
                                </el-select>
                            </div>
                        </div>
                        <div class="text-sm-tertiary-mt8">中栏二级（默认）：左侧一级 + 中栏常驻二级，适合二级页较多的页面。侧栏树状：二级直接展开在侧栏内，节省中栏空间。顶部二级标签：二级以横排标签置于头部，适合二级项较少的页面。</div>
                    </div>
                    <!-- V6.6.1 (PRD F-6.6.8 方案A): 界面与个性化 — 外观/语言/K线显示自 status 归位至此 (个性化设置集中) -->
                    <div class="card">
                        <div class="card-title"><qc-icon name="palette" :size="14" /> 界面与个性化 <span class="text-sm-tertiary">主题 · 语言 · 图表 · 详情展示</span></div>
                        <!-- V5.16 (F2): 详情展示模式 — 内嵌双栏 / 弹窗 (移动端强制弹窗) -->
                        <div class="theme-section-label">详情展示模式 <span class="text-xs-tertiary" v-if="isNarrow">窄屏自动使用弹窗</span></div>
                        <el-radio-group :model-value="detailDisplayMode" size="small" @change="setDetailDisplayMode" :disabled="isNarrow">
                            <el-radio-button value="split">内嵌双栏</el-radio-button>
                            <el-radio-button value="dialog">弹窗</el-radio-button>
                        </el-radio-group>
                        <div class="theme-section-label">外观模式</div>
                        <el-radio-group :model-value="themeMode" size="small" @change="onThemeModeChange">
                            <el-radio-button value="light">浅色</el-radio-button>
                            <el-radio-button value="dark">深色</el-radio-button>
                            <el-radio-button value="system">跟随系统</el-radio-button>
                        </el-radio-group>
                        <div class="theme-section-label">主题色</div>
                        <div class="theme-list">
                            <div v-for="h in themeHues" :key="h" class="theme-item" :class="{active: themeHue === h}" @click="setThemeHue(h)">
                                <!-- V6.6: hueColor() 主题色相预览（配置派生色），保留内联 -->
                                <div class="theme-color" :style="{background: hueColor(h)}"></div>
                                <div class="text-base-medium">{{ hueName(h) }}
                                    <span class="text-xs-primary-ml4" v-if="themeHue === h">当前</span>
                                </div>
                            </div>
                        </div>
                        <!-- v7.26 (FR-14): 移除自定义色相滑块 —— 主题色收敛为 6 档品牌色 -->
                        <div class="section-sub-block-top">
                            <label class="text-base-primary-nowrap">{{ t('system.language') }}</label>
                            <div class="flex-c-gap-12-wrap mt-8">
                                <el-select class="w-select-md" :model-value="locale" size="small" @change="changeLanguage">
                                    <el-option value="zh-CN" :label="t('lang.zh-CN')" />
                                    <el-option value="en" :label="t('lang.en')" />
                                    <el-option value="ja" :label="t('lang.ja')" />
                                    <el-option value="ko" :label="t('lang.ko')" />
                                    <el-option value="zh-TW" :label="t('lang.zh-TW')" />
                                </el-select>
                                <span class="text-sm-tertiary-ml4">{{ t('system.languageDesc') }}</span>
                            </div>
                        </div>
                        <div class="section-sub-block-top">
                            <label class="text-base-primary-nowrap"><qc-icon name="trending-up" :size="14" /> K线显示</label>
                            <div class="flex-c-gap-12-wrap mt-8">
                                <el-switch :model-value="klineShowMinutes" @change="toggleKlineShowMinutes"
                                    active-text="显示分钟级K线" inactive-text="隐藏分钟级K线" />
                                <span class="text-sm-tertiary-ml4">股票/指数弹窗默认隐藏 60/30/15 分钟K线（数据源受限时可在此开启）</span>
                            </div>
                        </div>
                    </div>
                        </div>
                        </template>
                </div>
                    <div v-else-if="currentSubPage === 'datadict'">
                        <div class="card">
                            <div class="usage-card-title"><qc-icon name="book-open" :size="14" /> 数据字典<span class="usage-card-title-sub">字段口径单一事实源 (V5.0.1 T-5.0.14)</span></div>
                            <div class="mt-8" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
                                <el-radio-group v-model="dictCategory" size="small" @change="loadDataDict">
                                    <el-radio value="">全部</el-radio>
                                    <el-radio value="kline">K线行情</el-radio>
                                    <el-radio value="daily_basic">每日基本面</el-radio>
                                    <el-radio value="financial">财务报表</el-radio>
                                    <el-radio value="calendar">交易日历</el-radio>
                                    <el-radio value="quality">数据质量</el-radio>
                                </el-radio-group>
                                <el-button size="small" :loading="dictLoading" @click="loadDataDict">刷新</el-button>
                            </div>
                            <qc-state-panel v-if="dictError" type="error" :title="dictError" :desc="t('state.descRetryDict')" @retry="loadDataDict"></qc-state-panel>
                            <qc-state-panel v-else-if="!dictLoading && dictData.fields.length === 0" type="empty" icon="book-open" :title="t('state.emptyDictField')" :desc="t('state.descEmptyDictField')" action-text="去系统状态" action-key="go_status"></qc-state-panel>
                            <!-- v7.37 (R4 / R4-14): 客户端分页 100/页 + 固定表头 -->
                            <el-table v-else :data="dictRowsPaged" size="small" v-loading="dictLoading" style="width:100%" class="mt-8" max-height="560">
                                <el-table-column prop="key" label="规范字段" width="150" />
                                <el-table-column prop="label" label="名称" width="120" />
                                <el-table-column prop="category" label="分类" width="110" />
                                <el-table-column prop="type" label="类型" width="80" />
                                <el-table-column prop="unit" label="单位" width="70" />
                                <el-table-column prop="frequency" label="频率" width="90" />
                                <el-table-column prop="source" label="数据源" width="100" />
                                <el-table-column prop="description" label="说明" min-width="220" />
                            </el-table>
                            <!-- v7.37 (R4 / R4-14): 分页器 -->
                            <div class="qc-pager" v-if="(dictData.fields || []).length > 0">
                                <el-button size="small" :disabled="dictPage <= 1" @click="setDictPage(dictPage - 1)">上一页</el-button>
                                <span class="text-sm-secondary">第 {{ dictPage }} / {{ dictPageCount }} 页 · 共 {{ (dictData.fields || []).length }} 条</span>
                                <el-button size="small" :disabled="dictPage >= dictPageCount" @click="setDictPage(dictPage + 1)">下一页</el-button>
                            </div>
                        </div>
                    </div>
    `;window.__quantModules=window.__quantModules||{};window.__quantModules.systemPage=window.__quantModules.systemPage||{};window.__quantModules.systemPage.part2b=`
                    <div v-else-if="currentSubPage === 'user'">
                        <div v-if="currentUser?.role !== 'admin'" class="card text-center-pad40">
                            <div class="text-3xl-mb12"><qc-icon name="lock" :size="32" /></div>
                            <div class="color-secondary">仅管理员可访问此页面</div>
                        </div>
                        <div v-else>
                        <div class="card">
                            <div class="card-title"><qc-icon name="users" :size="14" /> 用户与权限</div>
                            <p class="color-secondary">用户列表: {{ userList.length }} 个用户 | 分组: {{ Object.keys(allGroups).length }} 个</p>
                        </div>

                    <!-- Tab 切换 -->
                    <div class="flex-gap-8-mb16">
                        <el-button :type="userPageTab === 'users' ? 'primary' : ''" size="small" @click="userPageTab = 'users'"><qc-icon name="users" :size="14" /> 用户列表</el-button>
                        <el-button :type="userPageTab === 'groups' ? 'primary' : ''" size="small" @click="userPageTab = 'groups'"><qc-icon name="clipboard-list" :size="14" /> 分组配置</el-button>
                    </div>

                    <!-- 用户列表 Tab -->
                    <div v-if="userPageTab === 'users'">
                    <div class="card">
                        <div class="card-title"><qc-icon name="users" :size="14" /> 用户列表 ({{ userList.length }}人)</div>
                        <div class="flex-gap-12-mb12">
                            <el-input class="w-160" v-model="userSearch" placeholder="搜索用户名..." clearable size="small"/>
                            <el-select class="w-select" v-model="groupFilter" placeholder="分组" clearable size="small">
                                <el-option v-for="(g, gid) in allGroups" :key="gid" :label="g.name" :value="gid" />
                            </el-select>
                            <el-button type="primary" size="small" @click="showAddUser = true">+ 添加用户</el-button>
                        </div>
                            <div v-for="user in filteredUsers" :key="user.username" class="user-card-enhanced" :style="{opacity: user.enabled === false ? 0.55 : 1}">
                                <div class="user-info-enhanced">
                                    <div class="user-avatar-large" :class="'avatar-' + ({'rose-red':'rose','vibrant-orange':'orange','tech-blue':'blue','classic-white':'blue','classic-red':'rose','classic-gold':'orange'}[user.theme] || 'blue')">{{ user.username.charAt(0).toUpperCase() }}</div>
                                    <div class="user-details">
                                        <div class="user-name-enhanced">
                                            {{ user.username }}
                                            <!-- v7.37 (R4 / R4-13): 当前登录账号显式标注 -->
                                            <span v-if="currentUser && user.username === currentUser.username" class="user-current-badge">当前账号</span>
                                            <span class="user-role-tag" :class="user.role">
                                                {{ user.role === 'admin' ? '管理员' : '普通用户' }}
                                            </span>
                                            <span class="user-group-tag" :class="'group-' + (user.group === 'admin' ? 'admin' : user.group === 'guest' ? 'guest' : 'user')">{{ getGroupName(user.group || user.role) }}</span>
                                            <span v-if="user.enabled === false" class="user-disabled-badge">已禁用</span>
                                            <!-- v7.26 (FR-14): 不再展示 legacy 主题名/圆点 (主题收敛为个人 6 档偏好) -->
                                        </div>
                                        <div class="user-meta-info">
                                            <span class="mr-12" v-if="user.created_at">
                                                <qc-icon name="clock" :size="12" /> 创建于: {{ new Date(user.created_at).toLocaleDateString('zh-CN') }}
                                            </span>
                                            <span v-if="user.last_login_at">
                                                <qc-icon name="clock" :size="12" /> 上次登录: {{ new Date(user.last_login_at).toLocaleString('zh-CN') }}
                                            </span>
                                            <span class="ml-12" v-if="user.login_count !== undefined">
                                                <qc-icon name="lock" :size="12" /> 登录: {{ user.login_count }}次
                                            </span>
                                        </div>
                                        <!-- v7.37 (R4 / R4-13): 3 行结构统一 — 当前账号也有状态位, 但不允许自我禁用 -->
                                        <div class="user-status-row">
                                            <span class="text-sm-secondary-flex6">
                                                账号状态:
                                                <el-switch v-model="user.enabled" size="small" :active-text="user.enabled ? '启用' : '禁用'"
                                                    :disabled="currentUser && user.username === currentUser.username"
                                                    @change="toggleUserEnabled(user)">
                                                </el-switch>
                                            </span>
                                        </div>
                                    </div>
                                </div>
                                <div class="user-actions-enhanced">
                                    <el-button size="small" type="primary" @click="editUser(user)">编辑</el-button>
                                    <el-button size="small" type="warning" @click="resetUserPassword(user)">重置密码</el-button>
                                    <!-- v7.37 (R4 / R4-13): 危险操作改文字按钮, 保留二次确认; 当前账号无删除 -->
                                    <el-button v-if="!(currentUser && user.username === currentUser.username)" size="small" type="danger" link @click="deleteUser(user.username)">删除</el-button>
                                </div>
                            </div>
                    </div>
                    </div>

                    <!-- 分组配置 Tab -->
                    <div v-if="userPageTab === 'groups'">

                    <!-- 分组列表 -->
                    <div v-for="(g, gid) in allGroups" :key="gid" class="card mb-12">
                        <div class="flex-between-start-wrap">
                            <div class="flex-1-min200">
                                <div class="flex-c-gap-8-mb4">
                                    <strong class="text-lg">{{ g.name }}</strong>
                                    <span class="text-10-tertiary">{{ gid }}</span>
                                    <span class="text-10-tertiary" v-if="g.locked"><qc-icon name="lock" :size="12" /></span>
                                </div>
                                <div class="text-sm-secondary-mb6">{{ g.description }}</div>
                                <div class="text-sm-tertiary">
                                    成员 {{ getGroupMemberCount(gid) }}人 · 菜单 {{ getMenuEnabledCount(g) }}/{{ Object.keys(g.visible_menus || {}).length }}
                                </div>
                            </div>
                            <div class="flex-gap-6-shrink0">
                                <el-button v-if="!g.locked" size="small" @click="toggleGroupExpand(gid)"><qc-icon name="users" :size="14" /> {{ expandedGroups[gid] ? '收起' : '成员' }}</el-button>
                                <el-button size="small" type="primary" @click="openMenuConfig(gid)"><qc-icon name="settings" :size="14" /> 菜单</el-button>
                                <el-button v-if="!g.locked" size="small" type="danger" @click="deleteGroupConfig(gid)">删除</el-button>
                            </div>
                        </div>
                        <!-- 成员列表（锁定组始终显示，非锁定组展开后显示） -->
                        <div class="section-sub-block-top" v-if="g.locked || expandedGroups[gid]">
                            <div class="flex-wrap-gap-6">
                                <span class="chip-member" v-for="u in userList.filter(u => (u.group || u.role) === gid)" :key="u.username">
                                    {{ u.username }}<span class="color-primary" v-if="u.role==='admin'"> · 管理</span>
                                </span>
                                <span class="text-sm-tertiary" v-if="getGroupMemberCount(gid) === 0">暂无成员</span>
                            </div>
                        </div>
                    </div>
                    <div class="text-center-tertiary-pad20" v-if="Object.keys(allGroups).length === 0">暂无分组数据</div>
                    </div>

                    <!-- v3.17.15 (FR-3.17.15): 开放 API — API Key 管理 -->
                    <div class="card mt-14">
                        <div class="card-title"><qc-icon name="key" :size="14" /> 开放 API <span class="text-sm-tertiary">开发者能力 (V6.6.1 决策 D8: 暂不拆分, 保留于用户与权限)</span></div>
                        <p class="color-secondary">为外部程序签发只读 API Key（库中仅存哈希，明文只展示一次；行情数据不可达时开放接口返回 degraded 占位）。</p>
                        <div class="flex-gap-8-mb12">
                            <el-input class="w-160" v-model="openApiKeyName" placeholder="Key 名称（可选）" size="small" />
                            <el-select class="w-select" v-model="openApiKeyRole" size="small">
                                <el-option label="只读" value="read" />
                            </el-select>
                            <el-button type="primary" size="small" :loading="openApiLoading" @click="generateOpenApiKey">生成 Key</el-button>
                            <el-button size="small" @click="loadOpenApiKeys">刷新</el-button>
                        </div>
                        <div v-if="newOpenApiKey" class="openapi-new-key">
                            <div class="text-sm-secondary">新 Key（仅展示一次，请立即复制保存）:</div>
                            <div class="flex-gap-6">
                                <code class="openapi-key-code">{{ newOpenApiKey }}</code>
                                <el-button size="small" @click="copyOpenApiKey">复制</el-button>
                            </div>
                        </div>
                        <div class="section-sub-block-top" v-if="openApiKeys.length">
                            <div v-for="k in openApiKeys" :key="k.id" class="openapi-key-row">
                                <div class="flex-between-wrap-gap6">
                                    <div class="flex-1-min200">
                                        <span class="openapi-key-prefix">{{ k.prefix }}...</span>
                                        <span class="text-sm-tertiary">{{ k.name }} · {{ k.role }} · {{ k.created_at }}</span>
                                        <span v-if="k.enabled === 0" class="user-disabled-badge">已吊销</span>
                                    </div>
                                    <div class="flex-gap-6-shrink0">
                                        <el-button v-if="k.enabled" size="small" type="danger" @click="revokeOpenApiKey(k)">吊销</el-button>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="text-sm-tertiary" v-else>暂无 API Key</div>
                    </div>
                    <!-- /v3.17.15 (FR-3.17.15): 开放 API — API Key 管理 -->

                    </div>
                    </div>
                    <!-- v3.17.5 (FR-3.17.5): 用量统计 — 资源监控/调度任务/备份磁盘/页面热度 (自系统状态移入) -->
                    <div v-else-if="currentSubPage === 'usage'">
                        <qc-state-panel v-if="sysMonitorError" type="error" :title="t('state.usageError')" :desc="t('state.descService')" @retry="loadSysMonitor"></qc-state-panel>
                        <template v-else>
                        <!-- V6.6.1 (PRD F-6.6.8 方案A): 运维健康摘要条 — 替代重复整块渲染, 点击跳转对应子页 -->
                        <div class="card mb-14">
                            <div class="card-title"><qc-icon name="activity" :size="14" /> 运维健康摘要 <span class="text-sm-tertiary">点击跳转详情</span></div>
                            <!-- v7.22 (FR-7): 原 flex-wrap-gap-12 默认 stretch，badge 文字贴顶 -->
                            <div class="flex-c-gap-12-wrap">
                                <span class="health-badge" :class="(healthDetail.data_sources || []).some(d => d.routing_status === 'cooling' || d.degraded) ? 'qc-text-warning' : 'qc-text-success'">
                                    <qc-icon :name="(healthDetail.data_sources || []).some(d => d.routing_status === 'cooling' || d.degraded) ? 'alert-triangle' : 'check'" :size="13" /> 数据源 {{ (healthDetail.data_sources || []).filter(d => d.routing_status === 'cooling' || d.degraded).length }} 个降级
                                </span>
                                <el-button size="small" text @click="goSystemSub('health')">数据源健康详情</el-button>
                                <span class="health-badge" :class="Object.values(healthDetail.scheduler_tasks || {}).some(t => t.last_status === 'failed') ? 'qc-text-error' : 'qc-text-success'">
                                    <qc-icon :name="Object.values(healthDetail.scheduler_tasks || {}).some(t => t.last_status === 'failed') ? 'alert-triangle' : 'check'" :size="13" /> 调度失败 {{ Object.values(healthDetail.scheduler_tasks || {}).filter(t => t.last_status === 'failed').length }}
                                </span>
                                <el-button size="small" text @click="goSystemSub('schedule')">调度任务详情</el-button>
                                <span class="health-badge" :class="factCheck && factCheck.pass_rate != null && factCheck.pass_rate < 90 ? 'qc-text-warning' : 'qc-text-success'">
                                    <qc-icon name="shield" :size="13" /> AI 护栏通过率 {{ factCheck && factCheck.pass_rate != null ? factCheck.pass_rate + '%' : '—' }}
                                </span>
                                <el-button size="small" text @click="goSystemSub('guard')">事实护栏详情</el-button>
                                <span class="health-badge"><qc-icon name="hard-drive" :size="13" /> 最近备份 {{ healthDetail.backup_last_success || '暂无' }}</span>
                                <el-button size="small" text @click="goSystemSub('config')">备份设置</el-button>
                                <!-- v7.27 (FR-3/FR-7): 交易日历来源 / 覆盖年份 / 降级 -->
                                <span class="health-badge" :class="(healthDetail.trading_calendar && healthDetail.trading_calendar.degraded) ? 'qc-text-warning' : 'qc-text-success'">
                                    <qc-icon :name="(healthDetail.trading_calendar && healthDetail.trading_calendar.degraded) ? 'alert-triangle' : 'calendar'" :size="13" /> 交易日历 {{ (healthDetail.trading_calendar && healthDetail.trading_calendar.disk_years || []).join('/') || '—' }}<template v-if="healthDetail.trading_calendar && healthDetail.trading_calendar.degraded">（降级）</template>
                                </span>
                            </div>
                        </div>
                        <!-- v3.22-I2: 用量统计卡片化 — 2卡片网格 (运维健康摘要已上移独立卡) -->
                        <div class="usage-card-grid">
                        <!-- 卡1: 资源监控 -->
                        <div class="usage-card">
                            <div class="usage-card-title"><qc-icon name="cpu" :size="14" /> 资源监控<span class="usage-card-title-sub">服务器实时资源</span></div>
                            <div class="usage-ai-panel">
                                <div class="usage-ai-panel-title">实时指标
                                    <span class="usage-ai-panel-meta">CPU/内存/磁盘</span>
                                </div>
                                <div class="usage-ai-summary">
                                    <div class="usage-ai-stat usage-ai-stat-meter">
                                        <div class="usage-ai-stat-head"><span class="usage-ai-card-icon"><qc-icon name="cpu" :size="14" /></span><span class="usage-ai-stat-label">CPU</span></div>
                                        <div class="usage-ai-stat-num">{{ sysMonitor.cpu_percent != null ? sysMonitor.cpu_percent + '%' : '—' }}</div>
                                        <div class="meter-bar"><div class="meter-fill" :style="{width: Math.min(sysMonitor.cpu_percent ?? 0, 100) + '%'}"></div></div>
                                    </div>
                                    <div class="usage-ai-stat usage-ai-stat-meter">
                                        <div class="usage-ai-stat-head"><span class="usage-ai-card-icon"><qc-icon name="brain" :size="14" /></span><span class="usage-ai-stat-label">内存</span></div>
                                        <div class="usage-ai-stat-num">{{ sysMonitor.mem_percent != null ? sysMonitor.mem_percent + '%' : '—' }}</div>
                                        <div class="meter-bar"><div class="meter-fill" :style="{width: Math.min(sysMonitor.mem_percent ?? 0, 100) + '%'}"></div></div>
                                    </div>
                                    <div class="usage-ai-stat usage-ai-stat-meter">
                                        <div class="usage-ai-stat-head"><span class="usage-ai-card-icon"><qc-icon name="hard-drive" :size="14" /></span><span class="usage-ai-stat-label">磁盘</span></div>
                                        <div class="usage-ai-stat-num">{{ sysMonitor.percent != null ? sysMonitor.percent + '%' : '—' }}</div>
                                        <div class="meter-bar"><div class="meter-fill" :style="{width: Math.min(sysMonitor.percent ?? 0, 100) + '%'}"></div></div>
                                    </div>
                                    <div class="usage-ai-stat">
                                        <div class="usage-ai-stat-head"><span class="usage-ai-card-icon"><qc-icon name="clock" :size="14" /></span><span class="usage-ai-stat-label">运行时长</span></div>
                                        <div class="usage-ai-stat-num">{{ sysMonitor.uptime ? sysMonitor.uptime.toFixed(2) + 'h' : '--' }}</div>
                                    </div>
                                    <div class="usage-ai-stat">
                                        <div class="usage-ai-stat-head"><span class="usage-ai-card-icon"><qc-icon name="radio-tower" :size="14" /></span><span class="usage-ai-stat-label">平均延迟</span></div>
                                        <div class="usage-ai-stat-num">{{ sysMonitor.metrics?.avg_ms ?? '--' }}<small>ms</small></div>
                                    </div>
                                    <div class="usage-ai-stat">
                                        <div class="usage-ai-stat-head"><span class="usage-ai-card-icon"><qc-icon name="alert-triangle" :size="14" /></span><span class="usage-ai-stat-label">错误率</span></div>
                                        <!-- V6.6: 错误率阈值派生色（数值比较），保留内联 -->
                                        <div class="usage-ai-stat-num" :style="{color: (sysMonitor.metrics?.error_rate ?? 0) > 5 ? 'var(--el-danger)' : 'var(--color-primary)'}">{{ sysMonitor.metrics?.error_rate ?? 0 }}%</div>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <!-- V6.6.1 (PRD F-6.6.8 方案A): 移除与 health/schedule/guard 重复的数据源健康/运维状态整块, 由顶部健康摘要条替代 -->
                        <!-- 卡4: AI 用量 -->
                        <div class="usage-card">
                            <div class="usage-card-title"><qc-icon name="bot" :size="14" /> AI 用量<span class="usage-card-title-sub">30s 自动刷新</span></div>
                            <div class="section-block-top">
                            <div class="section-title-base flex-between">
                                <span>用量汇总</span>
                                <el-button size="small" @click="loadAiUsage">刷新</el-button>
                            </div>
                            <div class="usage-ai-panel">
                                <div class="usage-ai-panel-title">AI 用量汇总
                                    <span class="usage-ai-panel-meta">累计 · 今日 · 最近</span>
                                </div>
                                <div class="usage-ai-summary">
                                    <div class="usage-ai-stat">
                                        <div class="usage-ai-stat-head"><span class="usage-ai-card-icon">Σ</span><span class="usage-ai-stat-label">累计调用</span></div>
                                        <div class="usage-ai-stat-num">{{ aiUsage.total_calls ?? 0 }}</div>
                                    </div>
                                    <div class="usage-ai-stat">
                                        <div class="usage-ai-stat-head"><span class="usage-ai-card-icon">今</span><span class="usage-ai-stat-label">今日调用</span></div>
                                        <div class="usage-ai-stat-num">{{ todayAiCalls }}</div>
                                    </div>
                                    <div class="usage-ai-stat">
                                        <div class="usage-ai-stat-head"><span class="usage-ai-card-icon">历</span><span class="usage-ai-stat-label">最近调用日</span></div>
                                        <div class="usage-ai-stat-num">{{ lastAiCallDay || '--' }}</div>
                                    </div>
                                </div>
                            </div>
                            <div class="usage-ai-grid">
                                <div class="usage-ai-panel" v-if="aiModelRank.length">
                                    <div class="usage-ai-panel-title">模型调用分布
                                        <span class="usage-ai-panel-meta">{{ aiModelRank.length }} 个模型</span>
                                    </div>
                                    <div class="usage-ai-model-row" v-for="(m, i) in aiModelRank" :key="m.name">
                                        <span class="usage-ai-model-no" :class="i < 3 ? 'usage-ai-model-no-top' : ''">{{ i + 1 }}</span>
                                        <span class="usage-ai-model-name" :title="m.name">{{ m.name }}</span>
                                        <span class="usage-ai-model-bar">
                                            <span class="usage-ai-model-fill" :style="{width: Math.round(m.count / aiModelMax * 100) + '%'}"></span>
                                        </span>
                                        <span class="usage-ai-model-pct">{{ aiTotal > 0 ? Math.round(m.count / aiTotal * 100) + '%' : '—' }}</span>
                                        <span class="usage-ai-model-count">{{ m.count }}</span>
                                    </div>
                                </div>
                                <div class="usage-ai-panel" v-else><div class="usage-ai-panel-title">模型调用分布</div><div class="text-sm-tertiary">暂无 AI 调用记录</div></div>
                                <div class="usage-ai-panel">
                                    <div class="usage-ai-panel-title">近 30 天调用趋势
                                        <span class="usage-ai-panel-meta">峰值 {{ aiDayPeak }} 次</span>
                                    </div>
                                    <div class="usage-ai-chart" v-if="aiDayTrend.length">
                                        <div class="usage-ai-bar-col" v-for="(d, idx) in aiDayTrend" :key="d.day" :title="d.day + ': ' + d.count + ' 次'">
                                            <div class="usage-ai-bar" :class="idx === aiDayTrend.length - 1 ? 'usage-ai-bar-today' : ''" :style="{height: Math.max(d.count / aiDayMax * 64, d.count ? 2 : 1) + 'px'}"></div>
                                            <div class="usage-ai-bar-label" v-if="idx === 0 || d.day.slice(8) === '01' || idx === aiDayTrend.length - 1">{{ d.day.slice(5) }}</div>
                                        </div>
                                    </div>
                                    <!-- v7.37 (R4 / R4-19): 空趋势给明确空态与行动, 不再只显示空坐标轴 -->
                                    <qc-state-panel v-else type="empty" icon="bar-chart-3" title="暂无调用数据" desc="近 30 天没有 AI 调用记录；可在「AI 服务」配置并启用模型后自动累计">
                                        <template #action>
                                            <el-button size="small" type="primary" @click="goSystemSub('autoeval')">去 AI 服务</el-button>
                                        </template>
                                    </qc-state-panel>
                                </div>
                            </div>
                        </div>
                        </div><!-- /AI用量卡 -->
                        <!-- v7.39 (FR-06): 页面热度并入用量卡网格（半宽同规格），排行条不再横跨整行 -->
                        <div class="usage-card-extra usage-card">
                            <div class="usage-card-title"><qc-icon name="flame" :size="14" /> 页面热度<span class="usage-card-title-sub">近 {{ analyticsDays }} 天</span></div>
                            <div class="section-block-top">
                            <div class="section-title-base flex-between">
                                <span>排行</span>
                                <div class="flex-gap-4">
                                    <el-button size="small" :type="analyticsDays === 7 ? 'primary' : ''" @click="setAnalyticsDays(7)">近7天</el-button>
                                    <el-button size="small" :type="analyticsDays === 14 ? 'primary' : ''" @click="setAnalyticsDays(14)">近14天</el-button>
                                    <el-button size="small" :type="analyticsDays === 30 ? 'primary' : ''" @click="setAnalyticsDays(30)">近30天</el-button>
                                </div>
                            </div>
                            <div class="usage-ai-panel">
                                <div class="flex-col-gap-6 usage-rank-scroll" v-if="analyticsRank.length">
                                    <div class="rank-row" v-for="(r, i) in analyticsRank.slice(0, 10)" :key="r.page">
                                        <span class="rank-no" :class="i < 3 ? 'rank-no-top' : ''">{{ i + 1 }}</span>
                                        <span class="rank-name flex-1">{{ pageHeatName(r.page) }}</span>
                                        <span class="rank-bar"><span class="rank-bar-fill" :style="{width: Math.round((r.views || 0) / analyticsMaxViews * 100) + '%'}"></span></span>
                                        <span class="rank-views color-secondary">{{ r.views }} 次</span>
                                    </div>
                                </div>
                                <div class="usage-ai-empty" v-else>暂无访问数据</div>
                            </div>
                        </div>
                        </div><!-- /页面热度卡 -->
                        </div><!-- /usage-card-grid -->
                        </template>
                    </div>

                    <div v-else-if="currentSubPage === 'about'">
                        <div class="card">
                            <div class="about-logo-row">
                                <svg class="about-logo-img" viewBox="0 0 100 100" width="44" height="44" aria-label="量化日历 logo" role="img">
                                    <rect width="100" height="100" rx="20" fill="var(--logo-bg)"/>
                                    <rect x="2" y="2" width="96" height="96" rx="18" fill="none" stroke="var(--logo-border)" stroke-width="3" opacity="0.85"/>
                                    <line x1="20" y1="78" x2="82" y2="78" stroke="var(--logo-border)" stroke-width="3.5" stroke-linecap="round" opacity="0.55"/>
                                    <rect x="22" y="58" width="15" height="20" rx="3.5" fill="var(--logo-blue)" opacity="0.95"/>
                                    <rect x="42.5" y="42" width="15" height="36" rx="3.5" fill="var(--logo-yellow)" opacity="0.95"/>
                                    <rect x="63" y="26" width="15" height="52" rx="3.5" fill="var(--logo-red)"/>
                                    <rect x="63" y="26" width="15" height="14" rx="3.5" fill="var(--logo-white)" opacity="0.35"/>
                                    <path d="M24 70 L42 56 L58 46 L74 34" fill="none" stroke="var(--logo-border)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" opacity="0.5"/>
                                </svg>
                                <div class="about-logo-text">
                                    <div class="about-logo-title">{{ t('login.title') }}</div>
                                    <div class="about-logo-sub">{{ t('login.subtitle') }}</div>
                                </div>
                            </div>
                            <div class="card-title"><qc-icon name="book-open" :size="14" /> 软件简介</div>
                            <div class="about-body-text">
                                <p class="m-0-0-12">基于<strong class="color-text-primary">美林时钟经济周期理论</strong>，融合多策略选股与 AI 深度评估的智能投研工具。</p>
                                <p class="m-0"><strong class="color-text-primary">核心功能：</strong></p>
                                <ul class="about-ul">
                                    <li><strong class="about-item-name">美林时钟</strong> — GDP/CPI/PMI/社融/利率五维评分，四阶段自动切换，历史轮次追溯</li>
                                    <li><strong class="about-item-name">多策略选股</strong> — 多因子/行业轮动/资金流/指数增强，共识榜交叉验证</li>
                                    <li><strong class="about-item-name">AI 每日复盘</strong> — 收盘后自动生成市场复盘，AI 解读指数/板块/资金/情绪</li>
                                    <li><strong class="about-item-name">多因子体检</strong> — 估值/基本面/资金面/情绪面/技术面，个股五维体检</li>
                                    <li><strong class="about-item-name">回测工作台</strong> — 单/多策略回测对比，收益/回撤/夏普/净值可视化</li>
                                    <li><strong class="about-item-name">评估胜率追踪</strong> — 评估命中率统计，决策复盘</li>
                                    <li><strong class="about-item-name">模拟组合</strong> — 持仓/买卖调仓/实时盈亏/收益曲线</li>
                                    <li><strong class="about-item-name">AI 问股</strong> — 多轮上下文 + 多股对比 + 事实数据护栏</li>
                                    <li><strong class="about-item-name">移动端 & PWA</strong> — 375px 优化、离线可读、手势操作</li>
                                    <li><strong class="about-item-name">开放 API</strong> — API Key 接入只读行情/日历/评估，Webhook 事件订阅</li>
                                    <li><strong class="about-item-name">国际化</strong> — 中/英/日/韩/繁中 5 语切换，偏好持久化</li>
                                    <li><strong class="about-item-name">飞书推送</strong> — 定时推送每日选股报告</li>
                                    <li><strong class="about-item-name">数据源</strong> — Tushare Pro / sxsc / akshare 三源热备</li>
                                </ul>
                            </div>
                        </div>
                        <div class="card">
                            <div class="card-title"><qc-icon name="pin" :size="14" /> 软件版本</div>
                            <div class="flex-c-gap-16-wrap">
                                <span class="version-badge">v{{ appVersion }}</span>
                                <span class="text-success-md">● 服务运行中</span>
                            </div>
                            <!-- v7.37 (R5): 并入原「系统组件」单行卡, 减少近空卡 -->
                            <div class="text-sm-tertiary-mt10">系统组件：FastAPI · Vue 3 · Element Plus · ECharts · Tushare Pro</div>
                        </div>
                        <!-- V6.6.1 (PRD F-6.6.8 方案A): 操作审计已移入 status 子页 — 运行监控组 -->
                        <!-- v3.2.0-T24: 问题反馈 -->
                        <div class="card">
                            <div class="card-title"><qc-icon name="message-circle" :size="14" /> 问题与反馈</div>
                            <div class="flex-col-gap-10">
                                <el-input v-model="feedbackText" type="textarea" :rows="3" placeholder="描述你遇到的问题或建议 (系统信息会自动附带)"></el-input>
                                <div class="flex-end-gap-8">
                                    <el-button size="small" @click="submitFeedback" :loading="feedbackSubmitting" type="primary">提交反馈</el-button>
                                </div>
                                <!-- v7.37 (R5): 并入原「联系与反馈」单行卡 -->
                                <div class="text-sm-tertiary">维护团队：犇犇量化团队 · 反馈请使用本表单</div>
                            </div>
                        </div>
                        <div class="card border-left-warning">
                            <div class="card-title"><qc-icon name="alert-triangle" :size="14" /> 风险提示</div>
                            <div class="about-body-text">
                                <p class="m-0-0-8"><strong class="color-text-primary">本系统仅供学习研究，不构成任何投资建议。</strong></p>
                                <p class="m-0-0-8">• 选股结果基于历史数据和量化模型，<strong>过往表现不代表未来收益</strong></p>
                                <p class="m-0-0-8">• 宏观指标存在滞后性，AI 评估为机器生成，不构成专业投资分析</p>
                                <p class="m-0">• 数据来源 Tushare Pro 及公开数据，不保证完整性和准确性。<strong>投资有风险，入市需谨慎</strong></p>
                            </div>
                        </div>
                    </div>
                    </div>
    `;window.__quantModules=window.__quantModules||{};window.__quantModules.systemPage=window.__quantModules.systemPage||{};window.__quantModules.systemPage.view=window.__quantModules.systemPage.part1+window.__quantModules.systemPage.part1b+window.__quantModules.systemPage.part2+window.__quantModules.systemPage.part2b;(function(){const{inject:be}=Vue;window.__quantComponents=window.__quantComponents||{},window.__quantComponents.SystemPage={name:"qc-system-page",template:window.__quantModules.systemPage.view,setup(){const t=be("qcState");if(!t)return{};function ye(e){t.currentSubPage.value=e}function we(){d.value=!1,x(),U(),G()}Vue.watch(()=>t.currentSubPage&&t.currentSubPage.value,e=>{e==="autoeval"&&t.loadAiVendors&&t.loadAiVendors(),e==="datadict"&&ne(),e==="health"&&ie(),e==="notification"&&we(),e==="datasource"&&ae(),e!=="usage"&&le()});const xe=t.themeHues||[45,220,0,140,270,180],X=t.themeHueNames||{},ke=t.themeMode||Vue.computed(()=>"light"),_e=t.themeHue||Vue.ref(45);function qe(e){t.changeThemeMode&&t.changeThemeMode(e)}function ze(e){t.changeThemeHue&&t.changeThemeHue(parseInt(e,10))}function De(e){return t.hueColor?t.hueColor(e):e<0?"hsl(0, 0%, 46%)":"hsl("+e+", 75%, 42%)"}function Ce(e){return t.hueName?t.hueName(e):X[e]||"自定义 "+e}function Re(e){t.setNavMode&&t.setNavMode(e)}const ee=Vue.ref([]),R=Vue.ref([]),A=Vue.ref(!1),_=Vue.ref(!1);async function ae(){A.value=!0,_.value=!1;try{const a=await(await fetch("/api/meta/freshness")).json();a&&a.success?R.value=a.items||[]:_.value=!0}catch{_.value=!0}A.value=!1}const V=Vue.ref(""),se=Vue.ref("read"),v=Vue.ref(""),M=Vue.ref(!1),r=()=>window.__quantModules&&window.__quantModules.core||{},P=Vue.ref([]),T=Vue.ref(!1);async function Ae(){T.value=!0;try{const e=await fetch("/api/audit/logs?limit=20",{headers:r().authHeaders?r().authHeaders():{}}).then(function(a){if(!a.ok)throw new Error("HTTP "+a.status);return a.json()});P.value=e&&e.logs||[]}catch(e){console.error("[system] 审计加载失败:",e),P.value=[]}finally{T.value=!1}}const E=Vue.ref(!1),S=Vue.ref(null),te=Vue.ref(null),H=Vue.ref([]),q=Vue.ref(null);function Ve(e){return e==="completed"?"完成":e==="running"?"运行中":e==="pending"?"排队中":e==="cancelled"?"已取消":"失败"}async function b(){try{const a=await(await fetch("/api/jobs?limit=20")).json();a&&a.success&&(H.value=a.data&&a.data.tasks||[])}catch(e){console.warn("[system] 加载任务队列失败:",e)}}async function Me(e){try{await fetch("/api/jobs/"+e+"/cancel",{method:"POST"}),ElementPlus.ElMessage.success("已请求取消任务"),b()}catch(a){console.warn("[system] 取消任务失败:",a)}}const Pe=Vue.computed(()=>{const e=new Map;return(H.value||[]).forEach(function(a){const s=a.task_type||"unknown";let l=e.get(s);if(l||(l={task_type:s,total:0,failed:0,running:0,completed:0,lastFailedAt:"",items:[]},e.set(s,l)),l.total+=1,l.items.push(a),a.status==="failed"){l.failed+=1;const n=a.finished_at||a.created_at||"";n>l.lastFailedAt&&(l.lastFailedAt=n)}else a.status==="running"||a.status==="pending"?l.running+=1:a.status==="completed"&&(l.completed+=1)}),Array.from(e.values()).sort(function(a,s){return s.failed-a.failed||s.total-a.total})});async function Te(e){const a=(e.items||[]).filter(function(s){return s.status==="failed"})[0];if(a)try{const l=await(await fetch("/api/jobs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({task_type:a.task_type,payload:a.payload||{},max_retries:a.max_retries||0})})).json();l&&l.success?(ElementPlus.ElMessage.success("已重新提交任务"),b()):ElementPlus.ElMessage.error("重试失败")}catch(s){console.warn("[system] 重试任务失败:",s),ElementPlus.ElMessage.error("重试失败")}}function Ee(){b(),q.value=window.setInterval(b,15e3)}function le(){q.value&&(clearInterval(q.value),q.value=null)}Vue.onBeforeUnmount&&Vue.onBeforeUnmount(function(){le()});const c=Vue.ref({items:[]}),y=Vue.ref([]),z=Vue.ref(null),m=Vue.ref({data_sources:[],alerts:[]}),Se=function(){return r().authHeaders?r().authHeaders():{}},w=function(e){return fetch(e,{headers:Se()}).then(function(a){if(!a.ok)throw new Error("HTTP "+a.status);return a.json()})};async function ie(){E.value=!0,S.value=null;try{const[e,a,s,l]=await Promise.all([w("/api/reliability/freshness"),w("/api/reliability/heal-history?limit=20"),w("/api/reliability/startup-report"),w("/api/reliability/source-health")]);c.value=e&&e.data||{items:[]},y.value=a&&a.data||[],z.value=s&&s.data||null,m.value=l||{data_sources:[],alerts:[]},te.value=new Date().toLocaleTimeString()}catch(e){console.warn("[health] 加载失败:",e),S.value="健康数据加载失败: "+(e.message||""),c.value={items:[]},y.value=[]}finally{E.value=!1}}const I=Vue.ref(!1),F=Vue.ref(""),K=Vue.ref(""),p=Vue.ref({fields:[]});async function ne(){I.value=!0,F.value="";try{const e="/api/data-dict"+(K.value?"?category="+K.value:""),a=await w(e);p.value=a&&a.data||{fields:[]},D.value=1}catch(e){console.warn("[dict] 加载失败:",e),F.value="数据字典加载失败: "+(e.message||""),p.value={fields:[]}}finally{I.value=!1}}function He(e){return{fresh:"var(--color-success)",stale:"var(--color-danger)",missing:"var(--text-tertiary)",unknown:"var(--color-warning)"}[e]||"var(--text-secondary)"}function Ie(e){return{fresh:"正常",stale:"过期",missing:"缺失",unknown:"未知"}[e]||e}const Fe={strategies:"策略概览",overview:"概览",merrill:"美林时钟",market:"大盘行情",timing:"择时雷达",calendar:"量化日历",pool:"股票池",consensus:"策略共识榜",shortterm:"短线复盘","market-review":"每日复盘",ztpool:"涨停复盘",lhb:"龙虎榜",sector:"板块资金",ai:"智能评估",focus:"重点跟踪",watchlist:"我的自选",history:"评估历史","evaluation-analysis":"评估分析",portfolio:"组合持仓","chat-history":"问股历史",research:"策略研究","research-overview":"研究总览","quant-research":"量化研究","strategy-workbench":"策略工作台","research-history":"研究记录","pattern-lab":"形态匹配",marketplace:"策略市场",system:"平台设置",config:"系统配置",autoeval:"AI 服务",datasource:"数据源",user:"用户与权限",notification:"通知中心",about:"关于",ops:"运行监控",status:"系统状态",health:"数据源健康",schedule:"调度任务",usage:"用量统计",guard:"AI 事实校验",datadict:"数据字典",execution:"执行看板"};function Ke(e){return Fe[e]||e||"—"}const j=100,D=Vue.ref(1),je=Vue.computed(function(){const e=p.value&&p.value.fields||[],a=(D.value-1)*j;return e.slice(a,a+j)}),ce=Vue.computed(function(){const e=p.value&&p.value.fields||[];return Math.max(1,Math.ceil(e.length/j))});function Le(e){D.value=Math.min(Math.max(1,Number(e)||1),ce.value);const a=document.querySelector(".main-content");a&&(a.scrollTop=0)}const Ne=Vue.computed(()=>(c.value?c.value.items||[]:[]).filter(a=>a.status==="stale"||a.status==="missing").length),Oe=Vue.computed(function(){return(R.value||[]).some(function(e){return e.rows!=null})}),Ue=Vue.computed(()=>{const e=c.value&&c.value.items||[],a=y.value||[],s=m.value&&m.value.data_sources||[];return e.length===0&&a.length===0&&s.length===0}),Ge=Vue.computed(()=>{const e=c.value&&c.value.items||[],a=e.filter(f=>f.status==="fresh").length,s=e.filter(f=>f.status==="stale"||f.status==="missing").length,l=m.value&&m.value.data_sources||[],n=l.filter(f=>!me(f)).length,g=!!(z.value&&z.value.healthy),Z=(y.value||[]).length,k=Math.max(0,Math.min(100,100-s*10-n*15-(g?0:25))),qa=k>=90?"健康":k>=70?"注意":"异常";return{score:k,level:qa,key:k>=90?"ok":k>=70?"warn":"bad",items:[{label:"启动自检",ok:g,text:g?"通过":"异常"},{label:"数据新鲜度",ok:e.length>0&&s===0,text:e.length?a+"/"+e.length+" 正常":"暂无数据"},{label:"数据源",ok:l.length===0||n===0,text:l.length?l.length-n+"/"+l.length+" 正常":"暂无数据"},{label:"自愈记录",ok:Z===0,text:Z?Z+" 条待关注":"无异常"}]}}),oe=Vue.ref("rules"),re=Vue.ref([]),de=Vue.ref([]),ue=Vue.ref([]),o=Vue.ref(!1),L=Vue.ref(""),N=Vue.ref("price_above"),O=Vue.ref(""),h=Vue.ref(!1),ve=Vue.ref(60),i=Vue.ref(""),d=Vue.ref(!1);function Be(e){return{price_above:"价格突破",price_below:"价格跌破",pct_change:"涨跌幅超",volume_surge:"量比异动",new_pool:"入池"}[e]||e}async function x(){o.value=!0,d.value=!1;try{const e=await(await fetch("/api/alerts/rules")).json();re.value=e&&e.rules||[]}catch(e){i.value="规则加载失败: "+e,d.value=!0}finally{o.value=!1}}async function U(){o.value=!0,d.value=!1;try{const e=await(await fetch("/api/alerts/history?limit=50")).json();de.value=e&&e.history||[]}catch(e){i.value="历史加载失败: "+e,d.value=!0}finally{o.value=!1}}async function G(){o.value=!0,d.value=!1;try{const e=await(await fetch("/api/alerts/channels")).json(),a=await(await fetch("/api/alerts/silence")).json();ue.value=e&&e.channels||[],h.value=!!(a&&a.silenced)}catch(e){i.value="通道状态加载失败: "+e,d.value=!0}finally{o.value=!1}}function Je(e){oe.value=e,e==="rules"?x():e==="history"?U():G()}async function We(){const e=L.value.trim();if(!e){i.value="请填写股票代码";return}o.value=!0;try{const a={stock_code:e,rule_type:N.value};if(N.value!=="new_pool"){const l=Number(O.value);if(isNaN(l)){i.value="阈值必须为数值";return}a.threshold=l}const s=await(await fetch("/api/alerts/rules",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(a)})).json();s&&s.rule?(i.value="规则已添加",L.value="",O.value="",x()):i.value=s&&s.detail||"添加失败"}catch(a){i.value="添加失败: "+a}finally{o.value=!1}}async function $e(e){try{await fetch("/api/alerts/rules/"+e.id,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({enabled:!e.enabled})}),e.enabled=!e.enabled}catch(a){i.value="切换失败: "+a}}async function Qe(e){try{const a=await(await fetch("/api/alerts/rules/"+e.id,{method:"DELETE"})).json();a&&a.success?(i.value="规则已删除",x()):i.value="删除失败"}catch(a){i.value="删除失败: "+a}}async function pe(){try{const e=h.value?ve.value:0,a=await(await fetch("/api/alerts/silence",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({minutes:e})})).json();h.value=!!(a&&a.silenced),i.value=h.value?"已静默":"已恢复推送"}catch(e){i.value="静默设置失败: "+e}}async function Ye(){h.value=!1,await pe()}function me(e){return!!e&&!e.degraded}const Ze=Vue.computed(()=>(t&&t.analyticsRank&&t.analyticsRank.value||[]).reduce((a,s)=>Math.max(a,s.views||0),0)||1),B=()=>r().OPENAPI_ROUTE_BASE||"/api/openapi";async function J(){M.value=!0;try{const e=await r().apiFetch(B()+"/keys");ee.value=e&&e.data||[]}catch(e){ElementPlus.ElMessage.error("加载 API Key 失败: "+(e.message||""))}finally{M.value=!1}}async function Xe(){try{const e=await r().apiFetch(B()+"/keys",{method:"POST",body:JSON.stringify({name:V.value||"未命名",role:se.value||"read",expire_days:365})});e&&e.success?(v.value=e.api_key||"",V.value="",ElementPlus.ElMessage.success("API Key 已生成（明文仅展示一次）"),await J()):ElementPlus.ElMessage.error(e&&(e.detail||e.message)||"生成失败")}catch(e){ElementPlus.ElMessage.error("生成失败: "+(e.message||""))}}async function ea(){if(v.value)try{await navigator.clipboard.writeText(v.value),ElementPlus.ElMessage.success("已复制")}catch{ElementPlus.ElMessage.error("复制失败，请手动复制")}}async function aa(e){try{const a=await r().apiFetch(B()+"/keys/"+e.id,{method:"DELETE"});a&&a.success?(ElementPlus.ElMessage.success("Key 已吊销"),v.value&&e.prefix&&v.value.includes(e.prefix)&&(v.value=""),await J()):ElementPlus.ElMessage.error(a&&(a.detail||a.message)||"吊销失败")}catch(a){ElementPlus.ElMessage.error("吊销失败: "+(a.message||""))}}const sa={sxsc_tushare:"山西证券",tushare:"Tushare",akshare:"AkShare"};function ta(e){return sa[e]||e}const la=computed(()=>{var e;return(((e=t.healthMetrics)==null?void 0:e.value)||[]).map(a=>({name:ta(a.name),source:a.name,success_rate:a.success_rate,avg_latency_ms:a.avg_latency_ms,calls:a.calls||0,degraded:!!a.degraded,data_age_hours:a.data_age_hours!=null?a.data_age_hours:null,stale:!!a.stale,last_fetch:a.last_fetch||a.last_success||null}))});function ia(e){return e.degraded?"degraded":e.success_rate==null?"unknown":e.success_rate>=90?"ok":e.success_rate>=60?"warn":"bad"}function na(e){return e==null?"":e<1?"刚刚":e<24?Math.round(e)+"小时前":Math.floor(e/24)+"天前"}const u=t.aiUsage||Vue.ref({}),C=Vue.computed(()=>{const e=u.value&&u.value.by_model||{};return Object.entries(e).map(([a,s])=>({name:a,count:s})).sort((a,s)=>s.count-a.count)}),ca=Vue.computed(()=>C.value.reduce((e,a)=>Math.max(e,a.count),0)||1),W=Vue.ref(!1),$=Vue.ref(""),he=Vue.computed(()=>(t.aiVendors&&t.aiVendors.value||[]).find(a=>a.vendor_key===$.value)||null);function oa(e){$.value=e.vendor_key,W.value=!0}const ge=Vue.ref(!1),fe=Vue.ref("");function ra(e){fe.value=e,ge.value=!0}function da(e){return(e&&e.models||[]).some(a=>a.enabled!==!1)}function ua(e){const a=(e&&e.models||[]).map(s=>s.name);return C.value.filter(s=>a.indexOf(s.name)>=0).reduce((s,l)=>s+l.count,0)}const Q=Vue.ref(-1);function va(e){Q.value=e}function pa(e){const a=t.aiVendors&&t.aiVendors.value,s=Q.value;if(Q.value=-1,!a||s<0||s===e)return;const l=a.splice(s,1)[0];a.splice(e,0,l),t.saveAiVendors&&t.saveAiVendors()}async function ma(){const e=he.value;if(!e)return;const a=e.vendor_key;await t.removeVendor(e),(t.aiVendors&&t.aiVendors.value||[]).some(l=>l.vendor_key===a)||(W.value=!1)}const ha=Vue.computed(()=>C.value.reduce((e,a)=>e+a.count,0)||1),ga=Vue.computed(()=>Y.value.reduce((e,a)=>Math.max(e,a.count),0)||0),Y=Vue.computed(()=>{const e=u.value&&u.value.by_day||{},a=[],s=new Date;for(let l=29;l>=0;l--){const n=new Date(s.getFullYear(),s.getMonth(),s.getDate()-l),g=n.getFullYear()+"-"+String(n.getMonth()+1).padStart(2,"0")+"-"+String(n.getDate()).padStart(2,"0");a.push({day:g,count:e[g]||0})}return a}),fa=Vue.computed(()=>Y.value.reduce((e,a)=>Math.max(e,a.count),0)||1),ba=Vue.computed(()=>{const e=u.value&&u.value.by_day||{},a=new Date,s=a.getFullYear()+"-"+String(a.getMonth()+1).padStart(2,"0")+"-"+String(a.getDate()).padStart(2,"0");return e[s]||0}),ya=Vue.computed(()=>{const e=u.value&&u.value.by_day||{},a=Object.keys(e).filter(s=>(e[s]||0)>0);return a.length?a[a.length-1]:""});function wa(e){t.analyticsDays&&(t.analyticsDays.value=e),typeof t.loadAnalytics=="function"&&t.loadAnalytics()}const xa='<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>',ka='<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>';function _a(e){return e?ka:xa}return Ee(),{...t,themeHues:xe,themeHueNames:X,themeMode:ke,themeHue:_e,onThemeModeChange:qe,setThemeHue:ze,hueColor:De,hueName:Ce,onNavModeChange:Re,analyticsMaxViews:Ze,aiModelRank:C,aiModelMax:ca,aiDayTrend:Y,aiDayMax:fa,todayAiCalls:ba,lastAiCallDay:ya,aiDrawerOpen:W,aiDrawerKey:$,aiDrawerVendor:he,openAiDrawer:oa,dsDrawerOpen:ge,dsDrawerKey:fe,openDsDrawer:ra,aiVendorEnabled:da,aiVendorCalls:ua,aiDragStart:va,aiDrop:pa,deleteDrawerVendor:ma,aiTotal:ha,aiDayPeak:ga,setAnalyticsDays:wa,viewIcon:_a,openApiKeys:ee,openApiKeyName:V,openApiKeyRole:se,newOpenApiKey:v,openApiLoading:M,loadOpenApiKeys:J,generateOpenApiKey:Xe,copyOpenApiKey:ea,revokeOpenApiKey:aa,healthRows:la,healthClass:ia,fmtAge:na,staleAssetCount:Ne,healthDashboard:Ge,jobQueue:H,loadJobQueue:b,cancelJob:Me,jobStatusText:Ve,jobQueueGroups:Pe,retryJob:Te,auditLogs:P,auditLoading:T,loadAuditLogs:Ae,healthLoading:E,healthError:S,healthUpdatedAt:te,freshnessData:c,healHistory:y,startupReport:z,sourceHealth:m,freshnessHasRows:Oe,healthAllEmpty:Ue,refreshHealth:ie,statusColor:He,statusLabel:Ie,sourceOk:me,pageHeatName:Ke,dictLoading:I,dictError:F,dictCategory:K,dictData:p,loadDataDict:ne,dictPage:D,dictRowsPaged:je,dictPageCount:ce,setDictPage:Le,ncTab:oe,ncRules:re,ncHistory:de,ncChannels:ue,ncLoading:o,ncNewCode:L,ncNewType:N,ncNewThreshold:O,ncSilence:h,ncSilenceMinutes:ve,ncMsg:i,ncTypeLabel:Be,onNcTab:Je,loadAlertRules:x,loadAlertHistory:U,loadAlertChannels:G,addAlertRule:We,toggleAlertRule:$e,removeAlertRule:Qe,applySilence:pe,clearSilence:Ye,freshnessItems:R,freshnessLoading:A,freshnessError:_,loadFreshness:ae,ncError:d,goSystemSub:ye}}}})();
