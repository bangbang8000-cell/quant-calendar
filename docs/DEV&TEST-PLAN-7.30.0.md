# 开发 & 测试计划 — 量化日历 v7.30.0「日历持仓口径与入池计算修复」

- **配套 PRD**：[PRD-7.30.0-日历持仓口径与入池计算修复](PRD-7.30.0-日历持仓口径与入池计算修复.md)
- **评估依据**：[QuantCalendar-日历持仓口径评估与改进报告](../../QuantCalendar-日历持仓口径评估与改进报告.md)
- **基线**：`quant-calendar-dev`（`APP_VERSION 7.28.0`），`v7.30.0` 为本迭代目标版本
- **执行环境**：本地 `.venv`；验收环境 `http://ubuntu:8000`
- **总原则**：先修“口径与写入”，再修“视图与聚合”，最后做“迁移与运维”；每个里程碑带“回退即红”证据。

---

## 0. 执行原则与阶段门

1. 每个里程碑独立提交、独立验证，不跨里程碑合并；
2. 先写失败用例（红），再实现（绿），最后补回归；
3. 任何“历史集合可变”的实现直接判定不通过；
4. 任何用 `0` 伪装“未生成”的实现直接判定不通过；
5. 阶段门：
   - G0：PRD + 本计划批准；
   - G1：M1/M2 出口通过（目标日单行 + 空结果 + 历史不变）；
   - G2：M3/M4 出口通过（冻结集合 + 日视图自洽）；
   - G3：M5 出口通过（周/月/年无伪出池）；
   - G4：M7 迁移 dry-run + 回滚演练通过；
   - G5：全量门禁 + 前端构建通过，可打 `v7.30.0` tag。

---

## 1. T0 前置准备（编码前必须完成）

| 项 | 动作 | 产出 |
| --- | --- | --- |
| T0-1 证据固化 | 保存 ubuntu:8000 的 `/api/view/day/2026-12-04`、`/api/calendar/2026-12-04`、`/api/strategies/execution/results`、`/api/calendar/health` 原始响应 | `docs/evidence/v730-baseline/` |
| T0-2 基线备份 | 备份 `data/holdings`、`data/calendar_strategies.json`、`data/trading_calendar`、`data/scheduler_history.json` | `data/backups/v730-pre/` |
| T0-3 语义确认 | 用 3 个历史日对照 `qresult` 行日期与旧视图，确认外部文件为“信号日”口径 | 对照表（迁移选源依据） |
| T0-4 测试清单 | 列出需更新的既有用例：`test_v724_holdings_effective.py`、`test_v727_calendar_ensure.py`、`test_v727_inherited_state.py`、`test_v492_day_view_fix.py`、`test_v494_prev_trading_day.py`、`test_scheduler.py`、`test_calendar_registry.py` | 更新清单 |
| T0-5 环境 | `.venv` 安装依赖；确认 `data/trading_calendar` 年份缺口 | 环境自检记录 |

---

## 2. M1（7.30.0）写入端：目标日单行 + 空结果 — FR-1 / FR-2

### 2.1 任务分解

| 任务 | 文件/函数 | 说明 |
| --- | --- | --- |
| M1-1 | [strategy_governance.py#L124-L169](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/strategy_governance.py#L124-L169) `_generate_holdings` | 增加 `as_of` 形参，删除内部 `datetime.now()`；数据面板截止 `as_of` |
| M1-2 | [strategy_governance.py#L241-L286](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/strategy_governance.py#L241-L286) `run_once_for_target` | 取末行 → 校验 `last_dt >= signal` → 重标 `target` → 单行落盘 |
| M1-3 | 同上 | 空矩阵/全 0 → 写 0 行 + `empty=true`，不抛错 |
| M1-4 | [strategy_governance.py#L193-L212](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/strategy_governance.py#L193-L212) `_write_holdings_matrix` | 拆出 `_write_single_row` 与 `_write_empty_row`；保留旧函数仅供历史工具 |
| M1-5 | `data/holdings/{D}/_manifest.json` | 每策略 `file/rows/count/empty`，顶层 `target_date/signal_date/generated_at/mode` |
| M1-6 | `.backfilled` 标记 | 仅在真正写出目标日行后写入 |

### 2.2 测试用例

| 用例 | 步骤 | 期望 |
| --- | --- | --- |
| TC-730-1-1 | 构造 as_of=2026-12-03 的矩阵，`run_once_for_target(sid, '2026-12-03', '2026-12-04')` | 文件仅 1 行，行首 `2026-12-04`；manifest `signal_date=2026-12-03` |
| TC-730-1-2 | 矩阵末行 `2026-12-02`，signal=12-03 | 抛错“数据仅到 2026-12-02”，不写文件 |
| TC-730-1-3 | 空矩阵 | 写 0 行 + manifest `empty=true`；不抛错 |
| TC-730-1-4 | 全 0 行矩阵 | 同 TC-1-3 |
| TC-730-1-5 | 连续执行两次 | 第二次原子替换，文件仍 1 行；manifest 时间更新 |
| TC-730-1-6（负向） | 回退 M1-2 重标逻辑 | TC-1-1 必红 |

### 2.3 出口标准

- 目标日文件“目录日期 == 行日期”100%；
- 空结果可被 manifest 识别；
- 新增单测 `tests/test_v730_effective_date.py` 全绿。

---

## 3. M2（7.30.0）解析端：按目录日期读取 + `own_dates` — FR-3

### 3.1 任务分解

| 任务 | 文件/函数 | 说明 |
| --- | --- | --- |
| M2-1 | [data_parser.py#L137-L169](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/data_parser.py#L137-L169) `_merge_overlay_file` | 增加 `dir_date`，只取该行；空结果写空集 |
| M2-2 | [data_parser.py#L171-L221](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/data_parser.py#L171-L221) `_load_engine_overlay` | 传入 `date_dir`；读取 `_manifest.json` 判定 empty |
| M2-3 | `DataParser.__init__` / `reload` | 新增 `self.own_dates`；空结果日期也进 `date_list` |
| M2-4 | [views_aggregator.py#L47-L74](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/views_aggregator.py#L47-L74) `_build_from_parser` | `real_dates = parser.own_dates` |
| M2-5 | `_resolve_holdings_date` | `date in own_dates` 时返回 `date`（即使是空集） |

### 3.2 测试用例

| 用例 | 步骤 | 期望 |
| --- | --- | --- |
| TC-730-2-1 | 构造含 40 行历史的目录文件 | 只有目录日期进入 `holdings_data` |
| TC-730-2-2 | 目录日期为空结果 + manifest | `own_dates` 含该日，`has_own_data=true` |
| TC-730-2-3 | 两个目录都含同一历史行 | 历史行不被任何目录贡献（除自身目录日） |
| TC-730-2-4 | 夜间任务重跑后，历史日集合 | 哈希不变 |
| TC-730-2-5（负向） | 回退 M2-1 全量合并 | TC-2-4 必红 |

### 3.3 出口标准

- 历史日期集合在新增一次夜间产物后不变；
- 空结果不再进入继承态；
- 新增单测 `tests/test_v730_parse_effective.py` 全绿。

---

## 4. M3（7.30.0）冻结集合模块与接口 — FR-4

### 4.1 任务分解

| 任务 | 文件 | 说明 |
| --- | --- | --- |
| M3-1 | 新增 `backend/calendar_sets.py` | `build_sets(date, prev_date, strategies)`、`write_sets()`、`read_sets()`、`list_sets(from,to)`、`recompute()` |
| M3-2 | 写入接线 | 夜间任务/补齐成功后写 `data/calendar_sets/{D}.json` |
| M3-3 | revision | 同日再次写入 → `revision+1`，归档 `{D}.rev{n}.json` |
| M3-4 | API | `GET /api/calendar/sets/{date}`、`GET /api/calendar/sets?from=&to=`、`POST /api/calendar/sets/{date}/recompute`（admin） |
| M3-5 | 读侧切换 | `views_aggregator` 优先读 `calendar_sets`，缺失回退 parser，并打点 `fallback_read=true` |
| M3-6 | 审计 | 重算写 `audit_log`，含操作人/日期/原因 |

### 4.2 测试用例

| 用例 | 步骤 | 期望 |
| --- | --- | --- |
| TC-730-3-1 | 写 2026-12-04 集合 | 文件字段完整，`schema_version=1.0` |
| TC-730-3-2 | 同日重写 | `revision=2`，`rev1` 文件保留 |
| TC-730-3-3 | 读区间 | 按日期升序返回，缺失日返回 `missing` |
| TC-730-3-4 | 非 admin 调 recompute | 403 |
| TC-730-3-5（负向） | 删除集合文件后读视图 | 回退 parser，状态页显示 `fallback_read` |

### 4.3 出口标准

- 冻结集合可写、可读、可重算、可审计；
- 集合内容与日视图四集合 100% 一致；
- 新增单测 `tests/test_v730_calendar_sets.py` 全绿。

---

## 5. M4（7.30.0）日视图四集合与状态机 — FR-5

### 5.1 任务分解

| 任务 | 文件/函数 | 说明 |
| --- | --- | --- |
| M4-1 | [views_aggregator.py#L207-L303](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/views_aggregator.py#L207-L303) `get_day_view` | 改为读冻结集合；返回 `sets/status/prev_date/frozen/revision` |
| M4-2 | [views_aggregator.py#L620-L632](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/views_aggregator.py#L620-L632) | `is_inherited_day` 仅作只读兜底，不再影响四集合 |
| M4-3 | [views.py#L191-L205](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/api/v1/views.py#L191-L205) | 删除“继承日全部 current”硬编码 |
| M4-4 | [views_aggregator.py#L648-L656](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/views_aggregator.py#L648-L656) | 统一使用 `pool_changes_between` |
| M4-5 | `/api/view/status/{date}` | 返回 `fresh/backfilled/empty/missing/non_trading_day/inherited_fallback` |

### 5.2 测试用例

| 用例 | 步骤 | 期望 |
| --- | --- | --- |
| TC-730-4-1 | fresh 日 | `new+current==in_pool`，`total==in_pool+out` |
| TC-730-4-2 | empty 日 | `status=empty`，`sets.new/current/out` 为空数组，`has_own_data=true` |
| TC-730-4-3 | missing 日 | `sets.new/current/out=null`，`can_generate=true`，前端显示 `—` |
| TC-730-4-4 | 继承兜底日 | `status=inherited_fallback`，四集合不参与计算 |
| TC-730-4-5 | 昨日集合重跑夜间任务 | 昨日 `sets` 哈希不变 |
| TC-730-4-6（负向） | 回退 M4-3 | TC-4-4 中 `new` 变成 0，用例必红 |

### 5.3 出口标准

- 交易日 20:30 后 `T+1` 为 `fresh`；
- 空/缺/兜底三态可区分；
- 新增单测 `tests/test_v730_day_view_sets.py` 全绿。

---

## 6. M5（7.30.0）周/月/年重写 — FR-6

### 6.1 任务分解

| 任务 | 文件/函数 | 说明 |
| --- | --- | --- |
| M5-1 | [views_aggregator.py#L163-L205](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/views_aggregator.py#L163-L205) `_aggregate_stocks` | 差集与计数用全量集合；`stocks[:200]` 仅用于展示，返回 `truncated` |
| M5-2 | `get_week_view/month_view/year_view` | 从冻结日集合聚合；期末写 `data/calendar_periods/{view}/{period}.json` |
| M5-3 | `calculate_status` | 用周期全量集合；支持 `current_date` 不在 `all_dates` 时按周期定位 |
| M5-4 | API | 返回 `sets/total/out_total/truncated`；支持 `status/page/page_size` |
| M5-5 | 前端 | 四页签计数来自 `sets`；虚拟滚动分页加载 |

### 6.2 测试用例

| 用例 | 步骤 | 期望 |
| --- | --- | --- |
| TC-730-5-1 | 构造当月 300 只、上月 350 只 | `out_total == |prev − curr|`；`out` 不含当月股票 |
| TC-730-5-2 | 年视图 | `out_total` 不等于“上年 − 200” |
| TC-730-5-3 | 周期并集 vs 日集合 | 逐日并集完全相等 |
| TC-730-5-4 | 上一期未结束时 | 上期快照不被改写 |
| TC-730-5-5（负向） | 回退 M5-1 截断差集 | TC-5-1/5-2 必红 |

### 6.3 出口标准

- 周/月/年无伪出池、无明显漏计；
- 周期快照可复现；
- 新增单测 `tests/test_v730_period_views.py` 全绿。

---

## 7. M6（7.30.0）四池来源与调度校验 — FR-7 / FR-8

### 7.1 任务分解

| 任务 | 文件/函数 | 说明 |
| --- | --- | --- |
| M6-1 | [views_aggregator.py#L333-L368](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/views_aggregator.py#L333-L368) `_strategy_pools` | 增加 `inherited_from/status`；继承池 `in/out=null` |
| M6-2 | [scheduler/_helpers.py#L153-L184](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/scheduler/_helpers.py#L153-L184) `verify_day_ingest` | 严格目标日校验，禁止回退包装成功 |
| M6-3 | [scheduler/_helpers.py#L17-L25](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/scheduler/_helpers.py#L17-L25) `count_holdings_rows` | 改用冻结集合 `in_pool` |
| M6-4 | [scheduler/_strategy_tasks.py#L112-L153](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/scheduler/_strategy_tasks.py#L112-L153) | 补齐未写目标日行 → `failed`，不写 `.backfilled` |
| M6-5 | [scheduler/_helpers.py#L52-L100](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/scheduler/_helpers.py#L52-L100) | 非核心策略空矩阵 → `warning`，不计 `errors` |
| M6-6 | 前端四池卡片 | 来源角标与 `—` |

### 7.2 测试用例

| 用例 | 步骤 | 期望 |
| --- | --- | --- |
| TC-730-6-1 | 模拟 2/4 策略继承 | 继承池 `in_count/out_count=null`，卡片显示 `—` |
| TC-730-6-2 | 目标日缺失 | `strategy_run ok=false`，detail 指明目标日 |
| TC-730-6-3 | 08:45 补齐成功 | 目标日文件 1 行；`backfilled=true` |
| TC-730-6-4 | 08:45 无可生成数据 | `mode=failed`，无 `.backfilled` |
| TC-730-6-5 | 非核心策略空矩阵 | 整批 `ok=true`，`errors=[]` |
| TC-730-6-6 | 执行监控 vs 四池 | 每策略 `held == count` |

### 7.3 出口标准

- 连续 5 个交易日 `strategy_run ok=true`；
- 监控、四池、日视图三处口径一致；
- 新增单测 `tests/test_v730_backfill_verify.py` 全绿。

---

## 8. M7（7.30.0）健康、预计算、前端与迁移 — FR-9 / FR-10 / FR-11 / FR-12

### 8.1 任务分解

| 任务 | 文件 | 说明 |
| --- | --- | --- |
| M7-1 | `data/trading_calendar/{2024,2025,2026}.json` | 预取并落盘；启动自检 |
| M7-2 | [data_parser.py#L514-L562](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/data_parser.py#L514-L562) | 降级时不写缺口告警；返回 `degraded` |
| M7-3 | [calendar_health.py](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/calendar_health.py) | 区分真实缺口与日历降级 |
| M7-4 | [precompute.py#L25-L98](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/backend/precompute.py#L25-L98) | 20:00 批次后置；新增 `calendar_sets` producer；视图读取缓存 |
| M7-5 | [calendar-page.js#L59-L200](file:///d:/MyCoding/QuantCalendar/quant-calendar-dev/frontend/js/components/calendar-page.js#L59-L200) | 四页签计数、三态文案、页脚 revision、四池角标 |
| M7-6 | `scripts/migrate_calendar_sets_v730.py` | `--dry-run/--from/--to/--report/--force` |
| M7-7 | 迁移报告 | 每日来源、冲突、recomputed、缺失清单 |

### 8.2 测试用例

| 用例 | 步骤 | 期望 |
| --- | --- | --- |
| TC-730-7-1 | 补齐三年度日历缓存 | `gap_count=0`，无 `degraded` |
| TC-730-7-2 | 删除 2025 缓存 | 显示“日历降级”，不产生 19 段缺口 |
| TC-730-7-3 | 预计算顺序 | 冻结集合落盘后才跑 20:00 批次 |
| TC-730-7-4 | 迁移 dry-run | 输出每日来源/冲突/缺失，不写盘 |
| TC-730-7-5 | 迁移正式执行 | 698 日全部有集合或 `missing`；抽查 10 日自洽 |
| TC-730-7-6 | 前端三态快照 | fresh/empty/missing 文案与计数正确 |
| TC-730-7-7（负向） | 回退 M7-2 降级逻辑 | TC-7-2 必红 |

### 8.3 出口标准

- 健康无节假日误报；
- 迁移报告可复核、可回滚；
- 前端三态与页脚口径正确；
- 新增单测 `tests/test_v730_health_gaps.py`、`tests/test_v730_migration.py`、前端契约测试全绿。

---

## 9. 测试策略总表

| 层 | 工具 | 覆盖对象 | 里程碑 |
| --- | --- | --- | --- |
| 后端单元 | pytest | 单行落盘、空结果、目录日期解析、冻结集合、周期差集 | M1~M5 |
| 接口 | pytest + TestClient | `/api/view/day`、`/api/view/status`、`/api/calendar/sets`、recompute | M3~M6 |
| 迁移 | pytest + 脚本 | dry-run、选源、冲突、回滚 | M7 |
| 源码守卫 | pytest 读源码 | 禁止 `stocks[:200]` 参与差集、禁止继承日强制 current | M4/M5 |
| 前端单元 | Node 直跑 `.test.js` | 四页签计数、三态文案、页脚 revision | M7 |
| 集成 | pytest | T 日生成 → T+1 可见 → T+1 夜间不改 T+1 | M1/M4 |
| e2e | Playwright（Chromium） | 日/周/月/年四态与空/缺/兜底 | M5/M7 |
| 性能 | 现有 perf smoke | 年视图 P95 不劣化（分页前后对比） | M5 |

### 9.1 关键旅程（每个批次出口必跑）

1. 12-03 20:00 生成 → 12-04 09:15 打开日历：今日 `fresh`，四集合与四页签一致。
2. 12-04 20:00 生成 → 12-04 集合不变，12-05 变为 `fresh`。
3. 空仓日：显示“当日无入选（已生成）”，四页签均为 0。
4. 缺失日：显示“待生成”，四页签为 `—`，一键生成后变 `fresh`。
5. 周/月/年切换：无伪出池，计数与日集合并集一致。
6. 管理员重算昨日：产生 revision，视图与集合文件同步，审计有记录。

---

## 10. 回归范围与执行命令

### 10.1 每次提交（本地）

```powershell
# 1) lint
.venv\Scripts\python.exe -m ruff check backend/ --select=E,F,W --ignore=E501

# 2) 全量（不含 e2e）
.venv\Scripts\python.exe -m pytest tests/ -q -m "not e2e"

# 3) 覆盖率门禁
.venv\Scripts\python.exe -m pytest tests/ -q -m "not e2e" --cov=backend --cov-fail-under=40

# 4) v7.30 专项
.venv\Scripts\python.exe -m pytest tests/test_v730_effective_date.py -q
.venv\Scripts\python.exe -m pytest tests/test_v730_parse_effective.py -q
.venv\Scripts\python.exe -m pytest tests/test_v730_calendar_sets.py -q
.venv\Scripts\python.exe -m pytest tests/test_v730_day_view_sets.py -q
.venv\Scripts\python.exe -m pytest tests/test_v730_period_views.py -q
.venv\Scripts\python.exe -m pytest tests/test_v730_backfill_verify.py -q
.venv\Scripts\python.exe -m pytest tests/test_v730_health_gaps.py -q
.venv\Scripts\python.exe -m pytest tests/test_v730_migration.py -q
```

### 10.2 每个批次出口

```powershell
cd frontend
npm run build
cd ..
.venv\Scripts\python.exe scripts/report_bundle_size.py --check
bash scripts/local-ci-gate.sh
```

### 10.3 门禁口径

| 门禁 | 通过标准 |
| --- | --- |
| unit | `0 failed`，不低于 v7.28 基线 |
| coverage | ≥40%；`calendar_sets.py` ≥70%、`views_aggregator.py` 不低于基线 |
| 新增专项 | 本计划 M1~M7 标注用例全部通过 |
| 负向校验 | 每个修复类任务均有“回退即红”证据 |
| 前端指纹 | 模板变更后重建并通过 |
| 版本一致性 | `APP_VERSION/tag/README/HANDOVER` 均为 `7.30.0` |

---

## 11. 验收清单（对应 PRD FR）

| FR | 验收要点 | 用例 |
| --- | --- | --- |
| FR-1 | 目录日期 == 行日期；manifest 完整；陈旧数据拒写 | TC-730-1-1~6 |
| FR-2 | 空结果可识别、可展示 | TC-730-1-3/4、TC-730-4-2 |
| FR-3 | 只认目录日期、历史不变、`own_dates` | TC-730-2-1~5 |
| FR-4 | 冻结、revision、audit、接口 | TC-730-3-1~5 |
| FR-5 | 四集合自洽、三态可区分、去继承平铺 | TC-730-4-1~6 |
| FR-6 | 周/月/年无伪出池、周期快照 | TC-730-5-1~5 |
| FR-7 | 四池来源与 `—` | TC-730-6-1 |
| FR-8 | 严格校验、补齐真实生效、失败口径 | TC-730-6-2~6 |
| FR-9 | 日历缓存、降级可见、无节假日误报 | TC-730-7-1~3 |
| FR-10 | 预计算顺序与接线 | TC-730-7-3 |
| FR-11 | 前端三态、页脚、四池角标 | TC-730-7-6 |
| FR-12 | 迁移 dry-run、正式执行、可回滚 | TC-730-7-4~5 |

---

## 12. 数据与口径迁移手册

### 12.1 备份

```powershell
$ts = Get-Date -Format 'yyyyMMdd_HHmmss'
New-Item -ItemType Directory -Force "data/backups/v730-pre-$ts" | Out-Null
Copy-Item data/holdings "data/backups/v730-pre-$ts/holdings" -Recurse
Copy-Item data/trading_calendar "data/backups/v730-pre-$ts/trading_calendar" -Recurse
Copy-Item data/scheduler_history.json "data/backups/v730-pre-$ts/" -ErrorAction SilentlyContinue
```

### 12.2 交易日历缓存

```powershell
# dry-run：确认缺失年份
.venv\Scripts\python.exe scripts/prefetch_trading_calendar.py --years 2024,2025,2026 --dry-run
# 正式落盘
.venv\Scripts\python.exe scripts/prefetch_trading_calendar.py --years 2024,2025,2026
```

### 12.3 历史冻结集合迁移

```powershell
# dry-run：输出每日来源/冲突/缺失，不写盘
.venv\Scripts\python.exe scripts/migrate_calendar_sets_v730.py --from 2024-01-02 --to 2026-12-04 --dry-run --report reports/v730-migration-dryrun.json

# 正式执行（自动备份 calendar_sets）
.venv\Scripts\python.exe scripts/migrate_calendar_sets_v730.py --from 2024-01-02 --to 2026-12-04 --report reports/v730-migration.json

# 复核
.venv\Scripts\python.exe scripts/verify_calendar_sets_v730.py --from 2024-01-02 --to 2026-12-04
```

### 12.4 验收核对（ubuntu:8000）

```powershell
# 1) 目标日可见
curl.exe -s "http://ubuntu:8000/api/view/day/2026-12-05" -H "Authorization: Bearer <token>"

# 2) 历史不变：迁移后与迁移前 10 个日集合哈希对比
curl.exe -s "http://ubuntu:8000/api/calendar/sets/2026-12-03" -H "Authorization: Bearer <token>"

# 3) 健康
curl.exe -s "http://ubuntu:8000/api/calendar/health" -H "Authorization: Bearer <token>"
```

---

## 13. 风险与回滚

### 13.1 代码回滚

- 保留 `CALENDAR_SETS_ENABLED` 开关：关闭时 `views_aggregator` 回退 parser 旧路径；
- 保留 `calendar_sets` 文件不删，回滚后仍可作为审计依据；
- 每个里程碑独立提交，可按 commit 粒度回滚。

### 13.2 数据回滚

```powershell
# 停服后恢复
Copy-Item "data/backups/v730-pre-<ts>/holdings" "data/holdings" -Recurse -Force
Remove-Item data/calendar_sets -Recurse -Force -ErrorAction SilentlyContinue
```

### 13.3 发布回滚

- tag `v7.30.0` 发布失败 → 回退到上一 tag，恢复数据备份，清理 Service Worker 缓存；
- 回滚后必须验证：`/api/view/day/{T-1}` 仍可读、`strategy_run` 不报错、前端可加载。

---

## 14. 提交拆分与版本治理

| 提交 | 范围 | 前缀 |
| --- | --- | --- |
| C1 | M1 写入端单行 + 空结果 + manifest | `feat(calendar): v7.30 FR-1/FR-2 目标日单行落盘` |
| C2 | M2 解析按目录日期 + `own_dates` | `fix(calendar): v7.30 FR-3 按生效日解析` |
| C3 | M3 冻结集合模块 + 接口 | `feat(calendar): v7.30 FR-4 calendar_sets` |
| C4 | M4 日视图四集合与状态机 | `fix(calendar): v7.30 FR-5 四集合口径` |
| C5 | M5 周/月/年重写 | `fix(calendar): v7.30 FR-6 周期视图去截断` |
| C6 | M6 四池来源与调度校验 | `fix(scheduler): v7.30 FR-7/FR-8 校验与来源` |
| C7 | M7 健康、预计算、前端、迁移 | `chore(release): v7.30 FR-9~FR-12 收口` |

- 版本号统一 `7.30.0`；
- GitHub Actions 仅 `v*` tag/手动触发；GitLab CI 覆盖 MR 与 `feat/*`；
- 发布前执行版本一致性校验（`APP_VERSION/package/README/HANDOVER`）。

---

## 15. 启动顺序（批准后执行，逐步回报）

1. 完成 T0 证据固化与备份；
2. 执行 M1 → 回报“目标日单行 + 空结果”验证结果；
3. 执行 M2 → 回报“历史不变”哈希对比；
4. 执行 M3/M4 → 回报冻结集合与日视图一致性；
5. 执行 M5 → 回报周/月/年伪出池消除证据；
6. 执行 M6 → 回报连续 5 日任务成功率与监控一致性；
7. 执行 M7 迁移 dry-run → 提交迁移报告评审；
8. 正式迁移 + 全量回归 + 构建 → 部署 ops/ubuntu，等待人工核对；
9. 核对通过后打 `v7.30.0` tag 并走发布流水线。

---

## 16. 备注

- 本计划不修改四大主策略信号逻辑；
- 所有“待生成/空仓/缺失”文案以 PRD 第 4 节状态机为准；
- 历史迁移属于一次性动作，执行前必须完成 dry-run 与备份；
- 任何“用 0 表示未生成”“用截断列表算差集”“夜间覆盖历史”的实现均视为验收不通过。
