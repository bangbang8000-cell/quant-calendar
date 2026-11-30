# 开发 & 测试计划 — 量化日历 v7.27.0「择时矩阵 · 配置抽屉 · 日历入池」

- **对应 PRD**：`docs/PRD-7.27.0-择时矩阵与日历入池修复.md`
- **基线**：`quant-calendar-dev` HEAD `fcd82126`（v7.26.0）
- **评估报告**：`QuantCalendar-v7.26-需求评估报告-择时矩阵与日历入池.md`
- **执行方式**：按里程碑顺序推进；每个里程碑出口全部通过后再进入下一个；中间无需询问，全部完成后统一提交人工审核（沿用 7.X 迭代习惯）。

---

## 0. 执行原则与阶段门

1. **先证据后改动**：每个 FR 先补失败用例（红），再改代码（绿）。
2. **单一事实来源**：交易日判断只允许走 `trading_calendar`；禁止新增 weekday 判断。
3. **幂等与原子写**：持仓产物沿用临时文件 + `os.replace` 原子替换。
4. **不追溯历史**：历史持仓 CSV 不改写；继承/缺失只修读取层。
5. **模板改动同步指纹**：前端字符串模板改动后必须重建行为指纹。
6. **阶段门**：
   - M1/M2 出口 → A 批可先行合入；
   - M3 出口 → B 批；
   - M4 出口 → C 批；
   - M5/M6/M7 出口 → D 批；
   - 全量回归 + 体积门禁 + ops 部署 + 线上验证 → 收口。

---

## 1. T0 前置准备（编码前必须完成）

| ID | 任务 | 产出 |
|---|---|---|
| T-727-0-1 | 固化基线：跑一次全量测试并保存日志 | `tmp_727_baseline.log`，确认 0 failed |
| T-727-0-2 | 备份 ops 数据：`data/holdings`、`data/scheduler_history.json`、`data/freshness.json` | `backups/v7.27.0-pre/` |
| T-727-0-3 | 记录线上证据：`/api/view/day/2026-11-30`、`/api/view/status/2026-11-30`、调度历史 | `docs/evidence-727/`（或报告附录） |
| T-727-0-4 | 确认 tushare/akshare 交易日历可用性；不可用则记录降级预案 | 环境说明 |
| T-727-0-5 | 建立新测试文件骨架（空用例占位） | 4 个新增测试文件 |

**出口**：基线与备份完成；线上证据留存；新增测试文件可被 pytest 收集。

---

## 2. M1（7.27.0）择时矩阵单列加宽 — FR-1

### 2.1 任务分解

| ID | 任务 | 文件 |
|---|---|---|
| T-727-1-1 | 「标的」列 140→168，保留 `fixed="left"` | `frontend/js/components/overlay-radar.js` |
| T-727-1-2 | 策略列 `min-width` 68→62；平均仓位 84→76 | 同上 |
| T-727-1-3 | 名称 span 增加 `:title`；代码/名称间距 8→6 | 同上 |
| T-727-1-4 | 矩阵表 `nowrap`、单元格 padding 4~6px、名称省略号 | `frontend/css/components.css` |
| T-727-1-5 | 同步更新静态断言 | `tests/test_v719_timing_matrix.py` |
| T-727-1-6 | 前端构建 + 视觉核对 | `frontend` |

### 2.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-727-1-1 | 静态：模板含 `width="168"`、`min-width="62"`、`width="76"` | 通过 |
| TC-727-1-2 | 静态：CSS 含 `.qc711-matrix-table .cell { white-space: nowrap; }` | 通过 |
| TC-727-1-3 | 浏览器 1440/1280/1024：代码与名称同一行（`offsetTop` 相同） | 通过 |
| TC-727-1-4 | 浏览器：8 个策略列标签不换行 | 通过 |
| TC-727-1-5 | 浏览器：1024 以上 el-table `scrollWidth <= clientWidth` | 通过 |
| TC-727-1-6 | 回归：排序、仅看有信号、图例、悬浮球避让 | 行为不变 |

### 2.3 出口标准

- 静态测试与 4 档浏览器测量全部通过。
- 矩阵无横向溢出（1024 以上）。
- 现有 `test_frontend_matrix_v713.py` 与 `test_v719_timing_matrix.py` 全绿。

---

## 3. M2（7.27.0）配置抽屉菜单栏下方定位 — FR-2

### 3.1 任务分解

| ID | 任务 | 文件 |
|---|---|---|
| T-727-2-1 | AI 抽屉加 `append-to-body`、`class`、`modal-class` | `frontend/js/components/system/view-part1.js` |
| T-727-2-2 | 数据源抽屉加同样属性 | `frontend/js/components/system/view-part2.js` |
| T-727-2-3 | 新增 `--qc-drawer-top` 与 `.qc-config-drawer*` 规则 | `frontend/css/app.css` |
| T-727-2-4 | 移动端断点覆盖 | 同上 |
| T-727-2-5 | 新增静态门禁 | `tests/test_v727_drawer_offset.py` |
| T-727-2-6 | 若结构断言受影响，更新配置表测试 | `tests/test_v726_config_tables.py` |

### 3.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-727-2-1 | 静态：两个抽屉均含 `append-to-body` 与 `qc-config-drawer` | 通过 |
| TC-727-2-2 | 静态：CSS 含 `--qc-drawer-top`、overlay 与 height calc | 通过 |
| TC-727-2-3 | 浏览器 1440：抽屉标题完整可见，top ≥ 菜单栏 bottom | 通过 |
| TC-727-2-4 | 浏览器 1280/768：同上 | 通过 |
| TC-727-2-5 | 回归：密钥掩码、显示/隐藏、测试连接、保存 | 行为不变 |
| TC-727-2-6 | 回归：导航三形态（subnav/tree/toptab）下抽屉均不被遮挡 | 通过 |

### 3.3 出口标准

- 两个抽屉在三档视口、三种导航形态下均完整显示。
- 配置表相关测试全绿。
- 行为指纹重建通过。

---

## 4. M3（7.27.0）交易日历按年预取 — FR-3

### 4.1 任务分解

| ID | 任务 | 文件 |
|---|---|---|
| T-727-3-1 | 新建 `trading_calendar.py`：缓存读写、年度预取、降级 | `backend/trading_calendar.py` |
| T-727-3-2 | 缓存 schema 与路径 `data/trading_calendar/{YYYY}.json` | 同上 |
| T-727-3-3 | `stock_calendar.py` 改为薄封装（保留函数名） | `backend/stock_calendar.py` |
| T-727-3-4 | 启动时确保当前年 + 下一年缓存 | `backend/main_new.py` 或启动钩子 |
| T-727-3-5 | 状态接口暴露日历健康 | `api/v1/system.py` / `_core_health.py` |
| T-727-3-6 | 单元测试（含 2026 国庆窗口、降级、缓存命中） | `tests/test_v727_trading_calendar.py` |

### 4.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-727-3-1 | 构造缓存文件，重复调用 `is_trade_day` | 零网络，结果正确 |
| TC-727-3-2 | 2026-10-01~10-07 | 全部非交易日 |
| TC-727-3-3 | `next_trade_day('2026-09-30')` | `2026-10-08` |
| TC-727-3-4 | `prev_trade_day('2026-10-08')` | `2026-09-30` |
| TC-727-3-5 | 数据源抛错 | `degraded=true`，结果仍可返回 |
| TC-727-3-6 | 跨年 | 12 月启动自动预取下一年 |
| TC-727-3-7 | 缓存损坏 | 重新预取，不抛未捕获异常 |

### 4.3 出口标准

- 上述单元测试全绿；`trading_calendar.py` 覆盖率 ≥70%。
- 现有 `test_v724_holdings_effective.py` 的 next/prev 断言仍通过。
- 启动日志可见日历来源与年份。

---

## 5. M4（7.27.0）调度时序、非交易日跳过与开盘前补齐 — FR-4

### 5.1 任务分解

| ID | 任务 | 文件 |
|---|---|---|
| T-727-4-1 | `run_once_for_target(sid, signal_date, target_date, backfill)` | `backend/strategy_governance.py` |
| T-727-4-2 | `run_once` 委托到新函数，保持兼容 | 同上 |
| T-727-4-3 | `run_strategy_once(mode="nightly"|"backfill")` | `backend/scheduler/__init__.py` |
| T-727-4-4 | 非交易日直接跳过，不校验/不记失败 | `backend/scheduler/_core.py` |
| T-727-4-5 | 新增 `ensure_holdings_for(date)`：缺失判定 + 补生成 + 幂等 | `backend/scheduler/_helpers.py` |
| T-727-4-6 | 新增开盘前补齐任务（默认 08:45，可配置） | `backend/scheduler/_core.py` |
| T-727-4-7 | 变体空矩阵 warning / 主策略 0 行 error 分级 | `backend/scheduler/_core.py` |
| T-727-4-8 | 单元/集成测试 | `tests/test_v727_calendar_ensure.py` |

### 5.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-727-4-1 | 周五 20:00 夜间任务 | 写入 `next_trade_day(周五)=周一` |
| TC-727-4-2 | 周六/周日 20:00 | 不执行、不记失败、不建目录 |
| TC-727-4-3 | 周一无自有持仓，08:45 补齐 | `signal=周五`、`target=周一`、写成功 |
| TC-727-4-4 | 周一已有持仓，再次补齐 | `noop`，不重复写 |
| TC-727-4-5 | 节前 9/30 失败，10/8 补齐 | `signal=9/30`、`target=10/8` |
| TC-727-4-6 | 非交易日调用补齐 | 直接跳过 |
| TC-727-4-7 | 变体空矩阵 | 整批不失败，warning |
| TC-727-4-8 | 主策略 0 行 | 失败 + 通知铃铛 |
| TC-727-4-9 | 并发/重复触发补齐 | 原子写，无半截文件 |

### 5.3 出口标准

- 上述用例全绿；补齐逻辑幂等。
- 调度历史中周末不再出现 `strategy_run success=false`。
- 连续 3 个交易日夜间任务后，目标日均有自有持仓。

---

## 6. M5（7.27.0）继承/缺失判定与手动生成 — FR-5

### 6.1 任务分解

| ID | 任务 | 文件 |
|---|---|---|
| T-727-5-1 | `ViewsAggregator.real_dates` + provenance 判定 | `backend/views_aggregator.py` |
| T-727-5-2 | 日视图返回 `has_own_data/data_missing/backfilled` | 同上 |
| T-727-5-3 | `/api/view/status` 状态枚举与 `can_generate` | `backend/api/v1/views.py` |
| T-727-5-4 | `/api/view/generate-today` 写当日、返回 mode | 同上 |
| T-727-5-5 | `focus_list` 等调用方适配 | `backend/focus_list.py` |
| T-727-5-6 | 继承/缺失状态测试 | `tests/test_v727_inherited_state.py` |

### 6.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-727-5-1 | 自有数据日、集合与上一日相同 | `data_inherited=false`，`new=0` 为真实 0 |
| TC-727-5-2 | 非自有数据日、有上一日 | `data_inherited=true`，`inherited_from` 正确 |
| TC-727-5-3 | 交易日、无数据、无法继承 | `data_missing=true`，status=`not_generated` |
| TC-727-5-4 | `/api/view/status` 继承日 | `status=inherited`、`can_generate=true` |
| TC-727-5-5 | 手动生成继承日 | `mode=backfill`、`target=今日`；生成后 `has_own_data=true` |
| TC-727-5-6 | 手动生成自有数据日 | `mode=noop` |
| TC-727-5-7 | focus_list 继承日 | 不结算，行为与改动前一致 |

### 6.3 出口标准

- 接口测试全绿；继承日不再出现 `status=ok`。
- 手动生成后当日 `new/out` 与上一交易日对比正确。
- `test_focus_roster_base.py`、`test_v494_prev_trading_day.py` 通过。

---

## 7. M6（7.27.0）前端待生成态与一键生成 — FR-6

### 7.1 任务分解

| ID | 任务 | 文件 |
|---|---|---|
| T-727-6-1 | `statusCounts` 增加 pending 语义，继承/缺失日显示「—」 | `frontend/js/stock-pool.js` |
| T-727-6-2 | 状态标签、统计卡、提示条、按钮 | `frontend/js/components/calendar-page.js` |
| T-727-6-3 | 生成成功后的自动刷新与提示 | `frontend/js/app-logic/data.js` |
| T-727-6-4 | 五套 i18n 文案 | `frontend/js/locales/*.js` |
| T-727-6-5 | 前端单元/静态测试 | `tests/` 相关 |

### 7.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-727-6-1 | 继承日打开日历 | 新入池显示「—/待生成」，提示沿用日期 |
| TC-727-6-2 | 点击「立即生成今日持仓」 | 生成中 loading，完成后当日变为自有数据日 |
| TC-727-6-3 | 非交易日 | 显示「非交易日」，无生成按钮 |
| TC-727-6-4 | i18n 五套 | 无缺词 |
| TC-727-6-5 | 回归：四态标签切换、搜索、策略筛选 | 行为不变 |

### 7.3 出口标准

- 前端测试与 i18n 守卫通过。
- 浏览器验证继承日不再显示误导性 0。
- 行为指纹重建通过。

---

## 8. M7（7.27.0）健康与告警 — FR-7

### 8.1 任务分解

| ID | 任务 | 文件 |
|---|---|---|
| T-727-7-1 | 健康详情新增交易日历项 | `api/v1/system.py`、`scheduler/_core_health.py` |
| T-727-7-2 | 夜间 0 行 → 通知铃铛 | `backend/notifications.py`（或既有通知模块） |
| T-727-7-3 | 补齐失败 → 通知铃铛 + 执行看板 | `scheduler/_core.py` |
| T-727-7-4 | 周末跳过不计入失败率 | `scheduler/_records.py` |
| T-727-7-5 | 测试 | 对应测试文件 |

### 8.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-727-7-1 | 系统状态页 | 显示日历来源、覆盖年份、降级状态 |
| TC-727-7-2 | 构造夜间 0 行 | 通知铃铛出现告警，无页面顶部横幅 |
| TC-727-7-3 | 构造补齐失败 | 通知铃铛 + 执行看板记录 |
| TC-727-7-4 | 周末跳过 | 成功率统计不含跳过 |

### 8.3 出口标准

- 健康项可见；通知铃铛可复现；失败率口径正确。

---

## 9. 测试策略总表

| 层 | 工具 | 覆盖对象 | 里程碑 |
|---|---|---|---|
| 后端单元 | pytest | 交易日历、补齐、幂等、provenance、状态枚举 | M3~M5 |
| 接口 | pytest + TestClient | `/api/view/day`、`/api/view/status`、`/api/view/generate-today` | M5 |
| 前端单元 | Node 直跑 `.test.js` | 矩阵列宽、待生成态、按钮状态 | M1、M6 |
| 源码守卫 | pytest 读源码 | 抽屉偏移、nowrap、无 weekday 新增 | M1、M2、M3 |
| 集成 | pytest | 周五→周一、节前→节后、漏跑补齐 | M4 |
| e2e | Playwright（Chromium） | 矩阵四档、抽屉三档、日历继承/生成闭环 | M1、M2、M6 |
| 性能 | 现有 perf smoke | 日历接口 P95 不劣化 | 收口 |

### 9.1 关键旅程（每个批次出口必跑）

1. 概览 → 择时雷达 → 矩阵：代码/名称单行，8 策略列不换行。
2. 平台设置 → AI服务 → 编辑 / 数据源 → 编辑：抽屉标题完整，菜单栏可见。
3. 日历 → 周一/节后首日：显示真实入池；缺失时「立即生成」→ 生成后计数正确。
4. 周末 20:00：无失败记录；周一 08:45：自动补齐。
5. 手动生成后强刷：数据不丢、提示正确。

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

# 4) 专项
.venv\Scripts\python.exe -m pytest tests/test_v727_trading_calendar.py -q
.venv\Scripts\python.exe -m pytest tests/test_v727_calendar_ensure.py -q
.venv\Scripts\python.exe -m pytest tests/test_v727_inherited_state.py -q
.venv\Scripts\python.exe -m pytest tests/test_v727_drawer_offset.py -q
.venv\Scripts\python.exe -m pytest tests/test_v719_timing_matrix.py -q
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
|---|---|
| unit | `0 failed`，不低于 v7.26 基线 |
| coverage | ≥40%；`trading_calendar.py` ≥70% |
| split-parity / rbac / pit / perf / version | 保持通过 |
| 新增专项 | 本计划 M1~M7 标注「新增」用例全部通过 |
| 负向校验 | 每个修复类任务均有「回退即红」证据 |
| 前端指纹 | 模板变更后重建并通过 |

---

## 11. 验收清单（对应 PRD FR）

| FR | 验收要点 | 用例 |
|---|---|---|
| FR-1 | 标的单行、策略列不换行、无横向溢出 | TC-727-1-1~6 |
| FR-2 | 抽屉标题完整、菜单栏不被遮挡 | TC-727-2-1~6 |
| FR-3 | 国庆窗口、缓存命中、降级可见 | TC-727-3-1~7 |
| FR-4 | 周五→周一、周末跳过、漏跑补齐、幂等、节后首日 | TC-727-4-1~9 |
| FR-5 | 继承 provenance、状态枚举、手动写当日 | TC-727-5-1~7 |
| FR-6 | 待生成不显示 0、一键生成后刷新 | TC-727-6-1~5 |
| FR-7 | 健康项、通知铃铛、失败率口径 | TC-727-7-1~4 |

---

## 12. 数据与口径迁移手册

### 12.1 交易日期缓存

```powershell
# 备份
Copy-Item data\trading_calendar backups\v7.27.0-pre\trading_calendar -Recurse -ErrorAction SilentlyContinue

# dry-run：确认当前年/下一年缓存
Get-ChildItem data\trading_calendar

# 强制刷新（管理入口或脚本）
.venv\Scripts\python.exe -c "import sys; sys.path.insert(0,'backend'); import trading_calendar as t; print(t.ensure_year(2026, force=True)); print(t.status())"
```

### 12.2 历史缺失日补齐

```powershell
# 只读核对：确认 2026-11-30 当前为继承
curl.exe "http://127.0.0.1:8000/api/view/day/2026-11-30?status=all"
curl.exe "http://127.0.0.1:8000/api/view/status/2026-11-30"

# 补齐（管理员）
curl.exe -X POST "http://127.0.0.1:8000/api/view/generate-today" -H "Authorization: Bearer <token>"

# 复核：has_own_data=true、data_inherited=false、new/out 非继承
```

### 12.3 持仓目录

- 不移动、不删除历史 `data/holdings/{date}`。
- 补齐只新增缺失目标日目录，沿用原子写。
- 非交易日历史目录（若存在）只做只读标记，不纳入聚合器日期（由真实日期集合控制）。

---

## 13. 风险与回滚

### 13.1 代码回滚

- 分支/提交按里程碑拆分，任一里程碑可单独 revert。
- 新模块 `trading_calendar.py` 可独立回退到 `stock_calendar` 原实现。

### 13.2 数据回滚

- 新增 `data/trading_calendar/*.json` 可安全删除，下次启动重建。
- 补齐写入的持仓目录：保留，不回滚（属于正确数据）；如需回滚，删除对应目标日目录并 reload。

### 13.3 发布回滚

- 保留上一版本 `frontend/dist` 与 backend 备份。
- 回滚后 `parser.reload()` + `views_aggregator.reload()`。
- 开盘前补齐任务可通过配置关闭，避免回滚后仍自动写入。

---

## 14. 提交拆分与版本治理

| 提交 | 内容 | 版本 |
|---|---|---|
| C1 | FR-1 矩阵 + FR-2 抽屉 + 测试 | 7.27.0 内部 |
| C2 | FR-3 交易日历 + 测试 | 7.27.0 内部 |
| C3 | FR-4 调度与补齐 + 测试 | 7.27.0 内部 |
| C4 | FR-5 继承/缺失 + 接口 + 测试 | 7.27.0 内部 |
| C5 | FR-6 前端 + FR-7 健康 + 指纹重建 | 7.27.0 |
| C6 | 版本一致性 + 构建 + 部署 + 线上验证 | v7.27.0 |

版本一致性覆盖：`frontend/package.json`、`backend` 版本常量、README、HANDOVER。

---

## 15. 启动顺序（批准后执行，逐步回报）

1. 执行 T0 基线与备份。
2. M1 + M2 编码、测试、构建；出口验证。
3. M3 交易日历编码与单测；出口验证。
4. M4 调度/补齐编码与集成测试；出口验证。
5. M5 继承/状态接口编码与接口测试；出口验证。
6. M6 前端待生成态 + M7 健康告警；出口验证。
7. 全量回归 + 覆盖率 + 体积门禁 + 指纹重建。
8. 版本号同步、前端构建、ops 部署、线上补数据与验证。
9. 汇总提交人工审核（含验证证据、截图/接口结果、回滚说明）。

---

## 16. 备注

- 本计划与 PRD 一并审批；审批通过前不写业务代码。
- 浏览器截图在当前环境不可用时，以 DOM 测量值 + 接口返回作为验收证据。
- 任何里程碑出现阻塞，先回报根因与替代方案，不跳过阶段门。
