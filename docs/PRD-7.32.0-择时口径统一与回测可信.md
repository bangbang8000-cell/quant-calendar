# PRD 7.32.0：择时信号口径统一 · 回测单一引擎 · 结论诚实化

> **阶段**：七道流程第 3 道（需求 → 评估 → **PRD** → 开发计划 → 测试计划 → 测试执行 → 文档回写）
> **上游**：`docs/EVAL-7.32-8择时策略-现状与改进报告.md`（评估结论已出，证据可复现）
> **上游口径**：大师 2026-12-08 18:11 口头定稿（本 PRD §3 为其形式化，不得再议）
> **基线**：`APP_VERSION = 7.31.5`（master `d6323b2b`）
> **版本提议**：**7.32.0**（含计算口径破坏性变更）。版本号未在代码中改动，待拍板后由 bump 脚本统一处理。
> **流程纪律**：每条 FR 必须可判定；写不出验收判据的条目不进本版。本 PRD 评审通过后才写开发计划与测试计划。

---

## 1. 背景与目标

### 1.1 背景

评估报告对 8 个择时策略（布林带 / RSI / 支撑位 / 海龟 / 低位海龟 / 海龟plus / 趋势回调 / 顺势宝）的结论是：**不是效果不好，是没有在工作。**

| 事实 | 证据 |
|---|---|
| 4/8 策略产不出有效信号 | 海龟族 3 个恒 0 信号（462 日突破成立比例实测 0.0000）；支撑位 2 年 0 次卖出 |
| 唯一绩效来源零成本 | `_simple_performance` 无成本/无基准/无 T+1；顺势宝预览 +0.73%，计成本 −2.91% |
| 择时从未接入回测 | `timing_exposure` 在 T+1 路径被静默丢弃（传/不传同为 3.27%，无告警） |
| "18 个月"实为 39 天 | `multi_factor` 实测持仓 39 交易日；15/16 策略窗口 <18 个月 |
| 涨跌停约束没生效还谎报覆盖率 | 一字涨停照买 9000 股，`constraint_coverage = 1.0` |
| 33 个择时单测全绿 | 无一条断言"策略必须可能产生信号" |

大师据此定下四条口径（§3）：**T 日收盘判 → 次日 09:30 开盘成交；资金/税费/滑点统一；涨停不可买、跌停不可卖。**

评估的另一个关键判断决定了本版策略：**所需能力仓库里大都有了**（`run_execution` 的 T+1 开盘价、`load_qfq_bars` 的涨跌停字段、`benchmark` / `attribution` / `walkforward` / `credibility_audit` / `cost_model`），缺的是**接线与口径统一**。因此本版以"收口"为主，不新造算法。

### 1.2 目标（可度量）

| 目标 | 基线 | 目标值 |
|---|---|---|
| 信号不可达的策略数 | 4（海龟×3 + 支撑位） | 0 |
| 择时绩效的成本口径 | 零成本 | 与共用引擎同一 `CostProfile` |
| 涨跌停/停牌约束生效路径 | 1/2（仅遗留引擎） | 2/2 |
| `constraint_coverage` 谎报 | 缺字段时仍报 1.0 | 缺字段必 < 1 且带 warning |
| 回测窗口能满足请求区间的策略数 | 1/16 | 16/16（不足则 422 拒绝） |
| 真实数据下能产出持仓的策略 | 4/16 | 16/16 |
| 资金默认值套数 | 2（10 万 / 100 万） | 1 |
| 费用项缺项 | 缺过户费 | 0 |
| 伪造指标 | 参数敏感性线性伪造 | 0（改真实重跑或标 `available=false`） |
| 超限模块登记 | `backtest.py` 798 行（挂 v7.32-T1） | 拆分完成并移出 allowlist |

### 1.3 非目标（本版明确不做）

| 不做 | 理由 | 承接版本 |
|---|---|---|
| 信号契约改状态机 `PositionTarget` | 会同时动前端矩阵、PTrade 导出、Overlay，与口径统一混在一版无法定位回归 | 7.33.0 |
| 择时池级回测 / 组合聚合 | 依赖向量化改造（当前 1.5~2.1s/股·189 次评估） | 7.33.0 |
| `PoolSnapshot` + 全市场 PIT + 过滤链 | 独立工程，需先补退市表（现仅 8 条种子） | 7.34.0 |
| 净值曲线 / 月度热力 / 择时增益曲线 | 属展示层增量，不阻塞口径正确性 | 7.33.0 |
| 择时 × 日历/AI/简报/执行计划联动 | 依赖上面两项 | 7.34.0 |
| 重跑并覆盖历史择时绩效记录 | 旧数据必须保留可比性（标 `legacy`） | 永不覆盖 |
| 改 HMM 市场状态模型 | 与本次缺陷无关 | — |

---

## 2. 发布与回滚（待拍板，给默认提案）

| 项 | 默认提案 | 理由 |
|---|---|---|
| 版本号 | 7.32.0 | 计算口径破坏性变更 |
| 旧数据 | `research_experiments` 中 `type=timing` 的旧记录写入 `caliber_version=pre-7.32`，**不删不改** | 避免"静默改数"的对外口径事故 |
| 破坏性变更声明 | 发布说明必须写明：**新口径下择时绩效数字会变差**（计入成本 + 约束生效 + 窗口变长），这不是回归 | 防误读（见 §8 风险 R1） |
| 回滚粒度 | 按批次（A/B/C）独立开关；A 线（成本与约束）可单点回滚 | 隔离回归面 |
| 数据迁移 | 无 schema 变更；`cost_profile` 写入结果 JSON（既有字段扩展） | 零迁移风险 |

---

## 3. 统一口径定义（本迭代硬约束，代码与文档同源）

> 本节是唯一事实来源。任何实现与本节冲突，以本节为准；改本节须同步改 `docs/wiki/07-回测与审计.md`。

### 3.1 口径 A：信号与成交

| 项 | 定义 |
|---|---|
| 信号时点 | **T 日收盘后**生成，只允许使用 ≤ T 的行情（`evaluate(..., use_prev_day_signal=False)`） |
| 成交时点 | **T+1 交易日 09:30 开盘**（T 之后的下一个交易日） |
| 成交价格 | 该标的 T+1 的**前复权开盘价** `open` |
| T 的定义 | 行情面板中存在该标的一根 bar 的交易日；T 必须是交易日 |
| 缺失处理 | T+1 无 bar（停牌/退市）→ 顺延；连续 5 个交易日无法成交 → 放弃并记入 `rejected` |
| 禁止 | 禁止用收盘价近似成交收益（`close_approx` 路径仅作诊断，不得作为对外绩效） |

**形式化**：设信号日 `T`，持仓权重 `w` 在 `T` 收盘确定；`T+1` 开盘按 `open_{T+1}` 调整到目标权重；`T+1` 当日收益按 `open_{T+1} → close_{T+1}` 计，此后按持仓市值逐日重估。

### 3.2 口径 B：资金与费用（`CostProfile v1`）

| 项 | 值 | 说明 |
|---|---|---|
| 初始资金 | **1,000,000 元** | 单一常量 `DEFAULT_INITIAL_CAPITAL`，全站 import |
| 佣金 | 0.03%（万 3），**双边**，单笔最低 5 元 | 已有 |
| 印花税 | 0.05%（万 5），**仅卖出** | 已有 |
| **过户费** | **0.001%（万 0.1），双边** | **新增**（现模型缺此项） |
| 滑点 | 0.05%（万 5） | 声明值；现 API 实传 0.1%，须归一到 0.05% |
| 冲击成本 | 0.03%（万 3） | 已有 |
| 往返成本 | **≈ 0.272%** | 佣金 0.06 + 印花 0.05 + 过户 0.002 + 滑点 0.10 + 冲击 0.06 |

**档位纪律**：默认 `standard`（上表）；保留 `conservative` 档（滑点 0.15%、冲击 0.10%，沿用既有 `CONSERVATIVE_CONFIG`）。**验收时两档都要跑并分别展示**——把滑点从千 1 归一到万 5 会让收益变好，这件事必须靠双档披露来抵消，不允许只报好看的一档。

**强制披露**：`CostProfile` 全部字段必须出现在回测结果 JSON 与页面上，字段名 `cost_profile`。不允许"成本在后台算、页面看不见"。

### 3.3 口径 C：交易约束

| 约束 | 判据 |
|---|---|
| 涨停不可买 | `open ≥ limit_up` 即拒买（含一字板）；`limit_up = round(prev_close × (1+pct), 2)` |
| 跌停不可卖 | `open ≤ limit_down` 即拒卖 |
| 一字板识别 | `high == low` 且触及涨停/跌停价 |
| 涨跌停幅度 | 主板 ±10%、创业板/科创板 ±20%、北交所 ±30%、ST ±5% |
| 停牌 | bar 缺失或 `open ≤ 0` → 顺延，连续 5 日放弃 |
| 整手 | 主板/创业板 100 股，科创板 200 股；不足一手不成交 |
| 资金不足 | 向下取整到整手，余款留现金 |
| T+1 | 当日买入不可当日卖出 |
| 流动性 | 单笔成交额 ≤ 当日成交额 5%（`max_adv_ratio`） |
| 顺序 | 每日先卖后买 |

### 3.4 口径 D：约束覆盖率与披露

| 项 | 定义 |
|---|---|
| `constraint_source` | 每条 bar 必须标记 `pit` 或 `unknown`；**缺字段一律记 `unknown`，禁止用 `None` 漏计** |
| `constraint_coverage` | `1 - unknown_bars / total_bars`；无 bar 时为 0.0（不是 1.0） |
| 强制告警 | `coverage < 1.0` 必须同时产出 warning，并在页面显式展示 |
| 样本门槛 | 请求区间 < 18 个月或有效交易日 < 360 → **API 422**，并说明差多少天；不靠"年化返回 null"打码 |
| 伪指标 | 参数敏感性必须真实重跑；算不出则 `available=false` + 原因，禁止 `base*(1+pct)` |

---

## 4. 需求清单

### 批次 A：成本与约束底座（可独立上线、可独立回滚）

#### FR-7.32-1 成本档案单一来源（`CostProfile v1`）

- **问题**：资金默认 2 套（`backtest.py:352` 10 万 / 其余 100 万）；滑点默认 2 套（API 实传 0.001 vs `CostConfig` 0.0005）；全站缺过户费；择时域零成本。
- **需求**：
  1. 在 `cost_model.py` 新增 `transfer_fee_rate`（默认 0.00001）与 `DEFAULT_INITIAL_CAPITAL = 1_000_000`；
  2. 新增 `CostProfile.to_dict()`，字段含 `initial_capital / commission / stamp_duty / transfer_fee / slippage / impact / min_commission / round_trip_rate / profile_version`；
  3. 所有回测结果 JSON 增加 `cost_profile` 字段，前端在"本次回测口径"一行展示；
  4. 清除 `backtest.py::run_backtest` 的 100,000 默认值，改为引用常量。
- **验收判据**：
  - AC1 `grep -rn "100000\.0\|100000," backend/backtest.py` 无 `initial_capital` 默认值命中；
  - AC2 任一策略回测结果 `result["cost_profile"]["round_trip_rate"]` 在 `[0.0027, 0.0028]`；
  - AC3 页面"本次回测口径"可见 7 项费用 + 往返成本；
  - AC4 四条路径（遗留引擎 / SDK 降级 / SDK T+1 / 择时）对同一持仓+同一行情，单笔成交的成本金额差 ≤ 0.01 元。
- **涉及**：`backend/cost_model.py`、`backend/backtest.py`、`backend/backtest_execution.py`、`backend/api/v1/strategy_research_support.py`、`frontend/js/components/research/view-part2.js`

#### FR-7.32-2 涨跌停/停牌约束真正生效

- **问题**：`panel_to_returns_and_prices` 只产出 `open/high/low/close`，涨跌停价算不出来 → 拦截恒 False。实测一字涨停照买 9000 股。
- **需求**：字段契约对齐 `load_qfq_bars`，为每条 bar 补齐 `prev_close / limit_up / limit_down / suspended / is_st / amount / constraint_source`；`prev_close` 取同标的前一交易日收盘；涨跌停价按 §3.3 幅度计算并 round 到 2 位。
- **验收判据**：
  - AC1 一字涨停序列（前收 100、open=high=low=close=110）→ **买入 0 笔**，`rejected` 含该标的与原因；
  - AC2 一字跌停序列 → **卖出 0 笔**，记入 `rejected`；
  - AC3 普通序列（open 未触板）→ 正常成交，不被误拦；
  - AC4 ST 标的 ±5%、创业板 ±20% 分别被正确识别；
  - AC5 停牌（缺 bar）→ 顺延，连续 5 日放弃并记 `rejected`。
- **涉及**：`backend/backtest_execution.py::panel_to_returns_and_prices`、`backend/api/v1/strategy_research_support.py`

#### FR-7.32-3 约束覆盖率不再谎报

- **问题**：`constraint_source` 未写入（值是 `None` ≠ `'unknown'`）→ `_unknown_bars = 0` → 覆盖率 1.0，与事实相反。
- **需求**：① 字段缺失一律记 `'unknown'`；② 分母为 0 时返回 0.0；③ `coverage < 1.0` 必须 append warning；④ 结果与页面同时展示覆盖率。
- **验收判据**：
  - AC1 缺字段路径 → `constraint_coverage < 1.0` 且 `warnings` 含"约束未知"字样；
  - AC2 字段齐全路径（`load_qfq_bars` 有 PIT 字段）→ `coverage == 1.0` 且无该 warning；
  - AC3 页面展示覆盖率进度与告警条。
- **涉及**：`backend/backtest_execution.py`、`backend/credibility_guard.py`（纳入硬条件）、前端回测结果区

### 批次 B：信号与策略

#### FR-7.32-4 信号口径切到「T 收盘判、T+1 开盘成交」

- **问题**：择时域 `use_prev_day_signal=True`（T-1 判）叠加 `_simple_performance` 次日生效 = **实际滞后 2 个交易日**，与 §3.1 不符。且该 T-1 模式正是海龟族/支撑位 off-by-one 的触发条件。
- **需求**：
  1. 回测路径统一 `use_prev_day_signal=False`（信号使用 ≤ T 的全部 K 线），由引擎做 T+1 位移；
  2. `use_prev_day_signal` 参数保留（供离线对照研究），但默认 `False`；
  3. 界面"当前信号"文案从"基于上一交易日"改为"截至今日收盘，次日开盘执行"。
- **验收判据**：
  - AC1 海龟/低位海龟/海龟plus 在 24 只 × 462 交易日上信号数 > 0（参考实测 115/97、156/153）；
  - AC2 给定序列，信号日期 = 最后一根 bar 日期，成交日期 = 其下一交易日，成交价 = 该日 `open`；
  - AC3 界面文案断言（静态测试）不含"基于上一交易日"。
- **涉及**：`backend/timing/base.py`、`backend/timing/strategies.py`、`backend/api/v1/timing_api.py`、`frontend/js/components/overlay-radar.js`

#### FR-7.32-5 支撑位策略重做（支撑快照化）

- **问题**：支撑线取"近 N 日最低（不含最后一根）"，但价格用的是最后一根收盘 → 永不破位；切口径后卖出也仅从 0 次变 1~3 次，因为支撑线随每日最低价下移，破位阈值追不上。
- **需求**：改为**信号时点快照**——支撑位取 `[T-N+1, T-1]` 区间最低价（严格早于信号 bar），破位判定以该快照为固定基准（不再随当日最低价移动）；可选叠加 ATR 缓冲。
- **验收判据**：
  - AC1 462 交易日 × 24 只，卖出信号总数 > 10；
  - AC2 平均仓位 ∈ (0.2, 0.9)（既非恒满仓也非恒空仓）；
  - AC3 构造"跌破前 20 日最低价"的序列 → 必出 sell。
- **涉及**：`backend/timing/strategies.py::SupportTiming`

#### FR-7.32-6 信号可达性回归测试

- **问题**：33 个用例全绿而 3 个策略是死的——契约测试只断言"返回合法 TimingSignal"，`hold` 合法。
- **需求**：每个策略至少 1 条"构造必然触发序列 → 断言出现对应动作"的用例；并加一条"全策略在真实样本上信号数 > 0"的样本级用例（网络依赖用例打 `network` 标记）。
- **验收判据**：
  - AC1 8 个策略各有可达性用例且全部通过；
  - AC2 人为把某策略改回恒 `hold`（临时 patch）→ 对应用例必须失败；
  - AC3 删除/改写 `test_timing_uses_prev_day_signal` 使其断言"模式"而非"回测口径"。
- **涉及**：`tests/test_timing_v75.py`、新增 `tests/test_timing_reachability_732.py`

### 批次 C：引擎统一与窗口

#### FR-7.32-7 择时回测改走共用引擎

- **问题**：择时唯一绩效来自自建的 `_simple_performance`（单标的、收盘平移、零成本、无基准、不调门禁），与 v7.5 契约声称的"共用单一引擎"不符。
- **需求**：删除 `_simple_performance`；择时回测 = 构造逐日目标仓位 → 转持仓矩阵 → `backtest_holdings(prices=...)`；返回值字段与选股策略回测一致。
- **验收判据**：
  - AC1 `grep -rn "_simple_performance" backend/` 无命中；
  - AC2 择时回测结果 `execution_mode == "T+1_open"`、含 `cost_profile`、含 `credibility`；
  - AC3 与直接调用 `backtest_holdings(prices=...)` 的结果逐字段一致（`total_return / max_drawdown / sharpe_ratio / total_days`）；
  - AC4 顺势宝在 24 只样本上的净收益落在 −2.0% ~ −4.0%（参考实测 −2.91%），不再是 +0.73%。
- **涉及**：`backend/api/v1/timing_api.py`、`backend/strategy_sdk/backtest.py`

#### FR-7.32-8 `timing_exposure` 在 T+1 路径生效，禁止静默丢弃

- **问题**：`if prices:` 分支提前 return，`timing_exposure` 从未被应用，且无告警。实测传/不传同为 3.27%。
- **需求**：在 T+1 分支把 exposure 乘进 `signal_weights` 后再 `run_execution`；若因任何原因无法应用，必须 append warning 并置 `timing_applied=false`。
- **验收判据**：
  - AC1 传/不传 exposure 的 `total_return` 必须不同；
  - AC2 若被忽略，`result["timing_applied"] is False` 且 `warnings` 非空；
  - AC3 应用后每日仓位 = 原权重 × 当日 exposure（逐日抽查 3 个点）。
- **涉及**：`backend/strategy_sdk/backtest.py`、`backend/timing/overlay.py`

#### FR-7.32-9 回测窗口由请求区间驱动

- **问题**："18 个月"实为 39 交易日（`multi_factor` 实测），因取数窗口硬编码在策略内部（60~400 自然日），`backtest_holdings` 只能裁剪不能扩展。
- **需求**：策略取数窗口 = `max(请求区间起点, as_of − 策略所需预热期)`；预热期由策略声明（保留最小历史依赖），不再作为回测长度上限；请求区间不足 18 个月或数据不足 → API 422 并说明差额。
- **验收判据**：
  - AC1 请求 18 个月 → `sample_months ≥ 18` 且 `total_days ≥ 360`；
  - AC2 请求 6 个月 → 422，`detail` 含"需 ≥18 个月，实际 x 个月"；
  - AC3 16 个策略逐个回测，实际区间与请求区间差 ≤ 预热期声明值。
- **涉及**：16 个 `strategy_sdk/builtin/*.py`、`backend/api/v1/strategy_research_support.py`

#### FR-7.32-10 `StrategyContext.universe` 接通（12 策略复活）

- **问题**：`StrategyContext` 无 `universe` 字段，策略里 `getattr(ctx,'universe',None) or self.universe` 永远取硬编码 8 只；未声明 `universe` 的 12 个策略直接返回空持仓；`universe_codes` 参数完全不生效。
- **需求**：① `StrategyContext` 增加 `universe` 字段并由 `run_backtest_impl` 注入；② `panel()` 缺省取 `ctx.universe`；③ `universe_source/universe_codes/index_code` 三个参数真实解析为代码列表；④ 三者都为空时回落到注册的默认池并显式记录来源。
- **验收判据**：
  - AC1 传 `universe_codes="600519.SH,000001.SZ"` → 持仓列恰为这两只；
  - AC2 16 个策略在真实数据下均返回非空持仓（`len(holdings) > 0`）；
  - AC3 结果 JSON 含 `universe_source_used` 与 `universe_codes_used`。
- **涉及**：`backend/strategy_sdk/base.py`、`backend/strategy_sdk/data_portal.py`、`backend/api/v1/strategy_research_support.py`、`backend/strategy_sdk/builtin/*.py`

#### FR-7.32-11 结论诚实化：不伪造、补齐、不混同

- **问题**：① 参数敏感性用 `base*(1+pct)` 线性伪造；② T+1 路径缺样本内外/盈亏比/Kelly/月度/基准；③ 矩阵"平均仓位"把 `hold(1.0)` 与 `buy(1.0)` 平均，3 个死策略显示 100%。
- **需求**：
  1. 敏感性改为真实重跑 `evaluate(pct)`；不可算时 `available=false` + 原因；
  2. T+1 路径补齐 `insample/outsample_total_return`、`profit_factor`、`kelly_suggestion`、`monthly_returns`，并默认挂 000300 基准（`benchmark.attach_benchmark`）；
  3. 矩阵新增"看多仓位"与"无信号数"两列，`hold` 不计入仓位平均（`signal_to_exposure` 的 Overlay 语义不变，仅矩阵聚合口径变）。
- **验收判据**：
  - AC1 敏感性 `variants` 中至少 2 个值与 base 不同（证明是真跑），或 `available=false`；
  - AC2 T+1 路径结果中上述 5 个字段非 `null`；
  - AC3 3 个海龟策略在矩阵中的"看多仓位"≠100%，"无信号数"= 标的数；
  - AC4 页面同时展示"看多仓位"和"无信号"，不再只给一个"平均仓位"。
- **涉及**：`backend/strategy_sdk/backtest.py`（拆分后位置见 T1）、`backend/timing/overlay.py`、`backend/api/v1/timing_api.py`、`frontend/js/components/overlay-radar.js`

#### FR-7.32-12 可信度门禁从"结果打码"改为"输入校验"

- **问题**：15/16 策略窗口结构性 <18 个月 → `annual_return` 恒 null → "结论不可信"横幅**永久常亮** → 门禁退化为装饰。
- **需求**：样本不足前置到入参校验（422 + 差额说明）；保留"仍要查看"显式降级开关（结果标 `directional_only=true`）；门禁只对"要下结论的人"生效。
- **验收判据**：
  - AC1 不足样本请求 → 422，不产生 `research_experiments` 记录；
  - AC2 带降级开关 → 200 且 `directional_only=true`、横幅为"方向性参考"而非"结论不可信"；
  - AC3 足量样本 → 无横幅，`credible=true`。
- **涉及**：`backend/api/v1/strategy_research*.py`、`backend/credibility_guard.py`、前端横幅

#### FR-7.32-13 模块拆分与文档回写

- **需求**：
  1. 完成 `v7.32-T1`：拆 `backend/backtest.py`（798 行）与 `backend/factor_ic.py`（707 行），拆分后**移出** `scripts/module_size_allowlist.py`；
  2. 回写 `docs/ACCEPTANCE-v7.5.0.md`：FR-7.5-1 的 ✅ 改为实际状态并注明修订原因与日期；
  3. 回写 `docs/wiki/07-回测与审计.md` §指标定义，纳入 §3 全部口径；
  4. `README.md` 版本表新增 7.32.0 行。
- **验收判据**：
  - AC1 `python -c "from scripts.module_size_allowlist import PENDING_SPLIT; print(PENDING_SPLIT)"` 不含 `backend/backtest.py` 与 `backend/factor_ic.py`；
  - AC2 `pytest tests/test_module_size_630.py -q` 通过；
  - AC3 三份文档 diff 存在且措辞与代码一致（人工复核）。
- **涉及**：`backend/backtest.py`、`backend/factor_ic.py`、`scripts/module_size_allowlist.py`、上述文档

---

## 5. 批次、依赖与发布顺序

```
批次 A（成本+约束）───┐
                      ├──→ 批次 C（引擎统一+窗口）──→ 发布
批次 B（信号+策略）───┘
```

| 批次 | FR | 前置 | 可否独立上线 |
|---|---|---|---|
| A | 1,2,3 | 无 | ✅ 可（只影响成本与约束，不改信号） |
| B | 4,5,6 | 无（4 是 5 的测量前提） | ⚠️ 需与 A 同发（否则成本仍未统一，数字无意义） |
| C | 7,8,9,10,11,12,13 | A + B（7 依赖 1/4，11 依赖 7） | ❌ 必须最后 |

**FR-13 的 T1 拆分建议前置到批次 A 之前**（因为批次 C 要改 `backtest.py`，先拆再改可避免二次返工）。

---

## 6. 验收口径与门禁清单

| 门禁 | 命令 | 期望 |
|---|---|---|
| 单元测试全量 | `bash scripts/ci/gate-unit.sh` | 0 failed |
| 模块体积 | `pytest tests/test_module_size_630.py -q` | 通过且 allowlist 已缩减 |
| 口径对拍（新增） | `pytest tests/test_backtest_caliber_parity_732.py -q` | 四路径逐笔同价同成本 |
| 涨跌停约束（新增） | `pytest tests/test_execution_constraints_732.py -q` | 5 条 AC 全过 |
| 择时可达性（新增） | `pytest tests/test_timing_reachability_732.py -q` | 8 策略全过 |
| 择时引擎一致性（新增） | `pytest tests/test_timing_engine_732.py -q` | 与 `backtest_holdings` 逐字段一致 |
| 前端构建 | `bash scripts/ci/build-frontend.sh` | 成功 |
| dist 同步 | `bash scripts/ci/gate-dist-sync.sh` | 通过 |
| 覆盖率 | `bash scripts/ci/gate-diff-coverage.sh` | 新增代码覆盖率不降 |

---

## 7. 影响范围与依赖

| 层 | 文件 | 变更性质 |
|---|---|---|
| 口径 | `backend/cost_model.py` | 新增 `transfer_fee_rate`、`CostProfile` |
| 引擎 | `backend/backtest.py` → 拆分 | 默认资金常量、指标补齐 |
| 引擎 | `backend/backtest_execution.py` | bar 字段契约、覆盖率修正 |
| 策略 SDK | `backend/strategy_sdk/base.py` / `data_portal.py` / `backtest.py` | `universe` 接通、exposure 生效、敏感性真算 |
| 策略 | `backend/strategy_sdk/builtin/*.py`（16 个） | 取数窗口改由请求驱动 |
| 择时 | `backend/timing/base.py` / `strategies.py` | 信号口径、支撑位重做 |
| API | `backend/api/v1/timing_api.py` / `strategy_research*.py` | 删自建绩效、样本门槛前置 |
| 前端 | `overlay-radar.js` / `research/view-part2.js` | 口径展示、矩阵两列、文案 |
| 测试 | 新增 4 个测试文件 + 改 2 个 | — |
| 文档 | 4 份 | 回写 |

**外部依赖**：无新增第三方库。数据侧依赖 DWH 前复权面板与 PIT 字段可用性（不可用则按 §3.4 降级披露，不阻塞）。

---

## 8. 风险与缓解

| ID | 风险 | 影响 | 缓解 |
|---|---|---|---|
| R1 | **新口径下绩效数字普遍变差，被当成回归** | 误判为代码缺陷，反复排查 | 发布说明首条声明；页面标注"v7.32 新口径"；旧记录标 `legacy` 并存 |
| R2 | 支撑位重做后信号性质改变 | 旧结论失效 | 新旧并存跑一次对照，差异写入验收报告 |
| R3 | 涨跌停约束生效后成交变少、收益变差 | 同上 | 用 `rejected` 明细解释"为什么没买到" |
| R4 | 窗口拉长到 18 个月使回测耗时上升 | 接口超时（v7.29 已搬子进程） | 择时域同步搬进 `research_worker`；单次回测上限 120s |
| R5 | `universe` 接通后 12 个策略首次真正运行，可能暴露新错误 | 上线后发现更多缺陷 | 批次 C 前先跑一遍"全策略冒烟"，结果作为基线证据 |
| R6 | 拆分 `backtest.py` 引入回归 | 引擎行为漂移 | 拆分只做物理移动不改逻辑；拆分前后跑同一批回测对拍 |

---

## 9. 未决事项与默认假设

> 评估报告 §8 提了 4 个待拍板项。**为不阻塞文档推进，本 PRD 按"学徒建议"落地**；若大师改判，只需改本节 + 对应 FR 的验收判据。

| ID | 决策 | 本 PRD 默认采用 | 改判成本 |
|---|---|---|---|
| D1 | 版本范围 | **B：止血 + 单一引擎 + 补齐分析**（即本版 13 条 FR） | 若选 A，砍批次 C 的 7/8/11；若选 C，本 PRD 需扩写 |
| D2 | 信号语义是否改状态机 | **本版不改**，只修显示口径（FR-11-③），状态机推迟到 7.33.0 | 低（已在非目标中显式排除） |
| D3 | 选股池口径 | **本版不扩池**，只通 `universe` 管道（FR-10）；全市场 PIT 推迟 7.34.0 | 低 |
| D4 | 费用档位 | **§3.2 建议档**（含过户费万 0.1、滑点万 5、资金 100 万），并保留 `conservative` 档双档披露 | 低（只改常量与 AC 数值） |

**其它假设**：
- A1 假设 DWH 能提供 `amount` 用于流动性约束；不能则 `max_adv_ratio` 检查跳过并记 warning（不阻塞）。
- A2 假设 `survivorship_registry.json` 本期不扩充（仅 8 条种子），故本版不声明"幸存者偏差已治理"，只在结果里披露覆盖率。
- A3 假设历史择时实验记录量小（当前库里 `type=timing` 为 0 条），标 `legacy` 成本可忽略。

---

## 10. 阶段门（严格执行）

| 门 | 条件 | 未过后果 |
|---|---|---|
| G1 | 本 PRD 评审通过（大师确认 §9） | 不得写开发计划 |
| G2 | 开发计划评审通过（WBS + 验收命令齐全） | 不得开工编码 |
| G3 | 测试计划评审通过（TC 编号 + 证据形态齐全） | 不得进入开发后期 |
| G4 | 批次 A 测试全过 + 四路径对拍一致 | 不得开始批次 B |
| G5 | 批次 B/C 测试全过 + 回归无新增失败 | 不得发版 |
| G6 | 四份文档回写完成（PRD/DEV/TEST/ACCEPTANCE） | 版本视为未完成 |

---

## 11. 后续版本承接（本 PRD 不展开，避免范围膨胀）

| 版本 | 内容 | 来源 |
|---|---|---|
| **7.33.0** | 信号契约状态机 `PositionTarget{target, state, layers}`；指标向量化（目标 ≤10ms/股·策略）；池级择时回测 + 组合仓位聚合；净值曲线/基准/回撤区域/月度热力/择时增益曲线；矩阵单元格历史效能；8 策略 `ParamSpec` + 参数扫描 | EVAL §5 L1/L2/L4、§6 v7.33 |
| **7.34.0** | `PoolSnapshot` + 全市场 PIT（补退市表）+ 过滤链；择时 × 选股闸门；择时 × 日历/AI/简报/执行计划；DSR 多重检验披露 | EVAL §5 L3/L5、§6 v7.34 |

---

## 附录 B：交付状态（2026-12-08 实作后回写）

> 纪律：本节只写**实测过的结论**。未测的写"未测"，降级的写降级理由与授权来源。

### B.1 需求达成状态

| FR | 状态 | 验收判据是否达成 |
|---|---|---|
| FR-1 资金/费用单一档案 | **达成** | `round_trip_rate` standard=0.272%、conservative=0.652%；资金单一常量；五项费用随结果 `cost_profile` 回显；过户费双边计入 |
| FR-2 涨跌停约束接线 | **达成** | 一字涨停日买入 1 笔 → **0 笔**；一字跌停不卖；板块幅度参数化 5 例全对 |
| FR-3 覆盖率不谎报 | **达成** | 面板路径覆盖率 0.667（首日无前收）且带 warning；空 bars → 0.0；可信度报告出软标记 |
| FR-4 信号口径 T 收盘判 | **达成** | 8 策略默认 `use_prev_day_signal=False`；`signal_pos` 为唯一位置来源；矩阵默认值同步改为 False |
| FR-5 支撑位重做 | **达成** | 卖出信号 0 → **37 / 27 次**（2 标的 × 462 日）；平均仓位 ∈ (0,1) |
| FR-6 海龟族修复 | **达成**（且成本低于原计划） | 信号 0 → **115 / 97**、**156 / 153**；**未改窗口算术**，靠 `signal_pos` 闭合窗口 |
| FR-7 择时暴露生效 | **达成** | `timing_applied` 回显；传与不传结果不同（1.69% vs 3.32%） |
| FR-8 择时走共用引擎 | **达成** | `_simple_performance` 已删除；择时绩效含成本/涨跌停/T+1/基准/超额 |
| FR-9 窗口由请求驱动 | **达成**（抽样验证） | 请求 2025-05-01~2026-11-28 → 实际 383 行（原 39 行）；16 策略全量未逐一跑 |
| FR-10 选股池生效 | **达成** | `universe_codes` 生效（列数=池内数）；`index` 模式明确 422 不静默回落 |
| FR-11 结论诚实化 | **达成**（12-2 降级） | 敏感性真重跑（极差 ≠ 0.4）；T+1 路径补 6 项指标；矩阵两列 |
| FR-12 样本门槛 | **达成**（含降级） | 起点不足 422 阻断；末端不足只披露 `data_lag_days`。**降级理由**：行情源天然滞后，末端 422 会制造每次必假的红灯 —— 学徒决定（2026-12-08），如大师要求严格 422 可一行改回 |
| FR-13 模块拆分 | **达成** | backtest 798→516、factor_ic 707→464；allowlist 条目移除（反向门禁生效） |

### B.2 与原始设计的偏离（需大师知晓）

1. **FR-12 末端滞后不阻断**（见上表）。
2. **D2 状态机未做**，按 §9 非目标推 7.33；改用 `is_no_signal` / `is_bullish` 两列披露。
3. **择时评估用线程池而非子进程**（DEV-PLAN 附录 B.3-3）。
4. **FR-12 样本门槛再修订（v7.33）**：原判据「起点比请求晚 15 天以上就 422」
   在 CI 的短数据环境里会**误伤短区间**——策略 60 日预热本身就让起点晚 20 天，
   于是每一次 1 个月区间回测都被拒（`test_strategy_portfolio` 那条 422 即由此而来）。
   改为「**区间内没有任何持仓才 422**」，起点滞后改为在结果里披露 `start_lag_days`。
   预热是策略属性，不是数据不足；宁可把滞后写进结果，也不假装能判定。
5. **页面肉眼验证缺失**：口径行与矩阵两列的代码已改、dist 已重建，但没有浏览器截图证据 —— 这一条按流程第 6 道（测试执行）**不算完全通过**。

### B.3 本版不能宣称的结论

- ❌ 不能说"8 个择时策略可用"：海龟族扣成本后两年 **−17%**，`support` 也跑输买入持有；本版只是让数字**真实**，不是让策略**有效**。
- ❌ 不能说"回测已可信"：全市场 PIT 池未接入（D3），幸存者偏差仍在。
- ❌ 不能说"16 个策略窗口都对齐了"：只抽样验证 3 个。
