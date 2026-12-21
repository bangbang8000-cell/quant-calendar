# 验收 v7.56.0 · AI 降级口径与耗时联动

- **状态**：执行记录（工序 6-7 实况）。基线 7.49.0；本版为规划标号 v7.56.0 的开发成果，**未 bump/发版/打 tag**。
- **日期**：2026-12-19
- **FR 范围**：FR-756-I01（P1）—— 1 条

## 1 交付清单

| FR | 实现 | 测试 | 证据 |
|---|---|---|---|
| I01 AI 降级口径与请求耗时联动 | `backend/metrics.py`（444→498 行：`AI_PATH_PREFIX="/api/ai"`、`is_ai_path()`、`_ai_request_times`、`record_request` 内 AI 分流、`ai_request_usage()`、`_ai_metrics()` 新 gauge `quant_ai_request_latency_p95_seconds` + avg/requests_total，不改动 `ai_usage()` 全等结构）；`backend/ai_eval/_eval_core.py`（442→509 行：`FALLBACK_REASON_NONE/LLM_FAILED/NO_MODEL/BUILTIN` 四常量、`_build_fallback_reason()`、`_is_degraded_result()`、`_build_ai_record()` 为 record 唯一组装入口并新增 `fallback_reason` 键、`evaluate_stock_builtin()`） | `tests/test_ai_metrics_756.py`（14 例） | `.workbuddy/eval/run-756-backend.log`、`run-756-backend-red.log` |
| 既有缺陷顺手修复（主理人授权，唯一例外） | `tests/test_perf_request_slo.py:343` 解包方向写反（`lines, source = read_real_req_lines()`，函数实返 `(source, lines)`），日志真出现 `[req]` 行时必红 → 改 `source, lines = ...`，并新增 `test_real_log_aggregation_with_single_req_line`（tmp 目录注入 1 行，不污染仓库 logs） | 该文件 11→12 例 | 主理人复跑 12 passed |
| 单一来源登记 | `docs/DEV-HANDOVER.md` §11.6 登记降级四常量与 `/metrics` AI 系列 | — | — |

## 2 先红后绿 + 负向"改坏即红"

- RED（改前）：`pytest tests/test_ai_metrics_756.py` → **13 failed**（当时套件 13 例全红：`test_ai_path_prefix_single_source` / `test_ai_request_p95_only_counts_ai_paths` / `test_ai_request_metrics_zero_when_only_non_ai` / `test_ai_request_p95_ignores_other_metric_series` / `test_metrics_endpoint_exposes_ai_request_p95` / `test_middleware_counts_ai_endpoint_requests` / 三字段矩阵 / `test_record_three_fields_on_llm_failure` / `..._no_model` / `..._builtin` / `test_llm_success_record_fallback_reason_empty` / `test_parity_llm_failure_vs_builtin` / `test_parity_both_paths_on_full_data` / `test_fallback_reason_rules_single_source`；成员随后补至 14 例）
- GREEN（改后）：本版 **14 passed**（17.09s）
- 负向实证：测试以 `_build_fallback_reason()` 单源断言四态映射；`ai_usage()` 保持 `==` 全等断言不变（新增键只落在 `ai_request_usage()` 新函数 + 新 gauge，不破坏既有调用方）

## 3 主理人独立出口验证（2026-12-19）

```
# 7.56 新增测试
$ pytest tests/test_ai_metrics_756.py -q
14 passed in 17.09s

# 7.50–7.56 全量跨版本回归（24 个测试文件，含 behavior_parity_630 / bundle_budget_v534 / gate_effectiveness / perf_751×4）
$ pytest <24 files> -q
175 passed, 3 warnings in 112.01s (0:01:52)

# test_perf_request_slo.py 单跑（含新回归用例）
12 passed  （含 test_real_log_aggregation_with_single_req_line）

# test_ai_fallback_633.py（既有降级门禁，未改动）
5 passed
```

## 4 主理人独立复核抓到的问题（不接受实现方自证）

1. **针对 `tests/test_ai_metrics_756.py::test_three_fields_matrix_four_states` 的失败（回归曾为 1 failed, 174 passed）**，根因两处叠加：
   - ① `_no_model_record` 调用 `update_models` 把全部模型禁用并持久化到隔离 DATA_DIR → 排在它之后的 `_llm_ok_record` 变成"无可用模型"（`degraded=True`）。已调整为两条 LLM 态先于"无模型"态求值。
   - ② 同题缓存键为 `code|strategy|日期`（`backend/ai_eval/_base.py:96-113`），命中走 `_eval_core.py:320-343` 短路分支，返回 `from_cache` 形状、**无 `degraded`/`data_gaps`/`fallback_reason` 三字段** → 四态共用 `000001.SZ` 时后几态 KeyError。已改为四态各用 000001/000002/000003/000004.SZ，并在测试内注释写明两种隔离原因。
   - 修复后复跑：**14 passed**，24 文件回归 **175 passed**。
2. **首屏预算数字不一致**：成员日志报 1,373,977 B，主理人复测 1,399,973 B → 裁定以 `_first_screen_source_files()` 求和为准（1,399,973 B，未变）。
3. **`tests/test_perf_request_slo.py` 解包方向写反**属既有缺陷，不是本版引入；按"唯一例外"授权 backend-engineer-4 修，并补 tmp 注入回归用例（不写仓库 `logs/`）。

## 5 判据逐条落定（FR-756-I01）

| 判据 | 结果 |
|---|---|
| ① `test_ai_fallback_633.py` 六组断言全绿 | 达成（5 passed，文件未改） |
| ② 降级响应 `degraded`/`data_gaps`/`fallback_reason` 三字段齐全 | 达成（四态矩阵：LLM 失败→`llm_failed`、无模型→`no_model`、内置回退→`builtin`、LLM 正常→`none` 且 `degraded=False`；`_build_ai_record()` 为唯一组装入口） |
| ③ 对拍 diff：LLM 失败与内置评分两路径输出结构一致（仅 `fallback_reason` 不同） | 达成（`test_parity_llm_failure_vs_builtin`、`test_parity_both_paths_on_full_data` 均绿） |
| （承 §2.3）`/metrics` 增加 AI 请求级耗时 P95 | 达成（仅 `/api/ai` 前缀计入；非 AI 路径计 0；不污染既有指标序列；新 gauge `quant_ai_request_latency_p95_seconds` 可见于 `/metrics` 输出） |

## 6 遗留 / 降级（如实）

1. **`ai_usage()` 未扩键**：既有测试对该函数有 `==` 全等断言，为不破坏调用方，AI 请求级指标另起 `ai_request_usage()` + 新 gauge，`ai_usage()` 原语义一字未改（有意识的设计选择，非遗漏）。
2. **请求级 P95 为进程内滑动样本**：`_ai_request_times` 为内存 deque，进程重启即清零；跨进程聚合依赖外部 Prometheus 抓取（本机无 Prometheus 实例，未做端到端抓取验证）。
3. **真实外部 LLM 调用未实测**：全部用例走 stub/隔离数据，未连真实模型服务（也不该连）。降级三态由内置评分与 stub 失败路径覆盖。
4. **首屏预算**：1,399,973 B（距 1,400,000 仅余 27 B），本版未改变该数字；余量仍极薄，需在后续版本做真正的分包瘦身。

## 7 出口结论

FR-756-I01 达成（3 条判据 + 请求级 P95 全部落定），主理人独立复验 **14 passed（本版）+ 175 passed（7.50–7.56 跨版本回归，24 文件）**，**7.56 出口通过，可进入 7.57**。未发版/未 bump/未打 tag/未改密/未部署/未重启/未补数。
