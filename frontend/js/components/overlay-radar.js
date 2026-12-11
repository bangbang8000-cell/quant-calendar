// quant-calendar v7.11 (FR-7.11-1): 择时雷达 — 消费 /api/timing/* (v7.5 交付的 Overlay 域)
// 产物口径: 8 个择时策略只输出 TimingSignal -> 仓位系数, 不产持仓矩阵、不进选股日历。
// 本面板为只读研究视图: 不写库、不生成持仓, 仅在页脚双写该契约, 避免误读为选股信号。
(function () {
  const { ref, computed, onMounted, watch, inject } = Vue;
  const S = () => window.__quantModules.v711;

  window.__quantComponents = window.__quantComponents || {};

  window.__quantComponents.TimingRadar = {
    name: 'qc-timing-radar',
    template: `
      <div class="qc711-panel">
        <div class="qc711-head">
          <div class="card-title"><qc-icon name="gauge" :size="14" /> 择时雷达</div>
          <span class="qc711-hint">Overlay 口径 · 只输出仓位系数 · 不产持仓矩阵 / 不进日历</span>
        </div>

        <div class="qc711-toolbar">
          <el-input v-model="symbol" size="small" placeholder="标的代码，如 000001.SH"
                    class="qc711-w160" @keyup.enter.native="runEvaluate" />
          <el-select v-model="sid" size="small" placeholder="选择择时策略" class="qc711-w260" filterable>
            <el-option v-for="s in strategies" :key="s.id" :label="s.name + '（' + s.id + '）'" :value="s.id" />
          </el-select>
          <el-button type="primary" size="small" :loading="evaluating" @click="runEvaluate">
            <qc-icon name="play" :size="14" /> 评估信号
          </el-button>
          <el-button size="small" :loading="stateLoading" @click="loadState">
            <qc-icon name="refresh" :size="14" /> 市场状态
          </el-button>
        </div>

        <qc-state-panel v-if="error" type="error" title="择时评估失败" :desc="error" @retry="runEvaluate"></qc-state-panel>

        <div v-else class="qc711-grid-2">
          <!-- 当前信号 -->
          <div class="qc711-card">
            <div class="qc711-card-title">当前信号</div>
            <template v-if="result && result.current_signal">
              <div class="qc711-kv">
                <span class="qc711-k">动作</span>
                <span class="qc711-v"><span :class="S.signalClass(result.current_signal.action, result.current_signal.tone)">{{ result.current_signal.label || S.actionLabel(result.current_signal.action) }}</span></span>
              </div>
              <div class="qc711-kv"><span class="qc711-k">信号强度</span><span class="qc711-v">{{ S.num(result.current_signal.strength, 3) }}</span></div>
              <div class="qc711-kv"><span class="qc711-k">目标仓位</span><span class="qc711-v">{{ S.pct(result.current_exposure) }}</span></div>
              <div class="qc711-kv"><span class="qc711-k">数据来源</span><span class="qc711-v">{{ sourceText }}</span></div>
              <!-- v7.16 FR-5: 信号三要素 — 数据截止/生成时间/口径 -->
              <div class="qc711-kv"><span class="qc711-k">信号截至</span><span class="qc711-v">{{ signalAsOf }}</span></div>
              <div class="qc711-kv"><span class="qc711-k">生成于</span><span class="qc711-v">{{ signalGeneratedAt }}</span></div>
              <div v-if="result.degraded" class="qc711-degraded-warn">⚠ 真实行情不可用, 当前为模拟信号, 仅供研究参考, 不构成投资建议。</div>
              <div class="qc711-note">{{ result.current_signal.message || '—' }}</div>
            </template>
            <div v-else class="qc711-empty">选择策略后点「评估信号」；截至今日收盘判信号，次日 09:30 开盘价成交（T+1 口径）。</div>
          </div>

          <!-- 市场状态 -->
          <div class="qc711-card">
            <div class="qc711-card-title">市场状态（HMM 四态）</div>
            <template v-if="mktState">
              <div class="qc711-kv">
                <span class="qc711-k">状态</span>
                <span class="qc711-v">
                  <span class="qc711-badge" :class="S.stateTone(mktState.state)">{{ S.stateLabel(mktState.state) }}</span>
                  <span class="qc711-dim">{{ mktState.engine === 'hmmlearn' ? 'HMM' : '启发式' }}</span>
                </span>
              </div>
              <div class="qc711-kv"><span class="qc711-k">置信度</span><span class="qc711-v">{{ S.pct(mktState.confidence) }}</span></div>
              <div class="qc711-kv"><span class="qc711-k">市场温度</span><span class="qc711-v">{{ S.num(mktState.temperature, 1) }} / 100</span></div>
              <div class="qc711-kv"><span class="qc711-k">ADX 档位</span><span class="qc711-v">{{ mktState.adx_tier || '—' }}</span></div>
              <div class="qc711-kv"><span class="qc711-k">状态仓位上限</span><span class="qc711-v">{{ S.pct(mktState.exposure_cap) }}</span></div>
              <div class="qc711-kv"><span class="qc711-k">温度仓位系数</span><span class="qc711-v">{{ S.pct(mktState.temperature_exposure) }}</span></div>
            </template>
            <div v-else class="qc711-empty">尚未拉取。市场状态用于解释择时信号所处环境，不改写信号。</div>
          </div>
        </div>

        <!-- 自选股择时矩阵 (v7.13): 自动加载自选股 × 全部择时策略 -->
        <div class="qc711-card qc711-matrix-card">
          <div class="qc711-matrix-head">
            <div class="qc711-card-title">
              <qc-icon name="bar-chart" :size="14" /> 择时信号矩阵
              <span class="qc711-matrix-meta" v-if="matrix && !calendarInherited">
                已评估 {{ matrix.evaluated_count }} / {{ matrix.symbol_count }} 只
                <span v-if="matrixSource === 'calendar'">· 日历新增（池日期 {{ matrix.poolDate || calendarDate }}）</span>
                <span v-else-if="matrix.from_watchlist">· 来源: 自选股列表</span>
                <span v-else>· 显式标的</span>
                <span v-if="matrix.truncated"> · 已评估 {{ matrix.symbol_count }} / 请求 {{ matrix.requested_count }} 只，超出上限已截断</span>
              </span>
              <span class="qc711-matrix-meta" v-if="matrix && matrixCacheText">{{ matrixCacheText }}</span>
            </div>
            <div class="qc711-toolbar">
              <!-- v7.33 FR-5: 雷达从"当前快照"扩到"历史效能"——后者直接调共用回测引擎 -->
              <el-radio-group v-model="renderMode" size="mini">
                <el-radio-button value="signal">当前信号</el-radio-button>
                <el-radio-button value="efficacy">近12个月效能</el-radio-button>
              </el-radio-group>
              <el-radio-group v-model="matrixSource" size="mini" @change="loadMatrix(false)">
                <el-radio-button value="watchlist">自选股</el-radio-button>
                <el-radio-button value="calendar">日历新增</el-radio-button>
              </el-radio-group>
              <el-date-picker v-if="matrixSource === 'calendar'" v-model="calendarDate" type="date"
                              size="mini" value-format="YYYY-MM-DD" placeholder="选池日期"
                              class="qc711-w160" @change="loadMatrix(false)" />
              <el-button size="mini" :loading="matrixLoading" @click="loadMatrix(false)">
                <qc-icon name="refresh" :size="12" /> 刷新矩阵
              </el-button>
              <!-- v7.39 (FR-7.39-03): 跳过缓存强制重算 -->
              <el-button size="mini" :loading="matrixLoading" @click="loadMatrix(true)" title="跳过缓存, 重新计算全部标的">
                重算
              </el-button>
            </div>
          </div>
          <!-- v7.16 FR-9: 日历新增口径标注 / 继承态提示 -->
          <div v-if="matrixSource === 'calendar'" class="qc711-note">
            池日期 = {{ calendarDate }}；信号取数 = {{ matrix && matrix.data_sources && matrix.data_sources.join('/') || '实时/模拟' }}（实时行情，非该历史日的信号）。
            <span v-if="calendarInherited">当日沿用上一交易日持仓，无新增股票。</span>
          </div>
          <qc-state-panel v-if="matrixError" type="error" title="矩阵加载失败" :desc="matrixError" @retry="loadMatrix(false)"></qc-state-panel>
          <template v-else-if="matrix">
            <div v-if="!matrix.rows.length" class="qc711-empty timing-matrix-empty">
              <span v-if="matrixSource === 'calendar'">{{ calendarInherited ? '当日沿用上一交易日持仓，无新增股票。' : '该日期无新增股票（或非真实持仓日），请换一个交易日。' }}</span>
              <span v-else>自选股为空 — 在自选股列表添加标的后, 矩阵会自动加载并计算全部择时信号。</span>
              <el-button size="small" type="primary" plain @click="onMatrixEmptyAction">
                {{ matrixSource === 'calendar' ? '刷新矩阵' : '去添加自选股' }}
              </el-button>
            </div>
            <template v-else>
              <div class="qc711-matrix-aggregate" v-if="renderMode === 'signal'">
                <span v-for="st in matrix.strategies" :key="'agg-' + st.id" class="qc711-agg-chip"
                      :title="'该策略在自选股上的共识: ' + aggText(st.id)">
                  {{ st.name }} <b>{{ aggText(st.id) }}</b>
                </span>
              </div>
              <!-- v7.33 FR-6: 效能模式下 chip 直接给"过了几个门禁"，不粉饰 -->
              <div class="qc711-matrix-aggregate" v-else>
                <span v-for="st in matrix.strategies" :key="'eff-' + st.id" class="qc711-agg-chip"
                      :title="effChipTitle(st.id)">
                  {{ st.name }}
                  <b :class="effBySid[st.id] ? S.pnlTone(effBySid[st.id].avg_excess) : ''">{{ effChipText(st.id) }}</b>
                </span>
              </div>
              <div class="qc711-matrix-tools">
                <el-radio-group v-model="matrixSortMode" size="mini">
                  <el-radio-button value="exposure">按平均仓位</el-radio-button>
                  <el-radio-button value="symbol">按代码</el-radio-button>
                </el-radio-group>
                <el-checkbox v-if="renderMode === 'signal'" v-model="matrixOnlySignaled" size="mini">仅看有信号（仓位 > 0）</el-checkbox>
                <span class="qc711-dim">共 {{ matrixRows.length }} / {{ matrix.rows.length }} 只</span>
                <template v-if="renderMode === 'efficacy'">
                  <span class="qc711-dim">已算 {{ effDone }} / {{ effTotal }} 列</span>
                  <el-button size="mini" :loading="effLoading" @click="loadEfficacy(true)">
                    <qc-icon name="refresh" :size="12" /> {{ effLoading ? '计算中' : '重算效能' }}
                  </el-button>
                  <span class="qc711-dim">单列约 15~30 秒（逐格跑真实回测），算完按列就地显示</span>
                  <span v-if="matrix.rows.length > 12" class="qc711-dim">
                    效能只算前 12 只（与后端上限一致），其余行显示「…」
                  </span>
                </template>
              </div>
              <div class="qc711-note" v-if="renderMode === 'efficacy'">
                单元格 = 该策略在该标的上近 12 个月的附加超额（策略收益 − 买入持有，单位 pp）。
                走共用回测引擎：T 日收盘判 → 次日 09:30 开盘成交、含佣金/印花/过户费/滑点/冲击、涨停不可买跌停不可卖。
                判定门槛：超额 ≥ +3pp 且成交 ≥ 4 笔才算「有效」；样本不足半年或 0 笔成交记「未检验」，不记「无效」。
              </div>
              <template v-else>
                <div class="qc711-note">
                  <span class="qc711-legend" aria-label="信号图例">
                    <span class="qc711-legend-chip tone-up">买入 / 加仓</span>
                    <span class="qc711-legend-chip tone-down">卖出 / 减仓</span>
                    <span class="qc711-legend-chip tone-hold">持有</span>
                    <span class="qc711-legend-chip tone-flat">观望</span>
                    <el-tooltip placement="top" effect="dark">
                      <template #content>
                        <div class="text-xs-leading">{{ matrix.legend || '信号只输出仓位系数，不产持仓、不进日历。' }}</div>
                      </template>
                      <button type="button" class="qc711-legend-more">查看口径</button>
                    </el-tooltip>
                  </span>
                </div>
                <div class="text-sm-tertiary">
                  <span v-if="simulatedWarn">⚠ 数据源含模拟数据（真实行情不可用），信号仅供研究参考。</span>
                  <span v-else>Overlay 契约不变：矩阵只承载仓位系数，不产持仓、不进日历。</span>
                </div>
              </template>
              <el-table :data="matrixRows" size="mini" border max-height="520" class="qc711-matrix-table">
                <el-table-column label="标的" width="168" fixed="left">
                  <template #default="p">
                    <!-- v7.27 FR-1: 代码 + 名称同行（nowrap + 名称省略号 + title 全名），避免竖排折行 -->
                    <div class="qc711-sym-cell">
                      <span class="qc711-sym">{{ p.row.symbol }}</span>
                      <span class="qc711-dim qc711-name" v-if="p.row.name" :title="p.row.name">{{ p.row.name }}</span>
                    </div>
                    <div v-if="p.row.error" class="qc711-matrix-err">{{ p.row.error }}</div>
                  </template>
                </el-table-column>
                <el-table-column v-for="st in matrix.strategies" :key="st.id"
                                 :prop="'signals.' + st.id" :label="st.name"
                                 min-width="62" align="center">
                  <!-- v7.19 (T3.4): 表头横排简称 + hover 全名（全称会让 8 列一起换行/撑爆） -->
                  <template #header>
                    <span class="qc711-matrix-th" :title="st.name">{{ shortStrategyName(st.name) }}</span>
                    <div v-if="renderMode === 'efficacy' && effBySid[st.id]" class="qc-timing-eff-badge"
                         :class="S.pnlTone(effBySid[st.id].avg_excess)"
                         :title="effChipTitle(st.id)">
                      {{ effBySid[st.id].avg_excess == null ? '—' : fmtPP(effBySid[st.id].avg_excess) }}
                      <span class="qc711-dim">·{{ effBySid[st.id].effective }}/{{ effBySid[st.id].evaluated }}</span>
                    </div>
                  </template>
                  <template #default="p">
                    <template v-if="renderMode === 'efficacy'">
                      <div class="qc711-cell" :title="effTitle(p.row.symbol, st.id)">
                        <span v-if="!effCell(p.row.symbol, st.id)" class="qc711-dim">…</span>
                        <span v-else-if="!effCell(p.row.symbol, st.id).available" class="qc711-dim">—</span>
                        <span v-else :class="S.pnlTone(effCell(p.row.symbol, st.id).excess_return)">
                          {{ fmtPP(effCell(p.row.symbol, st.id).excess_return) }}
                        </span>
                      </div>
                    </template>
                    <template v-else>
                      <div v-if="p.row.signals && p.row.signals[st.id]" class="qc711-cell"
                           :title="cellTitle(st, p.row.signals[st.id])">
                        <span :class="S.signalClass(p.row.signals[st.id].action, p.row.signals[st.id].tone)">{{ p.row.signals[st.id].display }}</span>
                      </div>
                      <span v-else class="qc711-dim">—</span>
                    </template>
                  </template>
                </el-table-column>
                <el-table-column v-if="renderMode === 'signal'" label="平均仓位" width="76" align="center">
                  <template #default="p">{{ S.pct(p.row.avg_exposure, 0) }}</template>
                </el-table-column>
                <!-- v7.33 FR-5: 效能模式的行汇总 = 该标的被几个策略跑赢 + 平均超额 -->
                <el-table-column v-if="renderMode === 'efficacy'" label="平均超额" width="86" align="center">
                  <template #default="p">
                    <span :class="S.pnlTone(rowAvgExcess(p.row.symbol))">{{ fmtPP(rowAvgExcess(p.row.symbol)) }}</span>
                  </template>
                </el-table-column>
                <el-table-column v-if="renderMode === 'efficacy'" label="跑赢" width="66" align="center">
                  <template #default="p">
                    <span :title="'超额 ≥ +3pp 的策略数 / 已评估策略数'">{{ rowWinCount(p.row.symbol) }}</span>
                  </template>
                </el-table-column>
                <!-- v7.32 FR-11: hold 与 buy 的仓位同为 100%，只看平均仓位会把
                     "3 个策略没信号"显示成"3 个策略满仓" — 故单列看多/无信号 -->
                <el-table-column v-if="renderMode === 'signal'" label="看多" width="66" align="center">
                  <template #default="p">
                    <span :title="'看多策略数 / 策略总数'">{{ p.row.bullish_count == null ? '—' : (p.row.bullish_count + '/' + matrix.strategies.length) }}</span>
                  </template>
                </el-table-column>
                <el-table-column v-if="renderMode === 'signal'" label="无信号" width="70" align="center">
                  <template #default="p">
                    <span class="qc711-dim" :title="'该标的未触发任何信号的策略数（这些策略的仓位系数虽为 100%，但不代表看多）'">{{ p.row.no_signal_count == null ? '—' : p.row.no_signal_count }}</span>
                  </template>
                </el-table-column>
              </el-table>
              <!-- v7.36 (R3 / PAG-05): 矩阵下半部补解读, 不再留空 -->
              <div class="qc711-note qc711-matrix-read">
                解读：单元格为该策略对该标的的仓位系数；红色=买入/加仓，绿色=卖出/减仓，金色=持有，灰色=观望。
                无信号与“满仓”不是一回事，按“看多/无信号”两列交叉看。
              </div>
            </template>
          </template>
          <div v-else class="qc711-empty">正在自动加载自选股矩阵…</div>
        </div>

        <!-- 绩效 + 买卖点 -->
        <template v-if="result">
          <div class="qc711-card">
            <div class="qc711-card-title">研究预览绩效</div>
            <div class="qc711-stats">
              <div class="qc711-stat"><div class="qc711-stat-v" :class="S.pnlTone(perf.total_return)">{{ S.pct(perf.total_return) }}</div><div class="qc711-stat-l">区间收益</div></div>
              <div class="qc711-stat"><div class="qc711-stat-v qc711-tone-down">{{ S.pct(perf.max_drawdown) }}</div><div class="qc711-stat-l">最大回撤</div></div>
              <div class="qc711-stat"><div class="qc711-stat-v">{{ perf.trade_count || 0 }}</div><div class="qc711-stat-l">信号点数</div></div>
              <div class="qc711-stat"><div class="qc711-stat-v">{{ result.point_count || 0 }}</div><div class="qc711-stat-l">买卖点</div></div>
            </div>
            <div class="qc711-note">{{ perf.note || '研究预览口径，最终绩效以共用回测引擎为准。' }}</div>
          </div>

          <div class="qc711-card">
            <div class="qc711-card-title">买卖点序列（最近 {{ Math.min(points.length, 12) }} / 共 {{ points.length }}）</div>
            <el-table v-if="points.length" :data="points.slice(0, 12)" size="small" border>
              <el-table-column prop="date" label="日期" width="110"></el-table-column>
              <el-table-column label="动作" width="80">
                <template #default="p"><span :class="S.signalClass(p.row.action, p.row.tone)">{{ p.row.label || S.actionLabel(p.row.action) }}</span></template>
              </el-table-column>
              <el-table-column label="价格" width="90">
                <template #default="p">{{ S.num(p.row.price, 2) }}</template>
              </el-table-column>
              <el-table-column label="强度" width="80">
                <template #default="p">{{ S.num(p.row.strength, 2) }}</template>
              </el-table-column>
              <el-table-column label="仓位" width="80">
                <template #default="p">{{ S.pct(p.row.exposure) }}</template>
              </el-table-column>
              <el-table-column prop="message" label="说明" show-overflow-tooltip></el-table-column>
            </el-table>
            <div v-else class="qc711-empty">该策略在所选区间内未触发买卖点（形态类信号稀疏属正常）。</div>
          </div>
        </template>

        <!-- 状态时间轴 -->
        <div v-if="timeline.length" class="qc711-card">
          <div class="qc711-card-title">状态时间轴（最近 {{ timeline.length }} 个交易日）</div>
          <div class="qc711-timeline">
            <span v-for="t in timeline" :key="t.date" class="qc711-tl-cell" :class="S.stateTone(t.state)"
                  :title="t.date + ' · ' + S.stateLabel(t.state) + ' · 置信度 ' + S.pct(t.confidence)"></span>
          </div>
          <div class="qc711-note">{{ timeline[0] && timeline[0].date }} → {{ timeline[timeline.length - 1] && timeline[timeline.length - 1].date }}</div>
        </div>
      </div>
    `,
    setup() {
      const symbol = ref(localStorage.getItem('qc711_timing_symbol') || '000001.SH');
      const sid = ref('');
      const strategies = ref([]);
      const evaluating = ref(false);
      const stateLoading = ref(false);
      const error = ref('');
      const result = ref(null);
      const mktState = ref(null);
      const qcState = inject('qcState');

      function onMatrixEmptyAction() {
        if (matrixSource.value === 'watchlist') {
          if (qcState) {
            qcState.currentPage.value = 'ai';
            qcState.currentSubPage.value = 'watchlist';
          }
          return;
        }
        loadMatrix();
      }

      function S_() { return window.__quantModules.v711; }

      const points = computed(() => (result.value && result.value.points) || []);
      const perf = computed(() => (result.value && result.value.performance) || {});
      const timeline = computed(() => (mktState.value && mktState.value.timeline) || []);
      const sourceText = computed(() => {
        const map = { realtime: '真实行情', simulated: '模拟数据（真实行情不可用）', payload: '请求内 K 线' };
        const s = result.value && result.value.data_source;
        return map[s] || s || '—';
      });

      // v7.16 FR-5: 时间戳展示 (北京时间)
      const signalAsOf = computed(() => {
        const a = result.value && result.value.as_of;
        return a ? ('信号截至 ' + a + (result.value.use_prev_day_signal ? '（基于上一交易日）' : '（截至当日收盘，次日开盘执行）')) : '—';
      });
      const signalGeneratedAt = computed(() => {
        const g = result.value && result.value.generated_at;
        if (!g) return '—';
        const d = new Date(g);
        return isNaN(d.getTime()) ? String(g) : d.toLocaleString('zh-CN', { hour12: false });
      });

      async function loadStrategies() {
        try {
          const j = await S_().api('/api/timing/strategies');
          strategies.value = (j && j.strategies) || [];
          if (!sid.value && strategies.value.length) sid.value = strategies.value[0].id;
        } catch (e) {
          error.value = S_().errText(e);
        }
      }

      async function runEvaluate() {
        if (!sid.value) { ElementPlus.ElMessage.warning('请先选择择时策略'); return; }
        evaluating.value = true;
        error.value = '';
        try {
          localStorage.setItem('qc711_timing_symbol', symbol.value || '');
          result.value = await S_().post('/api/timing/evaluate', { sid: sid.value, symbol: symbol.value });
        } catch (e) {
          error.value = S_().errText(e);
          result.value = null;
        } finally {
          evaluating.value = false;
        }
      }

      async function loadState() {
        stateLoading.value = true;
        try {
          mktState.value = await S_().post('/api/timing/state', { symbol: symbol.value });
        } catch (e) {
          ElementPlus.ElMessage.error(S_().errText(e));
        } finally {
          stateLoading.value = false;
        }
      }

      // ── v7.13: 自选股择时矩阵 ──────────────────────────────
      // v7.21: 单元格统一为「动作·强度档」单标签(后端下发 display)。
      const matrixSortMode = ref('exposure');   // exposure | symbol
      const matrixOnlySignaled = ref(false);
      const matrix = ref(null);
      const matrixLoading = ref(false);
      const matrixError = ref('');
      // v7.16 FR-9: 数据源 tab — watchlist(自选股) / calendar(日历新增)
      const matrixSource = ref('watchlist');

      // ── v7.33 FR-5/FR-6: 近12个月效能（走共用回测引擎，不是前端估算） ──
      const renderMode = ref('signal');          // signal | efficacy
      const efficacy = ref({});                  // { symbol: { sid: cell } }
      const effBySid = ref({});                  // { sid: {avg_excess, effective, ...} }
      const effLoading = ref(false);
      const effDone = ref(0);
      const effTotal = ref(0);

      function effCell(symbol, sid) {
        const row = efficacy.value[symbol];
        return (row && row[sid]) || null;
      }
      // 超额单位是 pp（百分点），保留 1 位就够；0.05pp 的差别没有决策意义
      function fmtPP(v) {
        const n = Number(v);
        if (v === null || v === undefined || !isFinite(n)) return '—';
        return (n > 0 ? '+' : '') + n.toFixed(1);
      }
      function effTitle(symbol, sid) {
        const c = effCell(symbol, sid);
        if (!c) return '尚未计算（点上方「重算效能」，按列渐进出数）';
        if (!c.available) return '不可评估：' + (c.reason || '—');
        return [
          c.name ? (c.name + ' ' + symbol) : symbol,
          '区间 ' + c.start + ' ~ ' + c.end + '（' + (c.days || 0) + ' 个交易日）',
          '策略收益 ' + fmtPP(c.total_return) + '%',
          '买入持有 ' + fmtPP(c.buy_hold_return) + '%',
          '附加超额 ' + fmtPP(c.excess_return) + 'pp',
          '成交 ' + (c.trade_count || 0) + ' 笔 · 最大回撤 ' + fmtPP(c.max_drawdown) + '%',
          '判定：' + ({ effective: '有效', neutral: '噪声带内', ineffective: '无效', insufficient: '未检验' }[c.verdict] || c.verdict) + '（' + (c.reason || '') + '）'
        ].join('\n');
      }
      function effChipText(sid) {
        const b = effBySid.value[sid];
        if (!b) return '排队中';
        if (b.avg_excess == null) return '无可用样本';
        return fmtPP(b.avg_excess) + 'pp · 有效 ' + b.effective + '/' + b.evaluated;
      }
      function effChipTitle(sid) {
        const b = effBySid.value[sid];
        if (!b) return '尚未计算';
        return [
          '池均附加超额 ' + fmtPP(b.avg_excess) + 'pp（' + b.evaluated + ' 只可评估）',
          '过门禁 ' + b.effective + ' 只 · 噪声带 ' + b.neutral + ' 只 · 无效 ' + b.ineffective + ' 只 · 未检验 ' + b.insufficient + ' 只',
          '平均成交 ' + (b.avg_trades == null ? '—' : b.avg_trades) + ' 笔',
          '门槛：超额 ≥ +3pp 且成交 ≥ 4 笔'
        ].join('\n');
      }
      function _rowCells(symbol) {
        const row = efficacy.value[symbol] || {};
        return Object.keys(row).map(k => row[k]).filter(c => c && c.available && c.excess_return != null);
      }
      function rowAvgExcess(symbol) {
        const cs = _rowCells(symbol);
        if (!cs.length) return null;
        return cs.reduce((a, c) => a + Number(c.excess_return), 0) / cs.length;
      }
      function rowWinCount(symbol) {
        const cs = _rowCells(symbol);
        if (!cs.length) return '—';
        return cs.filter(c => c.verdict === 'effective').length + '/' + cs.length;
      }

      // 按策略逐列请求：单列 12 标的约 15~30 秒，一次全要会超时
      async function loadEfficacy(force) {
        const m = matrix.value;
        const SYM_CAP = 12;   // 与后端 _EFFICACY_MAX_SYMBOLS 一致
        const syms = ((m && m.rows) || []).map(r => r.symbol).filter(Boolean).slice(0, SYM_CAP);
        const sids = ((m && m.strategies) || []).map(x => x.id);
        if (!syms.length || !sids.length) return;
        if (effLoading.value) return;
        if (!force && effTotal.value && effDone.value === effTotal.value) return;
        effLoading.value = true;
        effDone.value = 0;
        effTotal.value = sids.length;
        const acc = {};
        Object.keys(efficacy.value).forEach(k => { acc[k] = Object.assign({}, efficacy.value[k]); });
        const by = {};
        for (const sid of sids) {
          try {
            const j = await S_().post('/api/timing/efficacy', {
              symbols: syms, sids: [sid], months: 12, cost_profile: 'standard',
            });
            (j.cells || []).forEach(c => {
              acc[c.symbol] = acc[c.symbol] || {};
              acc[c.symbol][c.sid] = c;
            });
            if (j.by_sid && j.by_sid[sid]) by[sid] = j.by_sid[sid];
            effBySid.value = Object.assign({}, by);
          } catch (e) {
            // 单列失败不阻塞其余列，也不静默：记到 by 里显示"失败"
            by[sid] = { avg_excess: null, effective: 0, ineffective: 0, neutral: 0,
                        insufficient: 0, evaluated: 0, avg_trades: null };
            effBySid.value = Object.assign({}, by);
            ElementPlus.ElMessage.warning('效能列 ' + sid + ' 计算失败：' + S_().errText(e));
          }
          effDone.value += 1;
          efficacy.value = Object.assign({}, acc);
          if (effDone.value === effTotal.value) {
            efficacy.value = acc;
          }
        }
        effLoading.value = false;
      }

      watch(renderMode, function (v) {
        if (v === 'efficacy') loadEfficacy(false);
      });

      // 策略简称：去括号/后缀, 4 字封顶, 全名走 title
      function shortStrategyName(name) {
        // 直接 slice(0,4) 会切出「布林带择」「顺势宝(」这种半截词, 更难读。
        var raw = String(name || '').trim();
        var n = raw.replace(/[（(].*$/, '').replace(/(择时|信号|策略|选股|模型|系统)$/g, '').trim();
        if (!n) n = raw;
        n = n.replace(/plus$/i, '+');
        return n.length > 4 ? n.slice(0, 4) : n;
      }
      const matrixRows = computed(function () {
        var m = matrix.value;
        if (!m || !m.rows) return [];
        var rows = m.rows.slice();
        if (matrixOnlySignaled.value) {
          rows = rows.filter(function (r) {
            var sig = r.signals || {};
            return Object.keys(sig).some(function (k) { return sig[k] && sig[k].exposure > 0; });
          });
        }
        if (renderMode.value === 'efficacy') {
          rows.sort(function (a, b) {
            var ae = rowAvgExcess(a.symbol), be = rowAvgExcess(b.symbol);
            if (ae === null) return 1;
            if (be === null) return -1;
            return be - ae;
          });
        } else if (matrixSortMode.value === 'symbol') {
          rows.sort(function (a, b) { return String(a.symbol) < String(b.symbol) ? -1 : 1; });
        } else {
          rows.sort(function (a, b) {
            var ae = Number(a.avg_exposure) || 0;
            var be = Number(b.avg_exposure) || 0;
            if (be !== ae) return be - ae;                       // 平均仓位倒序
            var ac = Number(a.hold_count) || 0;
            var bc = Number(b.hold_count) || 0;
            return bc - ac;                                      // 同等仓位下"更多策略持有"优先
          });
        }
        return rows;
      });
      const calendarDate = ref(localToday());
      const calendarInherited = ref(false);
      function localToday() {
        const d = new Date();
        return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
      }

      const simulatedWarn = computed(() => {
        const srcs = (matrix.value && matrix.value.data_sources) || [];
        return srcs.indexOf('simulated') !== -1;
      });

      // 策略共识摘要: 平均仓位 + top2 动作计数
      function aggText(sid) {
        const agg = matrix.value && matrix.value.aggregate && matrix.value.aggregate[sid];
        if (!agg || agg.avg_exposure === null || agg.avg_exposure === undefined) return '—';
        const counts = agg.action_counts || {};
        const labels = agg.action_labels || {};
        const parts = Object.keys(counts)
          .sort((a, b) => counts[b] - counts[a])
          .slice(0, 2)
          .map(a => (labels[a] || S_().actionLabel(a)) + '×' + counts[a]);
        const extra = [];
        if (agg.bullish_pct != null) extra.push('看多 ' + Math.round(agg.bullish_pct * 100) + '%');
        if (agg.no_signal_count) extra.push('无信号 ' + agg.no_signal_count);
        const base = parts.length ? parts.join('/') : '—';
        return extra.length ? base + ' · ' + extra.join(' · ') : base;
      }
      // v7.21: tooltip 复用后端下发的统一 display
      function cellTitle(st, cell) {
        const label = cell.display || S_().actionLabel(cell.action);
        const exp = cell.exposure_note || ('仓位 ' + S_.pct(cell.exposure, 0));
        const msg = cell.message ? ' · ' + cell.message : '';
        return st.name + ' · ' + label + ' · ' + exp + msg;
      }

      async function loadMatrix(force) {
        const forceRefresh = force === true;
        matrixLoading.value = true;
        matrixError.value = '';
        calendarInherited.value = false;
        // 换池子必须清效能：旧标的的效能留在表上就是错位数据
        efficacy.value = {};
        effBySid.value = {};
        effDone.value = 0;
        effTotal.value = 0;
        try {
          if (matrixSource.value === 'calendar') {
            // v7.16 FR-9: 先取日历新增股票, 再传 symbols 给矩阵 (后端零改动)
            const day = await S_().api('/api/view/day/' + encodeURIComponent(calendarDate.value) + '?status=new');
            calendarInherited.value = !!(day && day.data_inherited);
            const codes = calendarInherited.value ? [] : ((day && day.stocks) || [])
              .map(s => s.code || s.stock).filter(Boolean);
            const empty = { rows: [], strategies: [], aggregate: {}, evaluated_count: 0,
                            symbol_count: 0, data_sources: [], poolDate: calendarDate.value };
            if (!codes.length) {
              matrix.value = empty;
              return;
            }
            const m = await S_().post('/api/timing/matrix', { symbols: codes, force_refresh: forceRefresh });
            m.poolDate = calendarDate.value;
            matrix.value = m;
          } else {
            // 不传 symbols: 后端自动读当前用户自选股
            const m = await S_().post('/api/timing/matrix', { force_refresh: forceRefresh });
            m.poolDate = null;
            matrix.value = m;
          }
        } catch (e) {
          matrixError.value = S_().errText(e);
          matrix.value = null;
        } finally {
          matrixLoading.value = false;
        }
      }

      // v7.39 (FR-7.39-03): 缓存状态文案 — 命中显示「缓存于 X 分钟前」, 未命中显示「实时计算」
      const matrixCacheText = computed(() => {
        const m = matrix.value;
        if (!m) return '';
        if (!m.cached) return m.ttl_hours > 0 ? '实时计算' : '';
        const ts = m.cached_at ? new Date(m.cached_at).getTime() : 0;
        if (!ts || isNaN(ts)) return '缓存命中';
        const mins = Math.max(0, Math.round((Date.now() - ts) / 60000));
        if (mins < 1) return '缓存于刚刚';
        if (mins < 60) return '缓存于 ' + mins + ' 分钟前';
        return '缓存于 ' + Math.round(mins / 60) + ' 小时前';
      });

      onMounted(async () => {
        await loadStrategies();
        loadMatrix();  // 自动加载: 进雷达即出矩阵
      });

      return {
        // v7.19 (T3.4): 矩阵重排
        matrixSortMode, matrixOnlySignaled, matrixRows, shortStrategyName,
        S: window.__quantModules.v711,
        symbol, sid, strategies, evaluating, stateLoading, error, result, mktState,
        points, perf, timeline, sourceText,
        loadStrategies, runEvaluate, loadState,
        matrix, matrixLoading, matrixError, simulatedWarn, aggText, cellTitle, loadMatrix,
        matrixCacheText,
        matrixSource, calendarDate, calendarInherited, onMatrixEmptyAction,
        renderMode, efficacy, effBySid, effLoading, effDone, effTotal,
        effCell, effTitle, effChipText, effChipTitle, fmtPP,
        rowAvgExcess, rowWinCount, loadEfficacy,
        signalAsOf, signalGeneratedAt,
      };
    },
  };
})();
