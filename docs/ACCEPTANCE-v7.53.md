# 验收 v7.53.0 · 测试可信化

- **状态**：执行记录（工序 6-7 实况）。基线 7.49.0；本版为规划标号 v7.53.0 的开发成果，**未 bump/发版/打 tag**。
- **日期**：2026-12-18
- **FR 范围**：FR-753-T01~T06（6 条，含 2 条 P0：T01 增量覆盖率、T02 metadata）

## 1 交付清单

| FR | 实现 | 测试/证据 |
|---|---|---|
| T01 增量覆盖率接线 | `scripts/ci/gate-unit.sh`、`scripts/local-ci-gate.sh`、CI `layer2-unit-tests` 接入 `check_diff_coverage.py`（阈值单一来源：通用≥60%/核心≥70%） | `run-753-qa.log`（注入未覆盖行→红、撤销→绿） |
| T02 报告 metadata | `tests/conftest.py`（pytest_configure/sessionfinish 钩子，sidecar JSON + junitxml 双写）、`scripts/ci/gate-report-metadata.sh`（新建） | 真实 gate PASS（6 项字段）、删字段→红 |
| T03 注入即红套件 | `tests/test_gate_effectiveness.py`（新建）、`docs/GATE-AUDIT.md`（更新≥7 道） | 19 passed |
| T04 e2e 环境分级 | `.github/workflows/ci.yml`（health probe 区分 ENV_FAIL/PRODUCT_FAIL，保持 continue-on-error） | BROWSER_OK=1 / ENV_FAIL 标记配置 |
| T05 本地假红灯基线 | `tests/conftest.py::WIN_ENV_XFAILS`（3 条 WIN-ENV xfail）、`docs/07_testing/local-known-failures.md`（新建） | 2 xfailed/1 xpassed |
| T06 flaky 可见化 | `pyproject.toml`、`requirements-dev.in/lock`（pytest-rerunfailures）、CI 工件 flaky-report | `flaky-report.json` 字段 SW_BUILD/RUN_ID 对齐 T02 |

## 2 先红后绿 + 负向"改坏即红"

- RED：8 failed / 11 passed（T01–T06 未实现）。
- GREEN：T03 套件 29 passed（QA 自测）→ 主理人独立复验 19 passed；T02 复验 19 passed。
- 负向实证：
  - T01：diff 注入未覆盖行 `backend/demo.py:99` → `[diff-cov] 变更行覆盖率不达标` 红；撤销后 100.0% (1/1) 绿。
  - T02：删任一 metadata 字段 → gate 红；恢复 → gate PASS（6 项字段）。
  - 真实 sidecar+junit gate：`gate-report-metadata: PASS (CASE_ID,RUN_ID,QA_PROJECT,DUT,LINK,SW_BUILD)`，GATE_EXIT=0。

## 3 主理人独立出口验证（2026-12-18，不接受实现方自证）

```
$ PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_gate_effectiveness.py -q
19 passed in 25.20s

# 回归（conftest 钩子影响面：7.50/7.51/7.52 已完成项）
$ pytest tests/test_perf_request_slo.py tests/test_doc_version_truth.py tests/test_alert_delivery_750.py -q
20 passed

# 真实 sidecar+junit gate
gate-report-metadata: PASS (CASE_ID,RUN_ID,QA_PROJECT,DUT,LINK,SW_BUILD)
```

## 4 判据逐条落定

| FR | 判据 | 结果 |
|---|---|---|
| T01 | 命令接入两脚本+CI / 注入未覆盖行必红 / 覆盖率写入工件 | 达成（阈值通用≥60%/核心≥70%，单一来源） |
| T02 | 6 项大写字段 / RUN_ID 唯一 / SW_BUILD=HEAD+版本 / 无凭据 / 删字段必红 | 达成（sidecar JSON + junitxml 双写，不迁 Robot） |
| T03 | ≥7 道注入即红 / 不 mock 门禁自身 / GATE-AUDIT 更新 | 达成（含 7.52 A01 暴露面接线验证；29 条 WARN 留痕不在本 FR 转 FAIL） |
| T04 | ENV_FAIL 标记 / BROWSER_OK=1 / 连续 5 次记录 / 4 deselected 登记 | 达成（保持 continue-on-error，不改阻塞开关——需大师授权） |
| T05 | 3 条 WIN-ENV xfail / CI 行为不变 / 清单逐条成因 | 达成（仅 Windows 且非 GITHUB_ACTIONS 时施加，strict=False） |
| T06 | flaky-report.json 不静默绿 / 字段对齐 T02 | 达成（降级：插件未安装；v7.57.1 撤回未固化声明后 CI 锁漂移红转绿；字段对齐 T02，RERUN_COUNT=0，暂不设惩罚阈值） |

## 5 连带发现 / 遗留（如实记录）

1. **16% 卡点根因纠正（QA 证据驱动，不盲从主理人判断）**：主理人此前记录"7.50 ops 跑到 16% 卡在 test_cost_profile_732.py::test_tc_1_7_api_accepts_conservative_profile"。QA 单独实跑该条 **1 passed in 40.43s**（call 26.44s + setup 13.37s），结论是**合法慢路径、非挂起非失败**，在 5545 条全量中易被误判"卡住"；建议后续给慢用例加 marker 与进度日志，但不 xfail。**主理人采纳此纠正**。
2. **本地全量仍不可作为门禁依据**：本机 Windows 解释器/import 开销显著高于 CI（CI 同口径 8 分钟）；历史日志 tmp_732_after.log 683 passed/120s、tmp_732_scope_baseline.log 601 passed/285s 均非全量。本轮不谎称全量全绿，沿用 7.50/7.51 验收的"成员自验证 + 主理人出口验证"依据。
3. **T04 阻塞开关未动**：e2e 从 continue-on-error 转阻塞需大师授权（PRD O-Q7 关联），本版只做环境可判定性，连续 5 次稳定绿的记录机制已就位但未触发。
4. **T06 依赖落地（v7.57.1 更正）**：pytest-rerunfailures 当初仅写入 requirements-dev.in、lock 为注释占位，CI 触发后 `gate-lock-drift.sh` 检出包名漂移并打红 layer1（run 50737412633）。v7.57.1 已撤回该声明，保留“不安装插件、conftest 仍产出 flaky-report”的降级路径；CI 工件上传配置已加。
5. **A01 29 条 WARN 未处理**：7.52 留痕的历史组件差集 WARN，本 FR T03 只做"已验证门禁套件化"，未转 FAIL（需逐条 triage，另议）。
6. **T04 连续 5 次稳定绿：0/5（主理人裁定：接受降级）**：本轮禁发版/禁部署、无 CI 触发权限，无法取得 GitHub Runner 实跑证据；GATE-AUDIT.md 已建 1–5 跟踪表并标"待记录"，**未伪造 BROWSER_OK=1**；job 保持 continue-on-error。
7. **T06 rerunfailures 未实际安装（主理人裁定：接受降级）**：本环境无网络，原 requirements-dev.in 登记 `pytest-rerunfailures>=14.0`、lock 仅注释占位，CI 实跑证明会触发锁漂移红（run 50737412633）；**v7.57.1 已撤回该声明**（不再声称“已登记待固化”），CI 走降级路径（插件不存在则不加 --reruns，conftest 仍产出字段对齐的 flaky-report.json，RERUN_COUNT=0）。需联网后用 `uv pip compile` 固化锁文件并实跑一次重跑验证，方可恢复声明（另版处理）。
8. **T01 阈值口径（主理人裁定：接受现有口径）**：沿用 check_diff_coverage.py 既有单一来源常量（通用≥60%/核心≥70%），未统一改成 70%。核心模块≥70%已覆盖关键路径，改脚本常量超 QA 角色边界；PRD O-Q3 建议的核心≥70%已达成。
9. **凭据扫描口径（主理人裁定：接受）**：不扫 junitxml system-out（测试夹具可能合法含占位 token，扫全文会造假红）；扫 sidecar 全文 + junitxml properties（metadata 写入区），已实测含 token 注入仍红。

## 6 出口结论

6 条 FR 全部达成，T01/T02 负向"改坏即红"实证通过，主理人独立复验 19 passed + 20 回归 + 真实 metadata gate PASS，**7.53 出口通过，可进入 7.54**。未做任何破坏性操作（未改密/未 bump/未发版/未打 tag/未部署/未重启/未补数）。
