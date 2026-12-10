// 6.3.0 (T-6.3.0.5): 系统页模板片段 二 —— 由 system-page.js 原内联模板逐字符切出
// 装配见同目录 view.js（按 + 顺序拼接 = 拆分前原模板，指纹逐项对拍）
window.__quantModules = window.__quantModules || {};
window.__quantModules.systemPage = window.__quantModules.systemPage || {};
window.__quantModules.systemPage.part2 = `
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
    `;
