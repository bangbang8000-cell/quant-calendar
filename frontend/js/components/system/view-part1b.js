// 6.3.0 (T-6.3.0.5): 系统页模板片段 一 —— 由 system-page.js 原内联模板逐字符切出
// 装配见同目录 view.js（按 + 顺序拼接 = 拆分前原模板，指纹逐项对拍）
window.__quantModules = window.__quantModules || {};
window.__quantModules.systemPage = window.__quantModules.systemPage || {};
window.__quantModules.systemPage.part1b = `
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

`;
