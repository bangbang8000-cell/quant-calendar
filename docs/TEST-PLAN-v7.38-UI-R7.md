# 测试计划 — 全站内容留白与间距规范化（v7.38 / UI-R7）

- 版本：v7.38-UI-R7
- 日期：2026-12-10
- 关联：[PRD-v7.38-UI-R7.md](PRD-v7.38-UI-R7.md)、[DEV-PLAN-v7.38-UI-R7.md](DEV-PLAN-v7.38-UI-R7.md)
- 测试类型：UI 布局回归 + DOM 度量 + 静态 CSS 断言 + 全量非 e2e

---

## 1. 测试环境

| 项 | 值 |
|---|---|
| 服务 | `http://127.0.0.1:8000/` |
| 账号 | admin / admin |
| 桌面视口 | 1600×1000 |
| 移动视口 | 390×844 |
| 主题 | 亮色为主，暗色抽查 |
| 工具 | Playwright（`/tmp/pwlibs`）、pytest、`scripts/audit_ui.py` |
| 基线截图 | `docs/ui-audit/spacing-audit/`（评估阶段） |

## 2. 范围

- 择时雷达
- 短线复盘 6 页：概览、市场复盘、涨停池、龙虎榜、板块资金、盘中复盘
- 智能评估 7 页：概览、重点跟踪、我的自选、评估历史、评估分析、组合持仓、问股历史
- 兼容巡检：研究记录、数据字典、执行历史、系统状态、数据源健康、调度任务、通知中心、用户与权限、关于

## 3. 用例

### 3.1 表格与首列（FR-S1）

| ID | 用例 | 步骤 | 预期 |
|---|---|---|---|
| TC-01 | 小号表格 cell 间距 | 在任一 shortterm 页读取首个 `.el-table--small .cell` | `padding-left = 12px`、`padding-right = 12px` |
| TC-02 | 首列文字距卡片 | 13 个重点页，读取首列文本 `Range.left` 与最近 `.card` 左边界 | 普通表格 ≥28px；矩阵 ≥20px |
| TC-03 | 无新增横向滚动 | 逐页读取 `.el-table__body-wrapper` 的 `scrollWidth/clientWidth` | `scrollWidth ≤ clientWidth + 1`；白名单页除外 |
| TC-04 | 列内容不截断 | 抽查每表关键列（股票名、日期、金额） | 内容完整或省略号 + tooltip，不出现半字裁切 |
| TC-05 | 矩阵表例外 | 择时矩阵读取 `.qc711-matrix-table .cell` | `padding = 4px`；8 列不重叠、不溢出 |

### 3.2 卡片（FR-S2）

| ID | 用例 | 步骤 | 预期 |
|---|---|---|---|
| TC-06 | 短线卡片内边距 | 短线 6 页读取 `.shortterm-page-root .card` | `padding = 16px`；移动 `12px` |
| TC-07 | 矩阵卡左右内边距 | 择时雷达读取 `.qc711-matrix-card` | 左 `16px`、右 `56px`（≥1024px）；1024 以下右 16px |

### 3.3 左栏列表（FR-S3）

| ID | 用例 | 步骤 | 预期 |
|---|---|---|---|
| TC-08 | 市场复盘日期项 | 读取 `.market-review-date-item` | `padding-left = 16px`；选中态同样 16px |
| TC-09 | 复盘日历日期项 | 读取 `.shortterm-date-item` | 同上 |
| TC-10 | 日期文本距卡片 | 市场复盘首项文本 `Range.left` − 卡片左 | ≥32px |
| TC-11 | 评估历史留白 | 评估历史展开一个月，读取首个列表文本距卡片 | ≤72px，且 ≥64px |
| TC-12 | 分组头 | 读取 `.date-group-header` | 左右 padding 16px |
| TC-13 | 今日多时点行距 | 读取 `.focus-row` | `row-gap = 8px`；水平 padding 16px（移动 12px） |

### 3.4 择时矩阵（FR-S4）

| ID | 用例 | 步骤 | 预期 |
|---|---|---|---|
| TC-14 | 聚合 chips 行距 | 读取 `.qc711-matrix-aggregate` | `gap = 8px`；上 8px、下 4px |
| TC-15 | chip 内边距 | 读取 `.qc711-agg-chip` | `padding = 4px 12px`；行高 ≥18px |
| TC-16 | 图例与契约分行 | 检查 `.qc711-legend` 与后一个 `.text-sm-tertiary` 的 `top` | 分属两行（`top` 差 > 0），文案不变 |
| TC-17 | 说明文字 | 读取图例后的说明行 | `line-height ≥1.5`；无额外压缩 |
| TC-18 | 图例完整性 | 检查 5 个图例 chip 与「查看口径」 | 全部可见，不换行错位 |
| TC-19 | 卡片增高 | 对比基线 314px | 增量 ≤32px（≤346px） |

### 3.5 移动端与主题（兼容）

| ID | 用例 | 步骤 | 预期 |
|---|---|---|---|
| TC-20 | 移动端间距 | 390×844 复测短线 2 页、智能评估 2 页、择时雷达 | 卡片 12px、表格 cell 8px、列表项 12px；无横向溢出 |
| TC-21 | 暗色主题 | 切换暗色后抽查择时矩阵与市场复盘 | 间距同亮色，无对比度/边框异常 |

### 3.6 门禁与回归

| ID | 用例 | 命令/步骤 | 预期 |
|---|---|---|---|
| TC-22 | 静态 CSS 断言 | `pytest -q tests/test_ui_spacing_r7.py` | 全部通过（12px、16px、20px、8px、56px 等关键字） |
| TC-23 | UI 预算 | `python3 scripts/audit_ui.py --check` | 通过；`!important` ≤252（不增加）；`app.css` 增量 ≤2KB |
| TC-24 | 全量回归 | `pytest -q -m "not e2e"` | 通过；仅允许既有 `test_jobs_pause_v712` 竞态失败（需注明） |
| TC-25 | 截图归档 | 14 页桌面 + 4 页移动 | 存入 `docs/ui-audit/spacing-r7/`，与基线对比 |

## 4. 自动化建议

1. **静态断言**（新增 `tests/test_ui_spacing_r7.py`）：
   - 读取 `frontend/css/app.css` 或源 CSS，断言关键选择器与值存在；
   - 断言模板中图例/契约已拆为两个元素；
   - 断言未新增 `!important` 到 `.el-table--small .cell`。
2. **DOM 度量脚本**（建议新增 `scripts/audit_spacing_r7.py`，Playwright）：
   - 登录后遍历 13 个页面；
   - 输出每页首个表格 `cell padding`、首列文本距卡片、`scrollWidth/clientWidth`、卡片 padding；
   - 以 JSON 输出，便于人工比对与回归。
3. **截图**：固定 1600×1000 与 390×844，命名 `NN-page[-mobile].png`。

## 5. 准入 / 准出

**准入**

- PRD、DEV-PLAN 评审通过；
- 基线截图与测量数据已归档；
- 服务与测试依赖可用。

**准出**

- TC-01～TC-25 全部通过（白名单除外）；
- 无 P1/P2 缺陷，P3 缺陷有明确处理结论；
- `audit_ui` 与全量测试通过；
- 截图与 ACCEPTANCE 更新完成。

## 6. 缺陷分级

| 级别 | 定义 | 示例 |
|---|---|---|
| P1 | 布局破坏/内容不可用 | 表格横向溢出遮挡、矩阵列重叠、首列被悬浮球覆盖 |
| P2 | 规范未达标 | 首列 28px 未达成、列表 32px 未达成、矩阵行距仍 4px |
| P3 | 视觉微差 | 个别页面 1–2px 偏差、暗色下边框差异 |

## 7. 白名单（允许横向滚动）

- 龙虎榜
- 执行历史
- 用量统计
- 其他列数 >10 且内容不可压缩的表格（需在测试记录中登记）

## 8. 交付证据

- 14 页桌面截图 + 4 页移动截图
- DOM 度量 JSON
- `tests/test_ui_spacing_r7.py` 运行结果
- `audit_ui.py --check` 输出
- 全量测试摘要
