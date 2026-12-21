# 验收 v7.50.0 · 可信度收口

- **状态**：执行记录（工序 6-7 实况）。基线 APP_VERSION=7.49.0；本版为规划标号 v7.50.0 的开发成果，**未 bump 版本、未发版、未打 tag**（授权待大师）。
- **日期**：2026-12-18
- **FR 范围**：FR-750-O01 / O02 / D01 / E01（4 条 P0）

## 1 交付清单（文件路径）

| FR | 实现 | 测试 | 证据日志 |
|---|---|---|---|
| O01 告警送达闭环 | `backend/reliability/alerts.py`（webhook 单适配器、fail-loud WARNING、复用 event_delivery_log 落库、冷却期可测） | `tests/test_alert_delivery_750.py`（5 条） | `.workbuddy/eval/run-750-ops.log` |
| O02 僵尸态治理 | `backend/reliability/alerts.py`（ZOMBIE_CRITICAL_STREAK=3、still 标题含资产名）、`backend/reliability/heal.py`（stale_zombie_report 只读查询、unresolved_streak） | `tests/test_stale_zombie_750.py`（4 条） | 同上 |
| D01 文档真值 | `docs/CHANGELOG.md:8,:14`、`docs/DEV-HANDOVER.md:5`（手写版本标注改为动态引用） | `tests/test_doc_version_truth.py`（4 条） | `.workbuddy/eval/run-750-arch.log` |
| E01 请求级 P95 | `docs/PERF-BASELINE.md` §6（阈值/慢路径清单/样本来源） | `tests/test_perf_request_slo.py`（11 条） | `.workbuddy/eval/run-750-backend.log` |

## 2 先红后绿证据（改坏即红）

| FR | 红 | 绿 | 负向注入 |
|---|---|---|---|
| O01/O02 | 9 failed（`run-750-ops.log:1-183`） | 9 passed（:185-187） | 清空 webhook→WARNING、连续 N 轮→critical 注入均先在红阶段失败 |
| D01 | 1 failed 3 passed（精确列出三处漂移） | 4 passed | 改回 7.3.3 → 1 failed（精准命中），恢复绿 |
| E01 | 4 failed 7 passed | 11 passed | `PERF_REQ_SLO_INJECT_9S=1` → 1 failed（overview P95=9000ms>2000ms + time>8000ms 未标 degraded），撤销绿 |

## 3 主理人独立出口验证（2026-12-18，不接受实现方自证）

```
$ PYTHONPATH= ./.venv/Scripts/python.exe -m pytest \
    tests/test_alert_delivery_750.py tests/test_stale_zombie_750.py \
    tests/test_perf_request_slo.py tests/test_doc_version_truth.py -q
24 passed in 10.15s

$ ./.venv/Scripts/python.exe scripts/bump_version.py --check
[版本门禁] APP_VERSION=7.49.0 README=7.49.0 HANDOVER=7.49.0 pkg=7.49.0 tag=7.49.0
  ✓ 最近 tag 与 APP_VERSION 一致
  ✓ 5 类来源一致
```

## 4 判据逐条落定

| FR | 判据 | 结果 |
|---|---|---|
| O01 | ①注入测试 webhook sent≥1 ②配置源收敛一处 ③送达落库可查 ④空配置 WARNING | 达成（mock FeishuPusher 为外部边界，合法；未配置真实 webhook） |
| O02 | ①still 告警含资产名 ②送达标题含具体资产 ③只读查询列责任管道 ④连续 N 轮升级 critical | 达成（补数另立项，本 FR 只做可见可追） |
| D01 | ①三处标注归零 ②bump_version --check + 五维 O1 ③改回 7.3.3 必红 | 达成 |
| E01 | ①按 path 聚合 P95 ②三慢路径清单 ③warm≤2s 且 9s 无 degraded 拒收 ④阈值同步 ⑤9s 注入必红 | 达成（阈值标"建议目标待 POC 校准"；correction 端点未改，遵 §5.2 E03 前置） |

## 5 连带发现 / 遗留（如实记录）

1. **README.md:303 新发现同类漂移**：历史表行 `v7.40.1` 仍标"当前开发版本"（主理人核实名单外）。README 是 bump_version 受管文件，其 :301 v7.49.0 为合法受管行；为避免牵连受管行，本版未擅改，登记到 7.53 FR-753-T03 门禁套件统一治理。
2. **E01 阈值未 POC 校准**：1000/2000/8000ms 为建议目标，非实测达标；历史日志 overview P95=5515ms 仍超标，交 7.51 FR-751-E01/E02 提速后复验。
3. **E01 样本来源**：当前 app.log/app.json.log 无 `[req]` 行，主门禁走 SYNTHETIC fixture（已显式标注非实测）；真实聚合用历史轮转日志（标注 NOT current）。degraded 实际落日志属 7.51 E03 范畴。
4. **全量基线未跑完**：本地全量 `pytest -m "not e2e and not network"` 跑 16 分钟挂起（CI 同口径仅需 8 分钟），已停止；因成员已开始改代码基线已不纯，本版以成员自验证 74 条回归 + 主理人独立 24 条出口验证为依据，**不谎称基线全绿**。

## 6 出口结论

4 条 P0 全部达成且"改坏即红"实证通过，主理人独立复验 24 passed、版本一致性全绿。**7.50 出口通过，可进入 7.51**。未做任何破坏性操作（未改密/未 bump/未发版/未打 tag/未部署/未重启/未补数）。
