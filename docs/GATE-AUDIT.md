# 门禁有效性审计（v7.42 / FR-PF-T05）

> 状态：v7.42 审计（2026-12-17）。方法：按项目「改坏即红」文化，抽查门禁是否真能拦住回归，而非只统计「跑过」。
> 背景：v7.40 两次事故（frames 越界导入、形态标注不显示）都是 CI 全绿但线上坏——门禁存在≠门禁有效。

## 1 已验证「改坏即红」的门禁

| 门禁 | 有效性证据 | 来源 |
|---|---|---|
| 形态标注接线 | 移除 `attachPatternLayer` 调用 → `test_kline_actually_triggers_pattern_layer` 立即红；恢复即绿 | memory/2026-12-14 §v7.40.1 |
| frames 真实加载路径 | 临时改回 `from ..periods` → daily/weekly 用例立即红并复现 `degraded` reason；恢复 4 绿 | memory/2026-12-14 §部署冒烟 |
| 顶层导入一致性（本版新增） | `test_import_style_742.py::test_gate_catches_injected_violation` 注入 `from ..periods` → 命中；当前源码 0 命中 | 本次实测 |
| 反 self-mock（本版新增） | `test_no_self_mock_742.py` 锁住「不得 mock frames.service._load 自身」+ 接线测试仍在 | 本次实测 |

## 2 静态核清（债表过时，代码已修）

| 门禁/债 | 核清结论 |
|---|---|
| 五维 C1 字符串包含误报 | **已修**（v7.12）：`five_dim_audit.py:114-210` 已是结构化比对；债表已更正 |
| 模块大小 allowlist 双源 | **已修**（v7.31.2）：`scripts/module_size_allowlist.py` 单一来源 |
| backtest.py 798 / factor_ic.py 707 待拆 | **前提消失**：实测 516 / 464 行，均 ≤700 |

## 3 门禁清单（17 道，来自 DEV-HANDOVER §4）

见 `docs/DEV-HANDOVER.md:381-403`。本版未删改任何既有门禁判据；新增 2 道（顶层导入一致性、反 self-mock）以测试文件形式纳入 `gate:unit`。

## 4 降级项

| FR | 结论 | 理由 |
|---|---|---|
| FR-PF-T03 契约测试新增 | 不新增 | 现有 `test_behavior_parity_630`（组件指纹）+ 各 API 契约测试 + `/docs` OpenAPI 已覆盖；通用路由↔前端对拍易误报，收益低于维护成本 |
| FR-PF-T04 e2e 补跑 | 降级 | 需浏览器环境；CI Linux 未配；`-m e2e` 4 条 deselected 保持，记录为覆盖缺口 |
| 逐门禁「改坏即红」全量审计 | 部分完成 | 17 道逐一注入回归成本极高；本版抽查 4 道高风险门禁（§1），其余以静态核清（§2）代替 |

## 5 结论

门禁体系可信度：**高**（关键路径门禁经「改坏即红」验证）；缺口集中在 e2e 覆盖（环境依赖，已降级记录）。

---

## 6 v7.53 (FR-753-T03) 注入即红套件化 —— ≥7 道实测（2026-12-18）

> 方法：`tests/test_gate_effectiveness.py` 每条按「注入违规 → 目标门禁非 0/断言失败 → 恢复 → 通过」执行；
> **不 mock 被测门禁自身**，只重定向门禁的输入根（`BASE`/`ROOT`/`BACKEND`）或注入被测体的违规实现，
> 全部在 `tmp_path` 中用 try/finally 恢复。本次共 **10 道**（原 4 道 + 扩 6 道）。

| # | 门禁 | 注入方式 | 红 → 绿证据 | 日期 |
|---|---|---|---|---|
| 1 | 形态标注接线 | 临时 `charts.js` 删除 `attachPatternLayer(`，调用真实 `test_kline_actually_triggers_pattern_layer` | AssertionError → 恢复源码后通过 | 2026-12-18 |
| 2 | frames 真实加载路径 | 临时样本写 `from ..periods import`，真实 `_scan_paths` 必须命中 | 命中 1 处 → 改同级导入后 0 命中 | 2026-12-18 |
| 3 | 顶层导入一致性 | 重定向 `BACKEND` 到临时目录，注入 `from ..periods` | `test_no_out_of_range_relative_import` 红 → 绿 | 2026-12-18 |
| 4 | 反 self-mock | 临时被测文件注入 `patch.object(service, "_load_frame")` | `test_frames_test_does_not_mock_itself` 红 → 绿 | 2026-12-18 |
| 5 | 增量覆盖率（T01 新增） | diff 注入 1 行未覆盖行（行号 99），真跑 `check_diff_coverage.py --gate` | rc=1 → 行号回到已覆盖(2) rc=0 | 2026-12-18 |
| 6 | 报告 metadata（T02 新增） | 从 sidecar 删 `RUN_ID`，真跑 `gate-report-metadata.sh` | rc=1 → 补齐 rc=0 | 2026-12-18 |
| 7 | 无未来函数 no-lookahead | 注入末根依赖未来窗口的 `compute_events`，跑真实截断重算断言 | AssertionError → 恢复实现后通过 | 2026-12-18 |
| 8 | 形态口径对拍 pattern-oracle | 注入方向翻转的 `compute_arrays`，跑真实 `test_core_pattern_matches_oracle` | AssertionError → 恢复后通过 | 2026-12-18 |
| 9 | 五维 C1 域可达 | 注入空 `_frontend_paths()`，跑真实 `check_c1_frontend_reach()` | status≠pass → 恢复后 pass(44/44) | 2026-12-18 |
| 10 | dist-sync | 临时 git 仓库复用 `git diff --exit-code -- frontend/dist`，注入改动 | rc=1 → 恢复 rc=0 | 2026-12-18 |

> §1 的 7.52 A01 setup-exposure 29 条 WARN 留痕不在本 FR 范围（转 FAIL 另议），本版只做「已验证门禁」的套件化。

**执行口径**：`PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_gate_effectiveness.py -q`

## 7 v7.53 (FR-753-T04) e2e 环境可判定性

### 7.1 分级机制（已接线，CI 实跑待累计）

- `.github/workflows/ci.yml` 的 `e2e-visual` job 在 `playwright install` **之后**插入 health probe：
  固定 `ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]` 启动 Chromium；
  成功输出 `BROWSER_OK=1`（写入 step summary + `GITHUB_ENV`），失败输出 `ENV_FAIL=1`。
- 结尾分级步骤：浏览器不可用 → `env_verdict.json` 标 `ENV_FAIL`（不作产品失败判定）；
  浏览器可用 → 标 `PRODUCT_PENDING_EXIT_CODE`，按 e2e 退出码判定产品失败。
- **阻塞开关未改**：job 仍 `continue-on-error: true`（连续 5 次稳定绿前不转阻塞）。
- 真实浏览器崩溃的端到端复现需 GitHub Runner；本地 Windows 无 CI 浏览器环境，不伪造 `BROWSER_OK=1` 实跑证据。

### 7.2 连续 5 次稳定绿跟踪（截至 2026-12-18：0/5，待 CI 实跑）

| 序 | CI run id | 结果 | 备注 |
|---|---|---|---|
| 1–5 | — | 待记录 | 本轮无 CI 触发权限（禁发版/禁部署），不由本地结果冒充 |

### 7.3 4 条 deselected e2e 逐条登记（`-m e2e` 收集，本地 4/5545）

| 用例 | 前置条件 | 责任人（角色建议，待 team-lead 指派） | 当前状态 |
|---|---|---|---|
| `tests/e2e/test_perf_e2e.py::test_perf_first_screen_and_kline_thresholds` | Chromium + dev server + 性能指标采集稳定 | ops-engineer | deselected，环境依赖 |
| `tests/test_e2e_screenshot_diff.py::test_e2e_screenshot_diff` | 基准截图 + Chromium 字体/渲染一致 | ui-designer | deselected，跨环境像素不稳定 |
| `tests/test_mobile_e2e_smoke.py::test_mobile_e2e_smoke` | Chromium 移动设备模拟 + dev server | frontend-engineer | deselected，环境依赖 |
| `tests/test_scan_anonymous_v5315.py::TestScanAnonymous::test_scan_anonymous_returns_200` | dev server 允许匿名访问 + 浏览器会话 | backend-engineer | deselected，环境依赖 |
