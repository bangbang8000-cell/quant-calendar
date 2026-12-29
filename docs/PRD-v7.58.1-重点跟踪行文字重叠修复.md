# v7.58.1 PRD：重点跟踪行文字重叠修复 + 布局防再发守卫

| 项 | 内容 |
|---|---|
| 文档版本 | **v1.0（已实施 · 验收落定）** |
| 日期 | 2026-12-29 |
| 状态 | 已批准（大师授权：拍板按学徒建议；见 EVAL §6） |
| 依据 | `docs/EVAL-v7.58.1-重点跟踪行文字重叠与布局守卫评估.md` v1.0 |
| 版本 | **v7.58.1**（patch；基线 7.58.0 / `9cd0b50f`） |
| 关联 | `docs/DEV-PLAN-v7.58.1-重点跟踪行文字重叠修复.md`、`docs/TEST-PLAN-v7.58.1-重点跟踪行文字重叠修复.md`、`docs/UI-LAYOUT-GUARD.md` |

## 1. 背景与目标

- 背景：v7.58.0 在重点跟踪行插入 `.rt-row-quote`（实时价/涨跌幅/信号），但该行是「子项全部显式占格」的 CSS Grid；新子项自动落位到 28px 状态列且 `nowrap` 溢出，压在第二行「评分 xx」上（截图可见，几何审计已复现 35.6×16px 重叠）。
- 目标：① 彻底修复该重叠（三种布局模式：宽屏 5 列 / 双栏 `.detail-split` 2 行 / `≤768px` 窄屏）；② 行内信息增多时换行而不叠字；③ 建立静态守卫 + 真实 CSS 几何审计 + 规范文档，防止同类问题再发；④ 不改任何后端/接口/数据语义，可随时回滚到 7.58.0。

## 2. 需求清单（FR）

| FR | 优先级 | 描述 | 验收判据（可判定） |
|---|---|---|---|
| FR-7581-U01 重点跟踪行结构收口 | P0 | `frontend/js/components/focus-view.js` 模板：把 `.focus-row-score` 与 `.rt-row-quote` 收进 `<span class="focus-row-metrics">`；`.focus-row` 直属子项固定为 5 个（status/name/tier/metrics/dir） | 模板断言：`.focus-row` 直属子项类名 ∈ 白名单且恰好 5 个；`.rt-row-quote` 不在直属层；几何审计 `focus_detail_split / focus_detail_split_narrow / focus_wide / focus_mobile` 四场景 `overlaps=0 / outOfBounds=0 / perItemOverflow=0` |
| FR-7581-U02 显式占格 + 换行兜底 | P0 | `frontend/css/layout.css`：新增 `.focus-row-metrics{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:4px 8px;min-width:0}` 与 `.detail-split .focus-row-metrics{grid-row:2;grid-column:2;justify-content:flex-start}`；`frontend/css/responsive.css` 的 `@media(max-width:768px)` 加 `.focus-row-metrics{grid-row:2;grid-column:2;justify-content:flex-start}`；`.rt-signal-bar` 补 `flex-wrap:wrap`；`.detail-split .watchlist-quote` 保持 `flex-wrap:wrap` | CSS 断言：上述规则逐条存在；新增间距为 4px 网格（`test_spacing_grid` 绿）；几何审计全场景通过 |
| FR-7581-U03 视觉与信息不回归 | P1 | 宽屏列序：状态｜名称｜档位｜评分+报价（居中）｜方向；双栏第 2 行：评分+报价（左对齐）｜方向；涨跌色（`is-up` 红 / `is-down` 绿）与信号标签样式保留；无报价行不塌陷；行高随内容自动增高 | 审计场景 DOM 文本齐全（评分、价格、涨跌幅、信号、方向均可见）；CSS 规则保留 `.rt-row-quote .is-up/.is-down` 颜色；无报价行时 `.focus-row-metrics` 仅含评分仍成行（静态断言 `v-if` 仍在） |
| FR-7581-T01 静态守卫测试 | P0 | 新增 `tests/test_ui_layout_guard_v7581.py`：① `.focus-row` 直属子项白名单；② `.rt-row-quote` 全站只允许出现在白名单父容器（`.focus-row-metrics` / `.history-footer`）；③ `.focus-row-metrics` 规则含 flex + wrap + min-width:0；④ `.detail-split .focus-row` 与 `≤768px` 的每个直属子类都有显式 `grid-row/grid-column`；⑤ `.rt-signal-bar` 含 `flex-wrap` | 该测试文件通过（`pytest tests/test_ui_layout_guard_v7581.py -q` 绿），且故意破坏任一条（如去掉 metrics 的 grid-column）会红（负例在评审时验证记录） |
| FR-7581-T02 浏览器几何审计 | P0 | 新增 `tests/e2e/layout_overlap_audit.py`（Playwright，真实 `app.css`+`element-plus.css`，模板同构 DOM）：8 场景；`--legacy-dom` 可复现旧结构；`--json-out` 出报告 | 不带 `--legacy-dom` 运行退出码 0、`RESULT: PASS`；带 `--legacy-dom` 时 legacy 与 focus 场景检出重叠（检测器有效性自证） |
| FR-7581-T03 回归与门禁 | P0 | 全量 pytest 0 failed；`node frontend/scripts/check-templates.js` = `checked=9 failed=0`；`cd frontend && ../.venv/Scripts/python.exe scripts/build_css.py` 后 `tests/test_v718_ui.py` 绿；`npm run build` 产物入库（dist-sync）；`tests/test_behavior_parity_630.py` 指纹黄金重生成（focus-view 变化）；`report_bundle_size.py --gate` 绿；`tests/test_bundle_budget_v534.py` 绿（不新增首屏文件） | 每项命令输出为证；证据归档 `reports/v7.58.1/` |
| FR-7581-D01 规范与技能门禁 | P1 | 新增 `docs/UI-LAYOUT-GUARD.md`（grid 显式行新增子项规则、行内信息容器规则、改行内结构必跑几何审计）；`.workbuddy/skills/qc-release-workflow/references/gates.md` 追加「布局几何门禁」条目（私有区，不入库） | 文档存在且被 TEST-PLAN 引用；skill 校验仍通过；`git ls-files | grep -iE "workbuddy|qc-release-workflow"` 为空 |

## 3. 非功能约束

- **零后端改动**：不改 `backend/`、不改 API/WS 协议。
- **预算**：不新增首屏静态 JS 文件（仅改既有 `focus-view.js` 模板字符串，体积变化在 1KB 内）；首屏余量保持 > 0。
- **样式**：新增 CSS 间距全部落在 4px 网格（`gap: 4px 8px` 可写为 `var(--qc-space-1) var(--qc-space-2)`）；`app.css` 必须由 `build_css.py` 重新生成（`test_v718_ui.py` 强校验）。
- **兼容**：旧协议/旧数据无影响；无新增 `qcState` 键（仍 590）。
- **可回滚**：回滚锚点 `v7.58.0`（`9cd0b50f`）；改动仅前端模板/CSS/测试/文档。

## 4. 验收总表（AC）

| AC | 判据 | 对应 FR |
|---|---|---|
| AC-1 | 几何审计全场景 PASS（8 场景；含 legacy 负例自证） | FR-7581-U01/U02/T02 |
| AC-2 | 静态守卫测试通过，并验证「抽掉关键 CSS 会红」 | FR-7581-T01 |
| AC-3 | 模板编译 9/0；`app.css` 与源同步（`test_v718_ui`）；dist 重建；预算门禁绿 | FR-7581-T03 |
| AC-4 | 全量 pytest 0 failed（含指纹黄金重生成后） | FR-7581-T03 |
| AC-5 | 规范文档 + 技能门禁条目落地；私有区未入库 | FR-7581-D01 |
| AC-6 | 发版 v7.58.1 三端 + CI 绿；部署双端 health=7.58.1、`verify_deploy.py` diff=0、重启后 ERROR=0 | 全量 |

## 5. 明确不做 / 延后

- 不重排评估历史行、自选行、个股详情实时条的既有视觉结构（审计已证无重叠）。
- 不重构全站 grid/flex 体系（股票行/美林卡/页壳仅登记入守则）。
- 不处理 v7.58.0 已登记的 WS 4401 握手（HTTP 403）遗留。
- 不做整页登录态 Playwright E2E（本轮用组件级真实 CSS 几何审计；部署后人工扫一眼写入遗留）。

## 6. 偏差登记

| # | 偏差 | 原因 | 授权/处理 |
|---|---|---|---|
| 1 | 初始「给 `.rt-row-quote` 单独加 grid 占格」方案改为「收进 `.focus-row-metrics`」 | 第 2 行第 2 列已被 `.focus-row-score` 占用，单独放置仍重叠 | 属修复实现细节，未改 FR 语义；EVAL §8.2 已记 |
| 2 | 除模板/CSS 外还改了 `app.css`（生成物）、`dist`（bundle 更名 `index-Bd9P9Llq.js`）、组件指纹黄金 | 生成物同步规则与模板变更的预期指纹变化 | 预期内，已入库 |
| 3 | 本地全量回归 1 条环境性假红（`test_data_lineage::TestPrune::test_caps_entries`，Windows `os.replace` PermissionError） | 本机 gitignored `data/lineage.json` 文件锁；单文件复跑 16 passed | 如实记录，未改判据绕过；以 CI Linux 全量为准 |

## 7. 验收状态落定

| FR | 状态 | 证据 |
|---|---|---|
| FR-7581-U01 | **达成** | `focus-view.js` 模板：`.focus-row` 直属子项白名单 5 项、`.rt-row-quote` 在 `.focus-row-metrics` 内（`test_ui_layout_guard_v7581.py` 3 条模板断言）；几何审计 focus 4 场景 `overlaps=0/outOfBounds=0/overflow=0`（`layout-after.json`） |
| FR-7581-U02 | **达成** | `layout.css` `.focus-row-metrics` 含 `display:flex; flex-wrap:wrap; min-width:0`；`.detail-split .focus-row-metrics{grid-row:2;grid-column:2}`；`responsive.css` ≤768px 同规则；`.rt-signal-bar` / `.watchlist-quote` 含 `flex-wrap:wrap`（静态断言 + `layout-after.json`） |
| FR-7581-U03 | **达成** | 宽屏/双栏/移动三态 DOM 文本齐全（评分/价格/涨跌幅/信号/方向）且零重叠；涨跌色类 `is-up/is-down` 保留；无报价行不塌陷（`v-if="rtRow(...)"` 仍在 `.focus-row-metrics` 内） |
| FR-7581-T01 | **达成** | `pytest tests/test_ui_layout_guard_v7581.py -q` → **7 passed**；故意删 `grid-column: 2` → **2 failed**，还原后 7 passed（`reports/v7.58.1/guard-negative-mutation.txt`） |
| FR-7581-T02 | **达成** | `layout_overlap_audit.py` 8 场景 **RESULT: PASS**；带 `--legacy-dom` 时 focus 4 场景 FAIL（复现修复前）；JSON + 截图归档 `reports/v7.58.1/` |
| FR-7581-T03 | **达成（附环境假红说明）** | 定向 255 passed；`check-templates.js` checked=9 failed=0；`build_css.py` 后 `test_v718_ui` 绿；`npm run build` 成功；`report_bundle_size.py --gate` 全过；指纹黄金仅 FocusView 变化并复跑绿；全量 5664 passed / 1 failed（环境性 `test_data_lineage`，单文件复跑 16 passed） |
| FR-7581-D01 | **达成** | `docs/UI-LAYOUT-GUARD.md` 已入库；技能 `references/gates.md` 补条目（`.workbuddy/` 未入库：`git ls-files | grep -iE "workbuddy|qc-release-workflow"` 为空）；`quick_validate.py` Skill is valid |

**验收总表**：AC-1~AC-5 由自动化/几何审计证据达成；AC-6 在发版部署环节落定（见 TEST-PLAN §6）。

## 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v0.1 | 2026-12-29 | 初稿：基于 EVAL v1.0 与拍板结论 D1–D6 |
| v1.0 | 2026-12-29 | 实施完成：验收状态落定 + 偏差登记 |
