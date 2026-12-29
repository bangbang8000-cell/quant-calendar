# v7.58.1 测试计划：重点跟踪行文字重叠修复 + 布局防再发守卫

| 项 | 内容 |
|---|---|
| 文档版本 | v1.1（执行完成 · 含发版与部署结果） |
| 日期 | 2026-12-29 |
| 对应 PRD | `docs/PRD-v7.58.1-重点跟踪行文字重叠修复.md` v0.1 |
| 对应开发计划 | `docs/DEV-PLAN-v7.58.1-重点跟踪行文字重叠修复.md` v0.1 |
| 对应评估 | `docs/EVAL-v7.58.1-重点跟踪行文字重叠与布局守卫评估.md` v1.0 |

## 1 测试范围与环境

- 单测/门禁：Windows dev `.venv`（Python 3.13）+ Node 22；Playwright 1.62（.venv）+ 本机 ms-playwright chromium。
- 几何审计：`tests/e2e/layout_overlap_audit.py`，加载 `frontend/css/app.css` + `frontend/lib/element-plus.css`，DOM 与模板同构；不依赖后端与登录态。
- 发版/部署：GitLab 流水线、GitHub Actions、ubuntu 生产（ops :8000 / dev :8001）。

## 2 准入 / 退出准则

- 准入：EVAL / PRD / 本计划齐备；基线同步核验通过（dev/ops/三端=`9cd0b50f`，生产 7.58.0）；修复前审计证据已存。
- 退出：A/B/C 组全绿且 D 组发版部署完成；全量回归 0 failed；文档回写完毕。

## 3 用例表

| TC | 优先级 | 名称 | 注入方式 / 夹具 | 期望（可判定） | 证据形态 |
|---|---|---|---|---|---|
| TC-7581-A01 | P0 | 修复前复现（旧结构） | `layout_overlap_audit.py --legacy-dom` | `focus_detail_split` 检出 `score × pct`、`score × signal` 重叠；`detector_sanity_legacy_focus` 检出重叠（检测器有效） | `reports/v7.58.1/layout-before.json` + 终端输出 |
| TC-7581-A02 | P0 | 双栏中栏 420px 无重叠 | 新结构，`focus_detail_split` | `overlaps=0 outOfBounds=0 overflow=0` | `layout-after.json` |
| TC-7581-A03 | P0 | 双栏极窄 320px 无重叠 | 新结构，`focus_detail_split_narrow` | 同上 | 同上 |
| TC-7581-A04 | P0 | 宽屏 1200px 5 列两行都正常 | 新结构，`focus_wide` | 同上；第二只为多行不串行 | 同上 |
| TC-7581-A05 | P0 | 移动 390px 无重叠 | 新结构，`focus_mobile`（`≤768px` 媒体查询） | 同上 | 同上 + 截图 `screens-after/focus_mobile.png` |
| TC-7581-A06 | P1 | 带信号标签压力（报价+涨跌幅+放量预警） | 所有 focus 场景默认含 `放量预警`；`focus_detail_split` 已验证最宽组合 | 无重叠；若超宽则换行增高，行高 > 基线但内容完整 | 报告 JSON + 截图 |
| TC-7581-B01 | P0 | 评估历史 `.history-footer` 回归 | 场景 `history_footer`（242px 双栏宽） | `overlaps=0 outOfBounds=0` | `layout-after.json` |
| TC-7581-B02 | P0 | 自选行报价块回归 | 场景 `watchlist_quote`（420px） | 同上 | 同上 |
| TC-7581-B03 | P1 | 详情实时条回归 | 场景 `stock_strip`（320px） | 同上 | 同上 |
| TC-7581-C01 | P0 | 静态守卫（模板/DOM 层级） | `pytest tests/test_ui_layout_guard_v7581.py` | 断言 `.focus-row` 直属子项白名单、`.rt-row-quote` 仅允许在白名单父容器 | 测试输出 |
| TC-7581-C02 | P0 | 静态守卫（CSS 显式占格） | 同上 | `.detail-split .focus-row` 与 `≤768px` 每个直属子类均有 `grid-row/grid-column`；`.focus-row-metrics` 含 flex+wrap+min-width:0；`.rt-signal-bar` 含 flex-wrap | 测试输出 |
| TC-7581-C03 | P0 | 守卫有效性负例 | 临时改坏 `.focus-row-metrics` 的 `grid-column`（或去掉 `flex-wrap`）→ 跑守卫 → 必须红；还原后绿 | 红→绿；记录在 TEST-PLAN §6 | 命令输出摘要 |
| TC-7581-C04 | P0 | 命名冲突回归 | `pytest tests/test_frontend_consistency.py tests/test_v515x_focus_list.py tests/test_ui_spacing_r7.py tests/test_spacing_grid.py tests/test_v718_ui.py -q` | 全绿（`app.css` 已重建；4px 网格合规；`qcState` 键仍 590） | 命令输出 |
| TC-7581-C05 | P0 | 指纹黄金重生成 | `QC_PARITY_REGEN=1 pytest tests/test_behavior_parity_630.py -q` → 普通模式 | 黄金只变 focus-view 预期差异；复跑绿 | 命令输出 + `git diff tests/parity_golden` |
| TC-7581-C06 | P0 | 模板编译 + 构建 + 预算 | `check-templates.js`；`npm run build`；`report_bundle_size.py --gate`；`test_bundle_budget_v534` | `checked=9 failed=0`；构建成功；体积门禁全过；首屏余量 ≥ 0 | 命令输出 |
| TC-7581-D01 | P0 | 全量回归 | `pytest tests/ -q -m "not e2e and not network"` | 0 failed（首轮失败逐条归因） | `reports/v7.58.1/pytest-full.log` |
| TC-7581-D02 | P0 | 文档回写与版本门禁 | `pytest tests/test_doc_version_truth.py tests/test_doc_version_purity_742.py tests/test_version_governance_610.py -q`；`bump_version.py --check` | 绿；5 类来源一致 = 7.58.1 | 命令输出 |
| TC-7581-D03 | P0 | 发版流水线 | `gl_pipeline.py latest/wait`；`gh run view` | GitLab master/tag 流水线 success（`deploy:manual` 不点）；GitHub CI + Docker success；三端 master/tag 一致 | 管线 id / run id / 镜像 tag |
| TC-7581-D04 | P0 | 生产部署校验 | `verify_deploy.py --version 7.58.1`；双端 health/manifest/首页注入/启动日志 | 双端 1899+ tracked 文件 diff=0、health 7.58.1 ok、self_check fail=0、restart ERROR=0、`.env` mtime 未变 | 命令输出 + `verify_deploy` 输出 |

## 4 证据归档

- 目录：`quant-calendar-dev/reports/v7.58.1/`（gitignored）
- 内容：`layout-before.json`、`layout-after.json`、`screens-before/`、`screens-after/`、`pytest-full.log`、`evidence.md` 汇总。

## 5 风险与已知假红

- 指纹黄金 `frontend_components_630.json` 会因 focus-view 模板变化而红 → 需按 T2.3 重生成（预期内，不是回归）。
- `app.css` 是生成物：改 `layout.css/responsive.css/themes-market.css` 后必须跑 `build_css.py`，否则 `test_v718_ui` 红。
- `dist` 重建后 `index-*.js` 文件名变化属正常（dist-sync 校验产物与源一致）。
- 本地旧 `logs/app.log` 可能让 SLO 门禁假红（见技能 gates.md），先看失败详情再定；本版不涉及后端。

## 6 执行结果与遗留

### 6.1 自动化与几何审计汇总

| 项 | 结果 | 证据 |
|---|---|---|
| 修复前几何审计（legacy） | focus 4 场景 FAIL（`score×price 20.2×16` / 移动 `24×16` / 宽屏 `dir` 溢出 8px）；`detector_sanity_legacy_focus` 检出重叠 | `reports/v7.58.1/layout-before.json`、`screens-before/` |
| 修复后几何审计 | **8/8 PASS**，focus 4 场景 `overlaps=0 outOfBounds=0 overflow=0` | `reports/v7.58.1/layout-after.json`、`screens-after/` |
| 静态守卫 | **7 passed**；mutation（删 `.detail-split .focus-row-metrics` 的 `grid-column`）→ **2 failed**；还原 → 7 passed | `reports/v7.58.1/guard-negative-mutation.txt` |
| 定向回归（12 文件） | **255 passed**（含指纹重生成后的 behavior parity、logic factory parity、frontend_consistency、v515x_focus_list、ui_spacing_r7、spacing_grid、v718_ui、bundle_budget_v534、portfolio、v66_watchlist_render、frontend_setup_wiring、layout_guard） | 终端输出 / 可复跑 |
| 模板 / 构建 / 预算 | `check-templates.js` `checked=9 failed=0`；`npm run build` 成功（32.4s，新 bundle `index-Bd9P9Llq.js`）；`report_bundle_size.py --gate` 全过（entry 862.4KB）；`test_bundle_budget_v534` 绿 | 终端输出 |
| 全量回归 | **5664 passed, 5 skipped, 4 deselected, 4 xfailed, 1 xpassed, 1 failed**（1458.97s）；唯一失败 `tests/test_data_lineage.py::TestPrune::test_caps_entries`：Windows `os.replace` 对 gitignored 本地 `data/lineage.json` `PermissionError [WinError 5]`（环境性文件锁，与本轮前端改动无关）；`pytest tests/test_data_lineage.py -q` 复跑 **16 passed**（多次） | `reports/v7.58.1/pytest-full.log` |

### 6.2 用例逐条状态

| TC | 状态 | 说明 |
|---|---|---|
| TC-7581-A01 | 通过 | legacy 检出重叠 20.2×16（双栏）/ 24×16（移动） |
| TC-7581-A02 / A03 / A04 / A05 | 通过 | `layout-after.json` 四场景均无重叠/越界/溢出 |
| TC-7581-A06 | 通过 | 默认带 `放量预警` 信号标签；最宽组合已覆盖 |
| TC-7581-B01 / B02 / B03 | 通过 | 历史 footer / 自选报价块 / 详情实时条 均 PASS |
| TC-7581-C01 / C02 | 通过 | 静态守卫 7 passed |
| TC-7581-C03 | 通过 | mutation 2 failed → 还原 7 passed |
| TC-7581-C04 | 通过 | 定向回归绿（qcState 仍 590；4px 网格合规；app.css 同步） |
| TC-7581-C05 | 通过 | 黄金仅 FocusView 变化；重生成后普通模式绿 |
| TC-7581-D01 | 通过（附注） | 全量 5664 passed；1 条环境性假红已单文件复验 16 passed |
| TC-7581-D02 | 通过 | 版本门禁 11 passed；`bump_version.py --check` 5 类来源一致 = 7.58.1（tag 对齐后无告警） |
| TC-7581-D03 | 通过 | GitLab master **579 success**（14 job）；tag **580** 阻塞 job 全绿（`deploy:manual` 待人工，status=manual 属预期）；GitHub CI **52510944771 success**；Docker **52510944883 success**（`build-and-push` 按 patch 版策略跳过，仅 prune-versions）；三端 `master=78739567` + tag `v7.58.1` 一致 |
| TC-7581-D04 | 通过 | `verify_deploy.py --version 7.58.1` PASS：双端 tracked **1906/1906** diff=0；health 7.58.1 ok / self_check 9-1-0；manifest `78739567`/`v7.58.1`/`f09fc4ac0170`；首页 `v=7.58.1` + `index-Bd9P9Llq.js`；重启后 ERROR=0；`.env` mtime 未变；备份 `pre-20261229-194236-ops` / `pre-20261229-194300-dev` |

### 6.3 发版与部署结果（2026-12-29 19:43 回写）

| 项 | 结果 |
|---|---|
| 提交 | `5a6a8ded`（fix）→ `a54a2f15`（docs）→ `78739567`（bump；tag `v7.58.1` 对象 `291c06ed`） |
| GitLab | master pipeline **579 success**（14 job，含 gate:unit 全量）；tag pipeline **580** 阻塞 job 全绿，`deploy:manual` 未触发（manual） |
| GitHub Actions | CI run **52510944771 success**（12m15s）；Docker run **52510944883 success**（`build-and-push` 按设计对 patch 版跳过；`prune-versions` 已执行） |
| 三端 git | gitlab / origin / synology：`master` = `78739567`、tag `v7.58.1` 一致；本地 ops ff 至 `78739567` |
| 制品 | `qc-update-7.58.1.tar.gz` sha256 `f09fc4ac0170…`，49.7 MB，2006 文件 |
| 部署 | ops + dev 7.58.0→7.58.1；备份 `pre-20261229-194236-ops` / `pre-20261229-194300-dev` |
| 线上校验 | `verify_deploy.py --version 7.58.1` **PASS**（1906/1906 diff=0、health 7.58.1、self_check 9/1/0、首页 v=7.58.1 + `index-Bd9P9Llq.js`、重启后 ERROR=0、`.env` 未覆盖） |
| 文档同步 | 提交 `docs(deploy)` 推三端并同步服务器双端 docs；GitLab 文档提交流水线结果见 EVAL §9 与 HANDOVER |

### 6.4 遗留

| 遗留 | 严重度 | 说明 | 处置 |
|---|---|---|---|
| 几何审计为组件级（真实 CSS + 模板同构 DOM），非登录态整页 E2E | P1 | 本轮无整页登录态截图验证 | 部署后人工打开「智能评估 → 重点跟踪」核对；后续可补整页 E2E |
| `test_data_lineage` 本地 Windows 文件锁假红 | 提示 | 本地 `data/lineage.json` 被占用导致 `os.replace` 失败；单文件复跑 16 passed | 以 CI Linux 全量为准；记录不掩盖 |
| WS 4401 握手（HTTP 403）遗留 | P2 | v7.58.0 已登记，未在本 patch 处理 | 后续版本处理 |

## 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v0.1 | 2026-12-29 | 初稿：16 条用例（A 几何 6 / B 回归 3 / C 守卫 6 / D 发版部署 4） |
| v1.0 | 2026-12-29 | 本地执行回写（§6.1/6.2/6.4）；发版部署待执行 |
| v1.1 | 2026-12-29 | 回写 §6.3 发版部署结果与 TC-7581-D02~D04 状态 |
