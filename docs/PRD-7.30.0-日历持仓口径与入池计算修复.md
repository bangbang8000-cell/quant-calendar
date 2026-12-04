# PRD-7.30.0：日历持仓口径与「新入池 / 已出池」计算修复

- **版本**：v7.30.0
- **状态**：待批准（本 PRD 与《DEV&TEST-PLAN-7.30.0》一并审批通过后才进入编码）
- **评估依据**：[QuantCalendar-日历持仓口径评估与改进报告](../../QuantCalendar-日历持仓口径评估与改进报告.md)
- **代码基线**：`quant-calendar-dev`，`APP_VERSION = 7.28.0`
- **线上验证**：`http://ubuntu:8000`（v7.28.0，2026-12-04，admin）
- **影响域**：策略夜间任务、持仓落盘与解析、日历日/周/月/年视图、执行监控、健康告警、前端日历页

---

## 1. 背景与问题陈述

### 1.1 用户诉求

> 「每交易日晚上 8 点执行四大策略后，要算出次交易日的持仓日历，更新日视图的全部 / 新入池 / 当前持仓 / 已出池；在次交易日重新计算结果出来之前都要保留。周/月/年视图同理。」

当前实现与诉求存在结构性偏差：日历展示的是**信号日集合**，而用户需要的是**生效日集合**；历史集合每晚被重算覆盖；空结果被丢弃；继承日被强制平铺。

### 1.2 线上实证（2026-12-04）

| 观测 | 结果 | 说明 |
| --- | --- | --- |
| `/api/view/day/2026-12-04` | `total=93, in=93, out=0, own=false, inherited=true (from 12-03)` | 今日全部标 `held`，新入池/已出池不可计算 |
| `/api/view/day/2026-12-03` | `total=109, in=93, out=16, new=19, current=74` | 昨日数据正常 |
| `/api/calendar/2026-12-04` | 四策略 `as_of=2026-12-03`、`inherited_from=2026-12-03` | 无当日自有持仓 |
| `/api/calendar/2026-12-02` | 四策略 `generated_at=2026-12-03 20:03~20:07` | 历史被 12-03 夜间任务重写 |
| `/api/strategies/execution/results` | 2026-12-04 目录四策略命中行数均为 0 | 目录日期与文件行日期不一致 |
| `/api/calendar/health` | `gap_count=19`，全部 `calendar_fallback` | 19 段全部是法定节假日误报 |
| 本地文件 | `data/holdings/2026-12-03/多因子策略持仓.csv` 末行 `2026-12-02`，首行 `2026-10-08` | 目录比行日期大一天；矩阵含 40+ 历史行 |

### 1.3 根因摘要

| 编号 | 根因 | 级别 | 关键代码 |
| --- | --- | --- | --- |
| R1 | 夜间产物只写目录、不把矩阵末行重标为目标日 → T+1 永远无自有持仓 | P0 | [strategy_governance.py#L241-L286](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/strategy_governance.py#L241-L286) |
| R2 | 全量矩阵 overlay 无条件合并 → 历史每晚被覆盖 | P0 | [data_parser.py#L137-L169](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/data_parser.py#L137-L169) |
| R3 | `if stocks:` 丢弃空结果 → empty 与 missing 不分 | P0 | [data_parser.py#L162-L164](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/data_parser.py#L162-L164) |
| R4 | 继承日强制全部 `current` → 新入池/已出池被抹平 | P0 | [views.py#L191-L205](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/api/v1/views.py#L191-L205) |
| R5 | 周/月/年 `stocks[:200]` 截断后再算差集 → 伪出池 | P1 | [views_aggregator.py#L163-L205](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/views_aggregator.py#L163-L205) |
| R6 | 08:45 补齐不可能产出目标日行，却写 `.backfilled` 角标 | P1 | [scheduler/_strategy_tasks.py#L112-L153](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/scheduler/_strategy_tasks.py#L112-L153) |
| R7 | 2024/2025 交易日历缓存缺失 → 节假日误报缺口 | P1 | [data_parser.py#L514-L562](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/data_parser.py#L514-L562) |
| R8 | 预计算未接线，20:00 与策略任务竞争 | P2 | [precompute.py#L25-L98](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/precompute.py#L25-L98) |

### 1.4 影响面

- 交易日盘中无法查看当日持仓，周/月/年视图的“已出池”大面积为伪值；
- 执行监控显示“目录有文件、命中 0 行”，任务连续失败并触发告警；
- 历史日历不可复现，无法做策略归因与复盘；
- 19 段节假日误报持续污染通知铃铛。

---

## 2. 目标与非目标

### 2.1 目标

| 目标 | 衡量方式 |
| --- | --- |
| G1 任一交易日 09:15 前即可看到当日生效持仓 | `/api/view/day/{T}` 返回 `own=true, status∈{fresh,backfilled,empty}`，不再出现 `inherited` |
| G2 四集合口径统一且自洽 | `in_pool = new + current`；`out = |prev − curr|`；`total = in_pool + out` |
| G3 生成后冻结、次日重算前不变 | 同日集合哈希在后续夜间任务前后一致（仅显式重算产生新 revision） |
| G4 周/月/年与日集合一致 | 任一周期 `out` 不含本期在池股票；`out_total = |prev_period − curr_period|` |
| G5 空结果与缺失可区分 | `empty` 显示“当日无入选（已生成）”；`missing` 显示“待生成”并给入口 |
| G6 调度与监控口径一致 | 执行监控每策略 `held` == 日视图 `strategy_pools.count`；任务成功率可解释 |
| G7 健康告警无节假日误报 | 补齐年度日历缓存后 `gap_count=0`，`degraded` 不再出现 |

### 2.2 非目标

- 不修改四大主策略的信号算法、因子定义与股票池；
- 不重写策略 SDK / 回测引擎；
- 不调整一级/二级导航与信息架构；
- 不重构全部交易日调用方（`shortterm.trade_calendar` 等保持现状）；
- 不追溯“恢复”已被历史覆盖的原始快照（改为按选源规则重放并留痕）；
- 不新增“策略推荐”“收益预测”等业务能力。

---

## 3. 用户与场景

| 角色 | 场景 | 期望 |
| --- | --- | --- |
| 投研用户 | 交易日 09:20 打开日历日视图 | 看到今日全部/新入池/当前持仓/已出池，页码与四池一致 |
| 投研用户 | 复盘昨日调仓 | 昨日集合与昨晚生成时一致，不因今晚任务变化 |
| 投研用户 | 切换周/月/年 | 新入池/已出池与日集合逐日累加一致，无伪出池 |
| 投研用户 | 遇到空仓日 | 明确显示“当日无入选（已生成）”，而不是“待生成” |
| 管理员 | 排障 | 执行监控、状态接口、集合文件三者口径一致，可定位到具体策略/文件 |
| 管理员 | 手工重算 | 显式重算产生 revision 并留痕，普通夜间任务不改历史 |

---

## 4. 统一口径定义（本迭代硬约束）

| 术语 | 定义 |
| --- | --- |
| 交易日 | 交易所开市日，来自权威交易日历；禁止以“周一~周五”替代 |
| 信号日 S | 策略计算使用的收盘数据日期 |
| 生效日 D | 持仓实际生效/展示日期，`D = next_trade_day(S)` |
| 日集合 | 某生效日四大策略股票并集（含空集） |
| 冻结集合 | 生成时写入 `data/calendar_sets/{D}.json` 并固化的日集合 |
| 空结果 | 策略已执行但当日 0 只入选，`status=empty`，不得视为缺失 |
| 缺失 | 交易日无任何产物，`status=missing`，四集合返回 `null` |
| 继承 | **仅作为只读兜底展示**，不参与新入池/已出池计算；不得写入冻结集合 |
| 重算 | 管理员显式触发，产生 `revision+1` 并保留上一版本 |

**四集合公式（日）**

```
prev   = 上一交易日冻结集合
curr   = 当日在池集合并集
new     = curr − prev
current = curr ∩ prev
out     = prev − curr
all     = curr ∪ prev  = in_pool + out
```

**周期口径（周/月/年）**

```
curr_period = ∪ 本期各交易日 in_pool
prev_period = ∪ 上一完整周期各交易日 in_pool（上期冻结期末快照）
new     = curr_period − prev_period
current = curr_period ∩ prev_period
out     = prev_period − curr_period
all     = curr_period ∪ prev_period
```

- 差集必须基于**全量集合**计算；展示层可截断/分页，但需返回 `truncated/total/out_total`。
- 周期基期必须是“上一完整周期”，本期未结束时不得滚动改写上期结果。

**状态机**

| 状态 | 触发条件 | 四集合 | 前端 |
| --- | --- | --- | --- |
| `fresh` | 目标日由 S 日 20:00 正常生成 | 正常返回 | 正常展示 |
| `backfilled` | 目标日 08:45 用 S 收盘补齐，且确实写出目标日行 | 正常返回 | 角标“已补生成” |
| `empty` | 策略已执行、当日 0 只入选 | 全为空数组（new/current/out=0） | “当日无入选（已生成）” |
| `missing` | 交易日无产物 | `null` | “待生成”+ 生成入口，禁止显示 0 |
| `non_trading_day` | 非交易日 | `null` | “非交易日” |

---

## 5. 需求清单

### 批次一：P0 写入与解析口径（M1~M2）

#### FR-1（P0）夜间产物只落“目标日一行”

**现状**：`run_once_for_target()` 只换目录，矩阵 40+ 行原样写入；`_generate_holdings()` 内部 `as_of=now()`，忽略 `signal_date`。

**需求**：
1. `_generate_holdings(sid, as_of=signal_date)`：数据面板截止信号日，禁止内部取 `now()`；
2. 取矩阵最后一行，**重标为 `target_date`** 后落盘；文件只保留目标日一行；
3. 落盘前校验 `last_row_date >= signal_date`，不满足则失败（禁止把陈旧数据伪装成当日）；
4. 每策略旁车清单 `data/holdings/{D}/_manifest.json`：

```json
{
  "target_date": "2026-12-04",
  "signal_date": "2026-12-03",
  "generated_at": "2026-12-03 20:07:41",
  "mode": "nightly",
  "engine_version": "7.30.0",
  "strategies": {
    "multifactor": {"file": "多因子策略持仓.csv", "rows": 1, "count": 20, "empty": false},
    "industry_rotation": {"file": "行业轮动策略持仓.csv", "rows": 1, "count": 20, "empty": false}
  }
}
```

**验收**：
- `data/holdings/2026-12-04/` 内每策略文件仅 1 行且行首为 `2026-12-04`；
- `_manifest.json` 同时含 `target_date/signal_date`；
- 数据源未更新到 S 日时任务失败并给出明确原因，不写文件。

#### FR-2（P0）空结果可作为有效产物

**需求**：
1. 空矩阵或全 0 行：写 0 行文件 + `_manifest.json` 中 `empty=true`，不抛错；
2. `.empty` 标记文件与 `_manifest.json` 二选一，必须让解析器识别“该日已生成但为空”；
3. `status` 计算为 `empty`，四集合返回空数组。

**验收**：
- 构造空结果后，`/api/view/day/{D}` 返回 `status=empty, has_own_data=true, total=0`，前端显示“当日无入选（已生成）”；
- 不再落入 `inherited`。

#### FR-3（P0）解析按目录日期读取，新增 `own_dates`

**需求**：
1. `_merge_overlay_file(sid, path, dir_date)` 只取 `dir_date` 这一行；
2. 空结果行同样写入 `holdings_data` 与 `date_list`；
3. `DataParser` 新增 `self.own_dates`（真实产物日期），供 `views_aggregator.real_dates/has_own_data` 使用；
4. 旧格式（全量矩阵）兼容：当期只按目录日期取值；历史迁移见 FR-12。

**验收**：
- 伪造一个含 40 行历史矩阵的文件，只有目录日期那行进入日历；
- 历史日期集合在夜间任务前后不变。

### 批次二：P0 冻结集合与视图（M3~M5）

#### FR-4（P0）冻结日集合 `data/calendar_sets/{D}.json`

**需求**：
1. 夜间/补齐成功后写入冻结集合（结构见附录 A）；
2. 写入即冻结；同日再次生成 → `revision+1`，旧版本归档 `{D}.rev{n}.json`；
3. `views_aggregator` 优先读冻结集合，缺失才回退 `parser`（兼容期）；
4. 新增接口：
   - `GET /api/calendar/sets/{date}` → 单日冻结集合；
   - `GET /api/calendar/sets?from=&to=` → 区间集合（分页）；
   - `POST /api/calendar/sets/{date}/recompute`（admin）→ 显式重算并留痕。

**验收**：
- 夜间任务前后，历史日集合 JSON 的内容哈希不变；
- 重算接口产生 `revision+1` 且保留旧版本；
- 集合文件与 `/api/view/day/{date}` 四集合完全一致。

#### FR-5（P0）日视图四集合与状态机

**需求**：
1. `/api/view/day/{date}` 新增：

```json
{
  "date": "2026-12-04",
  "status": "fresh",
  "prev_date": "2026-12-03",
  "frozen": true,
  "revision": 1,
  "sets": {"all": 109, "in_pool": 93, "new": 19, "current": 74, "out": 16},
  "total": 109,
  "in_pool_count": 93,
  "out_pool_count": 16,
  "has_own_data": true,
  "data_inherited": false,
  "backfilled": false
}
```

2. 保留旧字段以兼容前端；
3. `missing` 时 `sets.new/current/out = null`，禁止返回 0；
4. 删除 [views.py](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/api/v1/views.py#L191-L205) 中“继承日全部 current”的硬编码；
5. `pool_changes_between()` 作为唯一差集实现，视图层不得重复实现。

**验收**：
- `new + current == in_pool`；`out == |prev − curr|`；`total == in_pool + out`；
- 继承仅作为只读兜底，接口显式 `status=missing/inherited_fallback`，不参与四集合。

#### FR-6（P0）周/月/年重写：去截断、周期快照

**需求**：
1. 周期视图从冻结日集合聚合，禁止用 `stocks[:200]` 后的列表算差集；
2. 每期期末冻结 `data/calendar_periods/{view}/{period}.json`（周/月/年）；
3. 返回 `sets` 与 `total/out_total/truncated`；展示层分页/虚拟滚动；
4. `calculate_status` 改为读取周期全量集合，不再逐股重建。

**验收**：
- 月/年 `out` 不含本期在池股票；`out_total == |prev_period − curr_period|`；
- 构造 300 只当月股票时，`out_total` 不等于“上期 − 200”；
- 周期集合与日集合逐日并集一致。

### 批次三：P1 一致性与运维（M6~M7）

#### FR-7（P1）四池并列标注来源

**需求**：`strategy_pools` 每项增加 `inherited_from/status`；继承池的 `in_count/out_count` 返回 `null`，前端显示 `—`。

**验收**：部分策略未生成时，四池卡片不再显示虚假的 `+N/-N`。

#### FR-8（P1）调度校验、补齐与失败口径

**需求**：
1. `verify_day_ingest` 严格校验目标日，不得用“最近可见日期”包装成功；
2. `holdings_count` 改为目标日冻结集合 `in_pool` 数；
3. 08:45 补齐必须真正写出目标日行；未写出则 `mode=failed`，不写 `.backfilled`；
4. 非核心策略“空矩阵”按 `warning` 处理，不计入整批 `errors`；
5. 夜间任务成功后立即写冻结集合并热刷新 `views_aggregator`。

**验收**：`strategy_run` 连续 5 个交易日 `ok=true`；执行监控 `held` 与四池 `count` 一致。

#### FR-9（P1）交易日历缓存与缺口告警

**需求**：
1. 预取 2024/2025/2026 `data/trading_calendar/{YYYY}.json`；
2. 缺口检测仅在权威日历可用时启用；降级时返回 `degraded=true`，不产生“缺口 N 段”角标/通知；
3. 健康摘要区分“真实缺口”和“日历降级”。

**验收**：补齐缓存后 `gap_count=0`；删除某年缓存时显示“日历降级”，而非 19 段缺口。

#### FR-10（P2）预计算接线与顺序

**需求**：
1. 20:00 预计算必须在 `strategy_run` 完成、冻结集合落盘后触发；
2. 新增 `calendar_sets` producer，并让视图接口读取预计算结果；
3. 未接线的 producer 明确标注 `pending`，不得显示为正常。

**验收**：`/api/system/precompute/status` 与真实读取方一致；视图接口缓存命中不返回旧集合。

#### FR-11（P1）前端展示与文案

**需求**：
1. 四页签计数来自 `sets`，不再前端自行推导；
2. `empty` 显示“当日无入选（已生成）”；`missing` 显示“待生成”+ 生成入口；`inherited_fallback` 显示“沿用 X 持仓（仅展示）”且新入池/已出池为 `—`；
3. 页脚展示“数据截止 / 生成时间 / 口径版本 / revision”；
4. 四池卡片显示来源角标（当日生成 / 补生成 / 沿用）。

**验收**：Playwright 三态快照（fresh/empty/missing）文案与计数正确；无 `0` 伪装空态。

#### FR-12（P1）历史迁移与审计

**需求**：
1. 一次性重放：读取 `qresult/*.csv` 与 `data/holdings/*/*.csv`，按“信号日 S → 生效日 next_trade_day(S)”生成冻结集合；
2. 同一天多来源冲突取舍：`engine > external`、`mtime 新 > 旧`，并记录 `sources` 与 `recomputed`；
3. 生成后执行一致性校验（相邻日差集自洽）；
4. 提供 dry-run 与回滚备份。

**验收**：迁移后 698 个交易日全部有冻结集合或明确 `missing`；抽查 10 个历史日，四集合自洽；迁移前后 `/api/view/day` 计数差异逐日可解释。

---

## 6. 版本与批次建议

| 里程碑 | 范围 | 交付物 | 出口 |
| --- | --- | --- | --- |
| M1 | FR-1 / FR-2 | 写入端单行 + 空结果 + manifest | 目标日文件仅 1 行；空结果可识别 |
| M2 | FR-3 | 解析按目录日期 + `own_dates` | 历史不被覆盖 |
| M3 | FR-4 | `calendar_sets` 模块 + 3 个接口 | 冻结与重算留痕可用 |
| M4 | FR-5 | 日视图四集合与状态机 | 四集合自洽；继承不再平铺 |
| M5 | FR-6 | 周/月/年重写 | 无伪出池；周期快照生效 |
| M6 | FR-7 / FR-8 | 四池来源 + 调度校验 | 监控与视图口径一致 |
| M7 | FR-9 / FR-10 / FR-11 / FR-12 | 日历缓存、预计算、前端、迁移 | 全量验收通过，可发布 |

- 版本号：`APP_VERSION/tag/README/HANDOVER` 统一 `7.30.0`；
- 每批次单独提交，提交信息带 `FR-30x`；
- M1~M2 可先在开发环境验证，M3 起必须带迁移 dry-run。

---

## 7. 验收口径与门禁

| 门禁 | 通过标准 |
| --- | --- |
| 集合自洽 | `new + current == in_pool`；`total == in_pool + out`；周期同理 |
| 不可变性 | 历史 10 个日集合哈希在夜间任务后不变 |
| 目标日可见 | 交易日 20:30 后 `T+1` 为 `fresh/backfilled/empty`，`inherited_fallback=0` |
| 空/缺区分 | `empty` 显示已生成；`missing` 显示待生成且四集合为 `null` |
| 周期正确 | 月/年 `out` 不含本期在池；`out_total` 与全量差集一致 |
| 监控一致 | 执行监控 `held` == 四池 `count`；`strategy_run` 连续 5 日成功 |
| 健康 | 日历缓存齐全时 `gap_count=0`；降级可见 |
| 回归 | 全量 pytest 0 failed；覆盖率不低于基线；lint 通过 |

---

## 8. 影响范围与依赖

| 层 | 文件/模块 | 变更 |
| --- | --- | --- |
| 策略 | `strategy_governance.py` | `as_of` 形参、单行落盘、manifest、空结果 |
| 调度 | `scheduler/_strategy_tasks.py`、`_helpers.py`、`_core.py` | 严格校验、补齐语义、失败口径 |
| 解析 | `data_parser.py` | 按目录日期、`own_dates`、空结果 |
| 聚合 | `views_aggregator.py` | 冻结集合、四集合、周期重写 |
| API | `api/v1/views.py`、`api/v1/calendar.py` | 新字段、状态机、sets 接口 |
| 新增 | `calendar_sets.py` | 冻结/读取/重算/迁移 |
| 健康 | `calendar_health.py`、`data_parser.get_data_gaps` | 降级与真实缺口 |
| 预计算 | `precompute.py`、`scheduler/_core_health.py` | 顺序与接线 |
| 前端 | `calendar-page.js`、`themes-pages.css` | 四页签计数、状态文案、页脚、四池角标 |
| 测试 | `tests/test_v730_*.py`、现有 v724/v727 用例 | 新增 + 更新断言 |

依赖：权威交易日历缓存（FR-9）；历史 CSV 可读（FR-12）；现有 `holdings_snapshot` 作为只读对照。

---

## 9. 风险与缓解

| 风险 | 说明 | 缓解 |
| --- | --- | --- |
| 历史选源争议 | 同一信号日存在多次重算 | 记录 `sources/recomputed`；默认取“S 次日首次生成”，缺失取最近并标注 |
| 数据源未更新 | 20:00 数据仍停留 S-1 | 落盘前强校验，失败告警，不写陈旧数据 |
| 兼容期双读 | 冻结集合与 parser 并存 | `calendar_sets` 缺失才回退；回退路径打点并在状态页可见 |
| 前端缓存 | 旧 JS/SW 导致计数不一致 | 版本参数强制刷新，清理 Service Worker |
| 历史测试失效 | 旧测试按“目录存在即成功” | 同步更新断言为“目标日有自有数据/冻结集合” |
| 性能 | 年视图全量 ~1700 只 | 服务端分页 + 前端虚拟滚动；差集在全量集合上算 |

---

## 10. 未决事项与假设

1. **qresult 外部样本语义**：当前外部文件（2024-01-02~2026-08-06）按信号日口径假设；迁移前需用 3 个历史日与旧视图对照确认。
2. **历史重放选源**：优先“信号日次日首次生成”的快照；若无，取最近一次并标 `recomputed=true`。
3. **展示条数上限**：是否完全取消 200 上限，或保留分页大小（建议 500/页，差集与计数永远全量）。
4. **继承兜底是否保留**：建议保留只读兜底（`inherited_fallback`），但永不写入冻结集合、永不参与四集合。
5. **非核心策略范围**：`show_in_calendar=false` 的策略不进入日历，但其空矩阵不得拖垮整批任务。

---

## 11. 阶段门（严格执行）

1. **G0 批准门**：本 PRD + DEV&TEST-PLAN 同时批准后才编码；
2. **G1 写入门**：M1/M2 出口通过，目标日单行与空结果可验证；
3. **G2 冻结门**：M3/M4 出口通过，冻结集合与日视图一致；
4. **G3 周期门**：M5 出口通过，周/月/年无伪出池；
5. **G4 迁移门**：M7 迁移 dry-run 报告通过，回滚脚本可用；
6. **G5 发布门**：全量回归 + 覆盖率 + 前端构建 + 门禁全绿，方可在 `v7.30.0` tag 发布。

---

## 附录 A：冻结集合结构（`data/calendar_sets/{D}.json`）

```json
{
  "schema_version": "1.0",
  "date": "2026-12-04",
  "signal_date": "2026-12-03",
  "generated_at": "2026-12-03 20:07:41",
  "status": "fresh",
  "engine_version": "7.30.0",
  "revision": 1,
  "recomputed": false,
  "sources": ["engine:data/holdings/2026-12-04/_manifest.json"],
  "strategies": {
    "multifactor": {"source": "engine", "count": 20, "stocks": ["000001.SZ"]},
    "industry_rotation": {"source": "engine", "count": 20, "stocks": ["000001.SZ"]},
    "index_enhance": {"source": "engine", "count": 40, "stocks": ["000001.SZ"]},
    "money_flow": {"source": "engine", "count": 20, "stocks": ["000001.SZ"]}
  },
  "sets": {
    "all": ["000001.SZ"],
    "in_pool": ["000001.SZ"],
    "new": [],
    "current": ["000001.SZ"],
    "out": [],
    "prev_date": "2026-12-03"
  },
  "strategy_pools": [
    {"name": "多因子策略", "count": 20, "in_count": 3, "out_count": 3,
     "inherited_from": null, "status": "fresh"}
  ]
}
```

## 附录 B：接口兼容清单

| 接口 | 变更 | 兼容策略 |
| --- | --- | --- |
| `GET /api/view/day/{date}` | 新增 `status/prev_date/sets/frozen/revision` | 旧字段保留 |
| `GET /api/view/week|month|year/{date}` | 新增 `sets/out_total/truncated` | 旧字段保留 |
| `GET /api/view/status/{date}` | 状态枚举扩展 | 旧 `status` 值保留 |
| `GET /api/calendar/{date}` | 增加 `frozen_sets` 摘要 | 原 `holdings` 不变 |
| `GET /api/calendar/sets/{date}` | 新增 | — |
| `POST /api/calendar/sets/{date}/recompute` | 新增（admin） | — |
