# PRD-7.27.0：择时矩阵排版、配置抽屉定位与日历入池修复

- **版本**：v7.27.0
- **状态**：待批准（本 PRD 与《DEV&TEST-PLAN-7.27.0》一并审批通过后才进入编码）
- **评估依据**：《QuantCalendar-v7.26-需求评估报告-择时矩阵与日历入池》
- **基线**：`quant-calendar-dev` HEAD `fcd82126`（v7.26.0）
- **线上验证**：`http://qc.evergreenzhou.com/`（v7.26.0，2026-11-30）

---

## 1. 背景与问题陈述

### 1.1 问题一：择时雷达矩阵代码与名称换行

线上 960px 视口 DOM 实测：

| 项 | 实测 |
|---|---|
| 「标的」列宽 | 140px 固定 |
| 代码 `.qc711-sym` | 宽 77.66px，单行 |
| 名称 `.qc711-dim` | 高 37.67px（两行），宽 109.66px |
| 结果 | 代码与名称纵向堆叠，名称自身再折行 |
| 策略列宽 | 布林带 78px，其余 7 列 75px |
| 表格总宽 | 827px（卡片 856px，无横向滚动） |

用户明确要求：**代码 + 名称不换行**，可调整列宽或拆两列；其他策略列可适当收窄。

### 1.2 问题二：配置抽屉顶部被菜单栏遮挡

线上 DOM 实测：

| 元素 | 实测 |
|---|---|
| 顶部导航 `.qc-header` | sticky，y=16~72，高 56px，`z-index:50` |
| `.el-drawer` | `position:absolute`，`top:0`，`z-index:auto` |
| 抽屉标题 | y=20~40.7，完全落入顶部导航区间 |

涉及 [view-part1.js:474](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/frontend/js/components/system/view-part1.js#L474)（AI 厂商）与 [view-part2.js:7](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/frontend/js/components/system/view-part2.js#L7)（数据源）两个抽屉。

### 1.3 问题三：量化日历日视图「新入池=0」

线上 2026-11-30（周一）实证：

- `/api/view/day/2026-11-30`：`total=41`，全部 `status=current`，`data_inherited=true`，`new=0`。
- `/api/view/status/2026-11-30`：`status=ok`、`can_generate=false`，用户没有自愈入口。
- 调度历史 2026-11-29 20:00：`策略持仓已生成 2026-11-30(信号日 2026-11-29)`，但 `执行策略数=0, 持仓行数=0`。
- 调度历史 2026-11-27 20:04：4 策略、56 行，但生效日仍是 11-27（升级前旧逻辑），未写下一交易日。

根因是四层叠加：持仓生成时序、周末/节假日空转、继承日判定与接口语义、交易日历缺年度缓存。

---

## 2. 目标与非目标

### 2.1 目标

| 目标 | 衡量方式 |
|---|---|
| G1 矩阵标的列单行显示 | 1440/1280/1024 视口无换行；策略列不换行；1024 以上无横向溢出 |
| G2 两个配置抽屉完整显示 | 抽屉与遮罩从菜单栏底部开始，标题完整可见 |
| G3 任一交易日 09:15 前日历状态正确 | 自有数据日 `data_inherited=false`；缺失日明确显示「待生成」并提供一键补生成 |
| G4 周一/节后首日入池正确 | 与上一交易日（周五/节前最后交易日）对比的 `new/out` 正确 |
| G5 非交易日不再产生伪数据/失败噪音 | 无 `data/holdings/非交易日` 目录；无周末 `strategy_run` 失败记录 |
| G6 手动「立即生成今日持仓」真正写当日 | 返回 `target_date=今日`，幂等 |
| G7 交易日历可离线判断 | 一年内重复查询零网络；降级状态在系统状态页可见 |

### 2.2 非目标

- 不重写策略引擎、不改变四个主策略的信号算法。
- 不追溯改写历史持仓 CSV；历史继承日只修读取层标记与展示。
- 不在本迭代统一全部交易日调用方（`shortterm.trade_calendar` 等可在 P1 分批接入）。
- 不调整择时矩阵的排序、筛选、图例、信号色语义。
- 不改变配置抽屉内部表单与密钥逻辑。

---

## 3. 用户与场景

| 角色 | 场景 | 期望 |
|---|---|---|
| 投研用户 | 打开「概览-择时雷达」，看自选股 × 8 策略矩阵 | 一眼读出代码、名称、各策略动作，不折行 |
| 平台管理员 | 平台设置 → AI服务/数据源 → 编辑 | 抽屉标题完整，菜单栏不被遮挡 |
| 投研用户 | 周一 09:00 打开量化日历日视图 | 看到当日真实入池/出池；若尚未生成，明确提示并可一键生成 |
| 运维 | 周末/节假日查看系统状态 | 不出现策略任务失败噪音；交易日历健康可见 |
| 运维 | 节后首个交易日 | 09:15 前日历已有当日持仓，无需人工干预 |

---

## 4. 统一口径定义（本迭代硬约束）

| 术语 | 定义 |
|---|---|
| 交易日 | 交易所开市日，来自权威交易日历；禁止用「周一~周五」代替 |
| 信号日 T | 策略计算使用的收盘数据日期 |
| 生效日 T+1 | 持仓实际生效/展示日期 = `next_trade_day(T)` |
| 自有数据日 | `date ∈ parser.date_list`（存在真实持仓 CSV 的日期，含引擎 overlay） |
| 继承日 | 非自有数据日，但存在上一交易日持仓可沿用；`data_inherited=true` |
| 缺失日 | 交易日但无自有数据，且无法/不应继承（超出继承窗口或显式判定） |
| 新入池 | 自有数据日：`当日集合 − 上一交易日集合`；**继承日不计算新入池**，显示「待生成」 |
| 补生成 | 以 `prev_trade_day(date)` 为信号日、`date` 为目标日的生成，标记 `backfilled=true` |

---

## 5. 需求清单

### 批次一：P0 止血与体验（A）

#### FR-1（P0）择时信号矩阵单列加宽与不换行

**现状**：标的列 140px，代码 + 名称两行；策略列 75~78px。

**需求**：
1. 「标的」列宽 140 → **168px**，保留 `fixed="left"`。
2. 矩阵表所有单元格 `white-space: nowrap`；名称超长用省略号并带 `title`。
3. 策略列 `min-width` 68 → **62px**；「平均仓位」84 → **76px**；单元格左右 padding 收到 4~6px。
4. 名称与代码间距由 8px 收到 6px，避免浪费宽度。

**验收**：
- 1440/1280/1024 视口：代码 + 名称单行；8 个策略列标签不换行。
- 1024 以上无横向滚动；窄屏允许 el-table 自身横向滚动。
- 排序、筛选、图例、悬浮球 56px 避让不变。

#### FR-2（P0）配置抽屉定位到菜单栏下方

**需求**：
1. AI 厂商编辑抽屉、数据源编辑抽屉统一增加：
   - `append-to-body`
   - `class="qc-config-drawer"`
   - `modal-class="qc-config-drawer-overlay"`
2. 新增 CSS 变量与规则：
   - `--qc-drawer-top: calc(var(--qc-space-4) + var(--qc-header-height))`（桌面 72px）
   - `.qc-config-drawer-overlay { top: var(--qc-drawer-top); }`
   - `.qc-config-drawer { top: var(--qc-drawer-top); height: calc(100% - var(--qc-drawer-top)); }`
   - 移动端（≤768px）`--qc-drawer-top: 64px`。
3. 抽屉标题、顶部操作区完整可见；菜单栏不被遮罩覆盖。

**验收**：
- 两个抽屉打开后，标题完整可见，顶部不低于菜单栏底部。
- 桌面/平板/移动三档均通过。
- 抽屉内部表单、密钥掩码、测试连接、保存行为不变。

---

### 批次二：P0 日历系统性修复（B/C/D）

#### FR-3（P0）交易日历按年预取与落盘

**需求**：
1. 新增 `backend/trading_calendar.py`，作为交易日判断的单一事实来源。
2. 缓存文件：`data/trading_calendar/{YYYY}.json`，字段：
   ```json
   {
     "year": 2026,
     "source": "tushare|akshare|fallback",
     "fetched_at": "2026-11-30T08:00:00+08:00",
     "degraded": false,
     "days": ["2026-01-05", "2026-01-06", "..."]
   }
   ```
3. 获取顺序：
   - 本地同年缓存（未过期）→
   - `data_source_manager.get_trade_dates`（tushare `trade_cal`，`is_open=1`）→
   - akshare `tool_trade_date_hist_sina` →
   - 相邻年份缓存/上次缓存 →
   - 周一到周五兜底，并置 `degraded=true`。
4. 对外 API：`ensure_year(year)`、`is_trade_day(d)`、`prev_trade_day(d)`、`next_trade_day(d)`、`sessions_between(start, end)`、`status()`。
5. 启动时确保当前年与下一年缓存存在；跨年前自动预取。
6. `backend/stock_calendar.py` 保留现有函数名，内部改为薄封装，减少调用方改动。
7. 禁止硬编码节假日列表。

**验收**：
- 2026 年国庆窗口：10/1~10/7 非交易日；9/30 的下一交易日为 10/8。
- 同一进程内重复调用零网络；重启后命中缓存文件零网络。
- 数据源不可达时 `degraded=true`，系统状态页可见；不得用假日日期写入持仓。

#### FR-4（P0）调度时序、非交易日跳过与开盘前补齐

**需求**：
1. **夜间任务**（交易日 20:00）：
   - 信号日 = 今日 T；目标日 = `next_trade_day(T)`。
   - 产物落盘目标日；校验目标日行数；0 行才视为失败。
2. **非交易日**：
   - 调度器直接跳过，不执行、不校验、不记失败、不刷新聚合器。
   - 不创建 `data/holdings/{非交易日}` 目录。
3. **开盘前补齐**（新增，默认 08:45，可配置）：
   - 每个自然日检查：若今日是交易日且无自有持仓 → 以 `prev_trade_day(今日)` 为信号日，生成今日持仓。
   - 标记 `backfilled=true`，记录调度历史与新鲜度。
   - 幂等：已有自有持仓则跳过。
4. **策略入口重构**：
   - `strategy_governance.run_once_for_target(sid, signal_date, target_date, backfill=False)`。
   - 现有 `run_once(sid, as_of)` 改为委托：`signal=as_of or today`，`target=next_trade_day(signal)`。
   - `scheduler.run_strategy_once` 增加显式模式：`mode="nightly"` / `mode="backfill"`。
5. 变体策略「持仓矩阵为空」与主策略 0 行分级：前者记 warning，不把整批标记失败；后者记 error 并告警。

**验收**：
- 周五 20:00 生成周一持仓；周一 09:15 前日历为自有数据日。
- 周五漏跑/周末升级：周一 08:45 补齐成功，`backfilled=true`。
- 周六/周日 20:00 不产生失败记录、不产生目录。
- 同一目标日重复补齐不重复写文件、不重复计数。
- 节前最后交易日失败时，节后首日 08:45 补齐成功。

#### FR-5（P0）继承/缺失判定与手动生成语义

**需求**：
1. `ViewsAggregator` 增加真实日期集合 `real_dates`（来自 `parser.date_list`）。
2. 继承判定改为**来源判定**，不再用「当日集合 == 上一交易日集合」：
   - 自有数据日：`date ∈ real_dates` → 正常。
   - 继承日：`date ∉ real_dates` 且存在上一交易日 → `data_inherited=true`。
   - 缺失日：交易日、无自有数据、无法继承 → `data_missing=true`。
3. `/api/view/day/{date}` 新增字段：
   - `has_own_data`、`data_inherited`、`inherited_from`、`data_missing`、`backfilled`。
4. `/api/view/status/{date}` 状态枚举扩展：
   - `non_trading_day` / `ok` / `inherited` / `not_generated` / `failed`
   - `inherited` 与 `not_generated` 时 `can_generate=true`
   - `reason` 明确「沿用 YYYY-MM-DD 持仓」或「当日持仓尚未生成」
5. `/api/view/generate-today` 改为写**今日**：
   - 已有自有持仓 → `mode=noop`
   - 缺失/继承 → `mode=backfill`，`signal_date=prev_trade_day(today)`，`target_date=today`
   - 返回 `{accepted, mode, signal_date, target_date}`
6. `focus_list.py` 等消费 `is_inherited_day` 的调用方同步适配，保持「继承日不结算」语义。

**验收**：
- 策略确实未调仓（自有数据日、集合相同）时，不再被误判为继承，`new=0` 可正常显示为真实 0。
- 继承日 `/api/view/day` 明确返回 `data_inherited=true`；`/api/view/status` 返回 `inherited` 且 `can_generate=true`。
- 手动生成后当日 `has_own_data=true`、`data_inherited=false`，`new/out` 按上一交易日正确计算。

#### FR-6（P1）前端「待生成」呈现与一键生成

**需求**：
1. 继承/缺失日：
   - 「新入池」标签计数与统计卡显示 **「—」**（或「待生成」），不显示裸 `0`。
   - 日历标题下方显示明确提示：「当日持仓尚未生成，当前沿用 2026-11-27 持仓」。
   - 显示「立即生成今日持仓」按钮（不再只在 `total=0` 时显示）。
2. 生成中显示 loading；完成后自动刷新日期、视图与计数，并提示「已按上一交易日收盘补生成」。
3. 补生成日显示轻量角标「补生成」，并在详情提示来源。
4. i18n：中/繁/英/日/韩五套文案补齐，缺词守卫通过。

**验收**：
- 继承日不再出现误导性的「新入池 0」。
- 点击「立即生成今日持仓」后，当日变为自有数据日，计数与列表正确。
- 非交易日显示「非交易日」，不显示生成按钮。

#### FR-7（P1）健康与告警

**需求**：
1. 系统状态 → 数据源健康/健康详情新增「交易日历」项：来源、覆盖年份、最近刷新、是否降级。
2. 夜间任务结束后，若目标日仍为 0 行 → 写入通知铃铛面板（不得用页面顶部横幅）。
3. 开盘前补齐失败 → 通知铃铛面板可见，并在执行看板保留记录。
4. 周末/节假日跳过不再计入失败率。

**验收**：
- 构造缺失场景，通知铃铛出现一条可读告警。
- 系统状态页可见交易日历来源与降级状态。
- 周末跳过不拉低任务成功率。

---

## 6. 版本与批次建议

| 批次 | 版本 | 内容 | 可独立发布 |
|---|---|---|---|
| A | 7.27.0-alpha 不作为对外版本，内部提交 | FR-1 矩阵 + FR-2 抽屉 | 是（可先合入） |
| B | 7.27.0 | FR-3 交易日历 | 是 |
| C | 7.27.0 | FR-4 调度与补齐 | 依赖 B |
| D | 7.27.0 | FR-5 继承/缺失 + FR-6 前端 + FR-7 健康 | 依赖 C |
| 收口 | 7.27.0 | 全量回归、指纹重建、ops 部署、线上补数据 | — |

版本号沿用 build 递增习惯，不引入 alpha/beta 对外标签。

---

## 7. 验收口径与门禁清单

| FR | 验收要点 | 验证方式 |
|---|---|---|
| FR-1 | 标的单行、策略列不换行、1024 以上无横向溢出 | 静态测试 + 浏览器四档 |
| FR-2 | 抽屉标题完整、菜单栏不被遮挡 | 静态测试 + 浏览器三档 |
| FR-3 | 国庆窗口、缓存命中、降级可见 | 单元测试 + 接口 |
| FR-4 | 周五→周一、周末跳过、漏跑补齐、幂等、节后首日 | 单元测试 + 集成测试 |
| FR-5 | 继承 provenance、状态枚举、手动写当日 | 接口测试 |
| FR-6 | 待生成不显示 0、一键生成后刷新 | 前端测试 + 浏览器 |
| FR-7 | 健康项、通知铃铛、失败率口径 | 接口测试 + 手工验证 |

**通用门禁**：
- unit `0 failed`，不低于 v7.26 基线。
- coverage ≥40%，`trading_calendar.py` 单文件 ≥70%。
- split-parity / rbac / pit / perf / version 保持通过。
- 前端模板改动后行为指纹重建通过。
- 所有修复类任务具备「回退即红」证据。

---

## 8. 影响范围与依赖

| 层 | 文件 |
|---|---|
| 新增 | `backend/trading_calendar.py` |
| 后端 | `stock_calendar.py`、`scheduler/_core.py`、`scheduler/_helpers.py`、`scheduler/__init__.py`、`strategy_governance.py`、`views_aggregator.py`、`api/v1/views.py`、`focus_list.py` |
| 前端 | `components/overlay-radar.js`、`components/system/view-part1.js`、`components/system/view-part2.js`、`css/app.css`、`app-logic/data.js`、`stock-pool.js`、`components/calendar-page.js`、五套 locales |
| 测试 | 新增 `test_v727_trading_calendar.py`、`test_v727_calendar_ensure.py`、`test_v727_inherited_state.py`、`test_v727_drawer_offset.py`；更新 `test_v719_timing_matrix.py`、`test_v724_holdings_effective.py`、`test_v726_config_tables.py`、行为指纹 |
| 数据 | `data/trading_calendar/*.json`（新增）；`data/holdings/{date}`（仅补齐写入） |

依赖：
- tushare `trade_cal` 可用性；不可用时 akshare；再不可用显式降级。
- 现有 `parser`/`views_aggregator` 热刷新链路。
- 现有部署脚本、回滚脚本、版本一致性校验。

---

## 9. 风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| `is_inherited_day` 语义变更影响 `focus_list` | 重点跟踪结算口径变化 | 同步适配 + 专项测试；保留旧函数名与返回值语义 |
| 补生成使用 T-1 信号与夜间 T 信号不同 | 当日持仓可能与夜间产物不同 | 标记 `backfilled=true`；仅在缺失时触发；夜间成功则不再补 |
| 交易日历数据源不可达 | 无法判断节假日 | 缓存优先 + 相邻年份 + 显式降级；降级时不写未知日期 |
| 前端模板改动触发指纹失败 | 流水线阻断 | 同批重建指纹并复验 |
| 抽屉偏移在不同导航形态下不一致 | 仍可能遮挡 | 使用统一 CSS 变量；三档视口 + 三种 navmode 验证 |
| 非交易日任务跳过导致「任务未运行」误解 | 运维误判 | 健康页区分「跳过」与「失败」 |
| 历史继承日数据被追溯改写 | 污染原始产物 | 明确不追溯；只修读取层标记 |

---

## 10. 未决事项与假设

| # | 事项 | 当前假设 |
|---|---|---|
| 1 | 开盘前补齐时间 | 默认 08:45，可配置；不晚于 09:10 |
| 2 | 交易日历缓存过期策略 | 当年缓存永久有效；跨年预取；手动强制刷新入口 |
| 3 | 变体策略空矩阵是否阻断整批 | 不阻断，记 warning；主策略 0 行才 error |
| 4 | 补生成是否需要人工确认 | 自动执行 + 留痕；提供手动「立即生成」 |
| 5 | 历史 11-30 缺失是否线上补 | 部署后自动补一次，并人工核对 |

---

## 11. 阶段门（严格执行）

1. **本 PRD + 开发/测试计划批准** → 进入编码。
2. 批次 A 出口：矩阵与抽屉静态测试 + 浏览器四档通过。
3. 批次 B 出口：交易日历单测（含国庆窗口/降级）通过。
4. 批次 C 出口：周一到周一、节前到节后、漏跑补齐、幂等用例通过。
5. 批次 D 出口：继承/缺失接口 + 前端待生成态 + 通知铃铛通过。
6. 全量回归 + 指纹重建 + 体积门禁通过 → 部署 ops → 线上验证 → 人工验收。
