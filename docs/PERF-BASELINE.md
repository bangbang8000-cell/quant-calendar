# 性能基线 — 热点端点与计算（v7.42 / FR-PF-E01）

> 状态：v7.42 汇总（2026-12-17）。口径：**上限来自既有 CI 测试常量**，不在本文另造数字。
> 权威来源：`tests/test_perf_hot_apis_611.py`（P95 门禁）、`tests/test_bundle_budget_v534.py`（体积门禁）。
> 本文只做清单化，数字变更须先改测试常量，再同步本文。

## 1 热点计算 P95（CI 门禁已覆盖）

来源：`tests/test_perf_hot_apis_611.py`，统一上限 `P95_LIMIT_MS = 800`。

| 热点 | 测试 | 上限 | 门禁 |
|---|---|---|---|
| 结构化解析 | `test_eval_struct_p95` | 800ms | CI 自动 |
| 归因趋势 | `test_attribution_trend_p95` | 800ms | CI 自动 |
| 批量导入解析 | `test_import_parse_p95` | 800ms | CI 自动 |
| 短线梯队计数 | `test_shortterm_ladder_p95` | 800ms | CI 自动 |
| 短线梯队缺口 | `test_ladder_gap` | 800ms | CI 自动 |
| 数据源列映射 | `test_datasource_column_mapping_p95` | 800ms | CI 自动 |
| AI 内置评估 | `test_ai_builtin_eval_p95` | 800ms | CI 自动 |

> P95 采集方式见测试内 `_p95()`；退化到上限即 CI 失败。

## 2 首屏体积

来源：`tests/test_bundle_budget_v534.py:52`。

| 项 | 值 |
|---|---|
| 首屏源码 JS 上限 | 1,400,000 B |
| 实测（2026-12-17） | 1,384,845 B |
| 余量 | 15,155 B |

> `app-logic.js` 单文件上限 104 KB；全量 dist 由 `scripts/report_bundle_size.py --gate` 兜底。
> 余量较紧，新面板须走按需 import / 路由分包（见 PRD FR-PF-A01，列为后续专项）。

## 3 缓存策略（E03 核实结论）

| 缓存类型 | 实现 | 适用 | 结论 |
|---|---|---|---|
| 业务数据缓存（TTL + 数据版本失效） | `backend/cache.py` + `backend/ttl_cache.py` | 行情/研究/形态等 | 单一来源，保持 |
| 纯函数计算缓存 | `functools.lru_cache`（`search.py:_pinyin_initials`） | 拼音首字母等无失效语义的计算 | **合理，不收口**（无 TTL/版本语义，强行改反增复杂度） |

## 4 索引

`test_key_tables_have_indexes`（`test_perf_hot_apis_611.py:105`）已覆盖关键表索引检查，CI 自动。

## 5 降级项

| FR | 结论 | 理由 |
|---|---|---|
| FR-PF-E04 慢查询日志 | 降级：未新增 | 需真实数据量的 DuckDB 才能测出慢查询；当前 DWH 表 0 行；索引门禁已覆盖结构层面 |

## 6 请求级分层 SLO（v7.50 / FR-750-E01）

> 权威来源：`tests/test_perf_request_slo.py` 顶部常量。**本文只做清单化**：数字变更须先改测试常量，再同步本文；`test_thresholds_sync_with_baseline` 拦截不同步。
> 全部阈值为**建议目标，待 POC 校准**，不是已实测达标值。

| 分层 | 阈值 | 口径 |
|---|---|---|
| 纯本地读 | P95 ≤ 1000ms | path 归类 `local_read` |
| 含外部数据源 warm | P95 ≤ 2000ms | path 归类 `warm_external` |
| 冷启动 / 降级态 | 单列，强制标 `degraded` | 不计入 warm 硬断言，仅计数与 P95 报告 |
| 单样本硬上限（warm） | time > 8000ms 且未标 `degraded` 即违规 | 全局规则，命中即门禁红 |

### 6.1 慢路径清单

| path | 分层 | warm P95 上限 | 证据来源 |
|---|---|---|---|
| `/api/market/merrill-clock/correction` | 纯本地读 | 1000ms | 历史 `logs/app.log.2026-12-08` 有该 path 的 9s 级 `[req]` 记录 |
| `/api/portfolio/network/preview` | 外部数据源 warm | 2000ms | 历史 `[req]` 日志 9s 级记录 |
| `/api/market/overview` | 外部数据源 warm | 2000ms | 历史 `[req]` 日志 7s / 14s / 38s 级记录 |

> 根因未证实前**不改 correction 端点逻辑**（属 7.51 FR-751-E03 phase 日志前置）。

### 6.2 样本来源与 CI 口径

| 场景 | 样本来源 | 标注 |
|---|---|---|
| 存在 `logs/app.log` / `logs/app.json.log` 的 `[req]` 行 | 真实日志按 path 聚合 P95 | `real:logs/...` |
| CI 无真实 `[req]` 行（当前即此场景） | 内嵌 SYNTHETIC warm 样本集 | `fixture:SYNTHETIC-warm-set(NOT-real-measurement)`：**仅验证门禁逻辑本身，不冒充实测** |
| 聚合链路取证 | 当前无 `[req]` 时回退历史轮转日志 `app.log.*` 按 path 聚合 P95 | 标注 `rotated historical, NOT current`，只证明链路可用，**不计入达标结论** |
| 负向验证（TC-750-E-02） | 注入 1 条 `time=9000ms` 且无 degraded 的样本 | 主门禁必须红 |

> 结构化日志 `app.json.log` 的 `message` 字段兼容解析；真实 `[req]` 行当前不携带 `degraded` 字段，故"未标 degraded"按 `degraded != true` 判定。
> 历史轮转日志中的 30s / 48s 存量慢样本为已知项，本 FR 不粉饰、不改业务端点；warm 提速由 7.51 的 FR-751-E01/E02 承担。

## 7 v7.51 提速实现阈值与护栏（FR-751-E01/E02/E03/I01）

> 权威来源：`backend/api/v1/market.py`（OVERVIEW_CACHE_TTL_SEC）、`backend/api/v1/portfolio.py`（QUOTE_SNAPSHOT_TTL_SEC）、
> `backend/realtime_quotes.py`（DEGRADE_TOTAL_BUDGET_S）、`tests/test_perf_751_*.py`（WARM_P95_LIMIT_MS / TOTAL_BUDGET_MS）。
> 本文只做清单化；数字变更须先改代码常量与测试，再同步本文。全部为建议目标，不冒充线上实测。

| 护栏 | 单一来源常量 | 值 | 判据 |
|---|---|---|---|
| overview 聚合缓存 TTL | `OVERVIEW_CACHE_TTL_SEC` | 10s | 同 date 并发取数=1；warm P95 ≤800ms |
| overview warm P95 | `tests/test_perf_751_e01_overview.py:WARM_P95_LIMIT_MS` | 800ms | 响应含 `cache_hit`(0/1) |
| preview 报价快照 TTL | `QUOTE_SNAPSHOT_TTL_SEC` | 3s | 同 user 同 codes 3s 内取价=1；跨 user 不共享 |
| 降级链总预算 | `DEGRADE_TOTAL_BUDGET_S` | 1.5s | 三级总耗时 ≤1500ms；日志 `budget_exceeded` |
| 降级链单级最小预算 | `DEGRADE_STAGE_MIN_BUDGET_S` | 0.4s | 剩余不足则停止下一级，仍 200+degraded |
| akshare 限流冷却 | `AKSHARE_COOLDOWN_S` | 300s | 限流后 5min 不再调用 |

### 7.1 缓存底座与单飞

- 复用 `backend/cache.py` `get/set`（L1 内存 + L2 磁盘、namespace/data_version 单一来源），
  其上叠加 `cached_singleflight(key, ttl, producer)`（v7.3.2 `ttl_cache.cached` 同构模式）：
  同 key 并发只计算一次，异常不缓存且唤醒等待者。
- preview 单飞 key = `preview_quotes:u=<username>:codes=<sorted codes>`，**含 user** 是越权护栏（TC-751-E-04）。
  报价失败（degraded）同样入缓存做负缓存，避免反复打挂掉的上游。

### 7.2 `[req]` 阶段归因

- `main_new.py` `[req]` 行新增 `phase=queue|upstream|compute` 与 `cache_hit=0|1`，trace 保留。
- `phase` 由端点/单飞写入 `request.state`：命中缓存=compute，主导取数=upstream，等同 key 取数=queue。
- 请求参数（query/body 明文）一律不落盘。9s `correction` 样本若标 `phase=compute` 表明非上游/非排队，
  供根因取证（本轮不改 correction 端点逻辑）。

### 7.3 负向取证开关（仅测试使用）

| 开关 | 作用 | 对应负向用例 |
|---|---|---|
| `QC_751_NO_SINGLEFLIGHT=1` | 关掉 overview 单飞 → 并发计数 >1 | TC-751-E-02 |
| `QC_751_PREVIEW_KEY_NO_USER=1` | 故意漏 user → 跨 user 串缓存 | TC-751-E-04 |
| `QC_751_DISABLE_BUDGET=1` | 关掉降级预算 → 总耗时 >1500ms | TC-751-I-01 |

> 正常运行时三个开关均不设置；生产环境不得设置。
