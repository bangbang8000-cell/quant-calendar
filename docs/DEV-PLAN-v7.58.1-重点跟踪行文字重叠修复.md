# v7.58.1 开发计划：重点跟踪行文字重叠修复 + 布局防再发守卫

| 项 | 内容 |
|---|---|
| 文档版本 | v1.0（已完成 · 含发版部署） |
| 日期 | 2026-12-29 |
| 对应 PRD | `docs/PRD-v7.58.1-重点跟踪行文字重叠修复.md` v0.1 |
| 对应评估 | `docs/EVAL-v7.58.1-重点跟踪行文字重叠与布局守卫评估.md` v1.0 |
| 总量 | 约 1.1 人日（M1 0.3 / M2 0.5 / 发版部署 0.3）；**实际已完成实施与本地测试，发版部署进行中** |

## 1 基线同步记录（Step 0，2026-12-29 18:40 核验）

| 项 | 结果 |
|---|---|
| 本地 dev | `9cd0b50f`，`git status --short` = 0 项 |
| 本地 ops | `9cd0b50f`，0 项 |
| 远端 master | gitlab `9cd0b50f` / origin `9cd0b50f` / synology `9cd0b50f`（一致） |
| ubuntu 生产 | ops(:8000) 与 dev(:8001) `/api/health` = `7.58.0 status=ok` |
| 结论 | 基线一致，可开工 |

## 2 里程碑与门禁

| 里程碑 | 内容 | 完成判据（验收命令） |
|---|---|---|
| M1 修复（P0） | 模板收起 + CSS 显式占格 + 生成物重建 | `layout_overlap_audit.py`（不带 `--legacy-dom`）`RESULT: PASS`；`node frontend/scripts/check-templates.js` = `checked=9 failed=0`；`pytest tests/test_v718_ui.py tests/test_ui_spacing_r7.py tests/test_v515x_focus_list.py -q` 绿 |
| M2 防再发（P0/P1） | 静态守卫测试 + 审计脚本入库 + 规范文档 + 技能门禁 | `pytest tests/test_ui_layout_guard_v7581.py -q` 绿；几何审计 `RESULT: PASS`；`docs/UI-LAYOUT-GUARD.md` 存在 |
| M3 回归与收尾（P0） | 指纹黄金重生成、全量回归、构建、证据归档 | 全量 `pytest -q -m "not e2e and not network"` 0 failed；`report_bundle_size.py --gate` 绿；`test_bundle_budget_v534` 绿；`bump_version.py --check` 绿 |
| M4 发版部署（大师已授权） | bump 7.58.1 → tag → 三端 → CI → 部署双端 | GitLab master/tag 流水线 success；GitHub CI + Docker success；`verify_deploy.py --version 7.58.1` PASS |

## 3 WBS

| WBS | 任务 | 改动文件 | 验收命令 |
|---|---|---|---|
| T0.1 | 基线核验（Step 0） | — | 见 §1 |
| T0.2 | 先红证据：几何审计 + 旧结构复现 | 新增 `tests/e2e/layout_overlap_audit.py` | `pytest` 无；`python tests/e2e/layout_overlap_audit.py --legacy-dom --json-out reports/v7.58.1/layout-before.json`（期望 `FAIL focus_*`、`PASS detector_sanity_legacy_focus`） |
| T1.1 | 模板收口：score+quote → `.focus-row-metrics` | `frontend/js/components/focus-view.js` | `node --check frontend/js/components/focus-view.js`；`check-templates.js` |
| T1.2 | CSS：`.focus-row-metrics` 规则 + `.detail-split` / `≤768px` 显式占格；`.rt-signal-bar` 换行兜底 | `frontend/css/layout.css`、`frontend/css/responsive.css`、`frontend/css/themes-market.css` | `pytest tests/test_spacing_grid.py tests/test_ui_spacing_r7.py tests/test_v515x_focus_list.py -q` |
| T1.3 | 重建生成物：`app.css`、`dist` | `frontend/css/app.css`、`frontend/dist/**` | `cd frontend && ../.venv/Scripts/python.exe scripts/build_css.py`；`npm run build`；`pytest tests/test_v718_ui.py -q` |
| T1.4 | 几何审计转绿 | — | `python tests/e2e/layout_overlap_audit.py --json-out reports/v7.58.1/layout-after.json`（`RESULT: PASS`） |
| T2.1 | 静态守卫测试 | 新增 `tests/test_ui_layout_guard_v7581.py` | `pytest tests/test_ui_layout_guard_v7581.py -q`；并做一次「故意破坏 → 红」负例（改回后绿） |
| T2.2 | 规范文档 | 新增 `docs/UI-LAYOUT-GUARD.md` | 存在且被 TEST-PLAN 引用 |
| T2.3 | 组件指纹黄金重生成（focus-view 模板变更） | `tests/parity_golden/frontend_components_630.json` | `QC_PARITY_REGEN=1 pytest tests/test_behavior_parity_630.py -q` 再跑普通模式绿 |
| T2.4 | 技能门禁补录（私有区，不入库） | `.workbuddy/skills/qc-release-workflow/references/gates.md` | `git ls-files \| grep -iE "workbuddy\|qc-release-workflow"` 为空 |
| T3.1 | 全量回归 + 证据归档 | `reports/v7.58.1/` | `pytest tests/ -q -m "not e2e and not network"` 0 failed |
| T3.2 | 文档回写 | 四份文档 + HANDOVER/README/AGENTS | `pytest tests/test_doc_version_truth.py tests/test_doc_version_purity_742.py tests/test_version_governance_610.py -q` |
| T3.3 | 发版：feat → docs → bump+tag → 三端 → CI | `backend/main_new.py` 等 | `bump_version.py --check`；`gl_pipeline.py wait`；`gh run view` |
| T3.4 | 部署双端 + 校验 + 文档回写 | — | `verify_deploy.py --version 7.58.1` PASS；双端重启后 ERROR=0 |

## 4 实施纪律

- 先红后绿：T0.2 的 `--legacy-dom` 报告先存证，修完后再跑不带 flag 的 after 报告；两份都进 `reports/v7.58.1/`。
- 模板改动必跑 `check-templates.js`；CSS 改动必跑 `build_css.py` 且 `test_v718_ui` 必须绿（生成物不同步是本仓经典坑）。
- 不改 `qcState` 键（仍 590）、不新增首屏文件；新增 CSS 间距走 4px 网格。
- 指纹黄金变更要能说清理由（focus-view 模板 DOM 结构调整，对应 FR-7581-U01）。
- 不提交 `.workbuddy/` 任何内容；推送前自检 `git ls-files | grep -iE "workbuddy|qc-release-workflow"` 为空。

## 5 版本 / 发布 / 部署约束

- 发版号 `v7.58.1`（大师已授权）；annotated tag；三端推送顺序 gitlab → origin → synology；本地 ops 仓 ff。
- 打包用 `pack_release.sh`（LF 规范化，禁入 `.env/.workbuddy/data/logs/node_modules`）；部署用 `~/server_upgrade.sh`；校验用 `verify_deploy.py --version 7.58.1`。
- 回滚锚点：`v7.58.0` / `9cd0b50f` + 部署前自动备份 `pre-<TS>-{ops,dev}`。

## 6 实际完成情况

| WBS | 状态 | 完成日期 | 提交号 | 偏差与原因 |
|---|---|---|---|---|
| T0.1 基线核验 | 完成 | 2026-12-29 | — | dev/ops/三端均 `9cd0b50f`；生产双端 7.58.0 |
| T0.2 先红证据 | 完成 | 2026-12-29 | 随 feat 提交 | `--legacy-dom` 审计：focus 4 场景 FAIL（score×price 20.2×16 / 移动 24×16 / 宽屏 dir 溢出 8px）；检测器首版两处缺陷已修（EVAL §8.2） |
| T1.1 模板收口 | 完成 | 2026-12-29 | 见 feat 提交 | `focus-view.js` 新增 `.focus-row-metrics` |
| T1.2 CSS | 完成 | 2026-12-29 | 同上 | `layout.css` / `responsive.css` / `themes-market.css`（`.rt-signal-bar`、`.watchlist-quote` 补 wrap） |
| T1.3 生成物 | 完成 | 2026-12-29 | 同上 | `app.css` 重建；`npm run build` → `index-Bd9P9Llq.js` |
| T1.4 几何审计转绿 | 完成 | 2026-12-29 | — | `layout-after.json`：8/8 PASS |
| T2.1 静态守卫 | 完成 | 2026-12-29 | 同上 | `tests/test_ui_layout_guard_v7581.py` 7 passed；负例 mutation 2 failed（还原后绿） |
| T2.2 规范文档 | 完成 | 2026-12-29 | 同上 | `docs/UI-LAYOUT-GUARD.md` |
| T2.3 指纹黄金 | 完成 | 2026-12-29 | 同上 | 仅 FocusView 变化（template_len 8465→8711、sha 变、新增 focus-row-metrics 类） |
| T2.4 技能门禁 | 完成 | 2026-12-29 | —（私有区） | `references/gates.md` 增「布局几何门禁」；`git ls-files` 私有区 0 命中 |
| T3.1 全量回归 | 完成（附注） | 2026-12-29 | — | 5664 passed / 1 failed（环境性 `test_data_lineage` Windows 文件锁；单文件复跑 16 passed）；定向 255 passed；报告 `reports/v7.58.1/pytest-full.log` |
| T3.2 文档回写 | 完成 | 2026-12-29 | 见 docs 提交 | EVAL v1.1 / PRD v1.0 / DEV-PLAN v1.0 / TEST-PLAN v1.0 |
| T3.3 发版 | 完成 | 2026-12-29 | `78739567`（tag `v7.58.1`） | GitLab 579 success / 580 阻塞全绿（deploy:manual 待人工）；GitHub CI 52510944771 / Docker 52510944883 success（patch 版不产镜像）；三端一致 |
| T3.4 部署 | 完成 | 2026-12-29 | — | ops/dev 7.58.0→7.58.1；`verify_deploy.py --version 7.58.1` PASS（1906/1906 diff=0）；备份 `pre-20261229-194236-ops` / `pre-20261229-194300-dev`；重启后 ERROR=0 |
