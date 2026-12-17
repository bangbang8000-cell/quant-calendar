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
