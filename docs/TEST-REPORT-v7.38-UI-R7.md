# 测试报告 — 全站 UI 间距优化（v7.38 / UI-R7）

- 报告日期：2026-12-10
- 测试对象：R7 全站内容留白与间距规范化 + R6 美林时钟遗留视觉项
- 关联文档：[PRD-v7.38-UI-R7.md](PRD-v7.38-UI-R7.md)、[DEV-PLAN-v7.38-UI-R7.md](DEV-PLAN-v7.38-UI-R7.md)、[TEST-PLAN-v7.38-UI-R7.md](TEST-PLAN-v7.38-UI-R7.md)
- 测试结论：**通过**（25/25 用例通过，CI 流水线 #107 全绿）

---

## 1. 测试摘要

| 项 | 结果 |
|---|---|
| 用例总数 | 25 |
| 通过 | 25 |
| 失败 | 0 |
| P1/P2 缺陷 | 0（实施过程中发现 3 项，均已修复关闭） |
| 全量非 e2e | 5318 passed / 3 skipped / 2 xfailed |
| 新增静态断言 | 9 项，全部通过 |
| 设计系统门禁 | `!important 252`（预算 275）、版本前缀类 58（预算 58）、契约层无裸 px |
| CI 流水线 | #107 SUCCESS（14 个 job 全通过） |
| 截图证据 | 21 张（14 桌面 + 4 移动 + 1 局部 + 2 暗色） |

## 2. 测试环境

| 项 | 值 |
|---|---|
| 服务 | `http://127.0.0.1:8000/` |
| 账号 | admin / admin |
| 桌面视口 | 1600×1000 |
| 移动视口 | 390×844 |
| 主题 | 亮色（主测）+ `dark-pro`（抽查） |
| 浏览器 | Chromium（Playwright headless） |
| Python | `.venv-ops`（pytest / Playwright） |
| Node | v22.14.0（Vite 构建） |

## 3. 测试范围

- 择时雷达（矩阵、聚合 chips、图例、口径说明）
- 短线复盘 6 页：复盘概览、市场复盘、涨停池、龙虎榜、板块资金、盘中复盘
- 智能评估 7 页：概览、重点跟踪、我的自选、评估历史、评估分析、组合持仓、问股历史
- 兼容巡检：研究记录、数据字典、执行历史、系统状态、数据源健康、调度任务、通知中心、用户与权限、关于

## 4. 用例执行明细

### 4.1 表格与首列（FR-S1）

| ID | 用例 | 实测 | 结果 |
|---|---|---|---|
| TC-01 | small 表格 cell 间距 | `padding-left/right = 12px` | PASS |
| TC-02 | 首列文字距卡片 | 短线 4 页 29–30px；矩阵 22px（≥20） | PASS |
| TC-03 | 无新增横向滚动 | 14 页 `scrollWidth − clientWidth = 0` | PASS |
| TC-04 | 列内容不截断 | 抽查涨停池、龙虎榜、板块资金、评估分析、组合持仓 | PASS |
| TC-05 | 矩阵表例外 | cell 4px；8 策略列不重叠、无溢出 | PASS |

### 4.2 卡片安全区（FR-S2）

| ID | 用例 | 实测 | 结果 |
|---|---|---|---|
| TC-06 | 短线卡片内边距 | 短线 5 页 16px；市场复盘 16px；移动 12px | PASS |
| TC-07 | 矩阵卡左右内边距 | 左 16px / 右 56px（≥1024px）；窄屏右 16px | PASS |

### 4.3 左栏列表（FR-S3）

| ID | 用例 | 实测 | 结果 |
|---|---|---|---|
| TC-08 | 市场复盘日期项 | `padding-left = 16px`；选中态 16px | PASS |
| TC-09 | 复盘日历日期项 | 16px；选中态 16px | PASS |
| TC-10 | 日期文本距卡片 | 约 32px（卡片 16 + 列表项 16） | PASS |
| TC-11 | 评估历史留白 | 69px（目标 64–72px） | PASS |
| TC-12 | 分组头 | 左右 padding 16px | PASS |
| TC-13 | 今日多时点行距 | `row-gap 8px`、水平 padding 16px | PASS |

### 4.4 择时矩阵（FR-S4）

| ID | 用例 | 实测 | 结果 |
|---|---|---|---|
| TC-14 | 聚合 chips 行距 | `gap 8px`；上 8px、下 4px | PASS |
| TC-15 | chip 内边距 | `padding 4px 12px`、行高 18px | PASS |
| TC-16 | 图例与契约分行 | 图例 top 483、说明 top 505，分属两行 | PASS |
| TC-17 | 说明文字 | 行高 1.5，未压缩 | PASS |
| TC-18 | 图例完整性 | 5 个图例 chip + 「查看口径」全部可见 | PASS |
| TC-19 | 卡片增高 | 314 → 344px（+30，≤32） | PASS |

### 4.5 移动端、主题与门禁

| ID | 用例 | 实测 | 结果 |
|---|---|---|---|
| TC-20 | 移动端间距 | 390×844：卡片 12px、表格 cell 8px、列表项 12px、无横向溢出 | PASS |
| TC-21 | 暗色主题 | `dark-pro`：chips gap 8px、矩阵 overflow 0、市场复盘卡片 16px | PASS |
| TC-22 | 静态断言 | `tests/test_ui_spacing_r7.py` 9 项通过 | PASS |
| TC-23 | UI 预算 | `!important 252`（≤275）、版本前缀类 58（≤58）、契约层无裸 px | PASS |
| TC-24 | 全量回归 | 5318 passed / 3 skipped / 2 xfailed，无失败 | PASS |
| TC-25 | 截图归档 | 21 张已归档至 `docs/ui-audit/spacing-r7/` | PASS |

## 5. 优化前后度量对比

| 指标 | 优化前 | 优化后 | 变化 |
|---|---:|---:|---:|
| small 表格 cell 水平 padding | 8px | 12px | +4px |
| 短线表格首列文字距卡片 | 20–21px | 29–30px | +9px |
| 短线 / 市场复盘卡片内边距 | 12px | 16px | +4px |
| 日期列表项水平 padding | 12–14px | 16px | +2–4px |
| 日期项选中态 padding-left | 12px（左跳 2px） | 16px（无跳动） | 修复 |
| 评估历史文字距卡片 | 87px | 69px | −18px |
| `focus-row` 行内间距 | 4px | 8px | +4px |
| 矩阵聚合 chips 行距 | 4px | 8px | +4px |
| 矩阵 chip 水平 padding | 8px | 12px | +4px |
| 矩阵卡左内边距 | 12px | 16px | +4px |
| 矩阵卡高度 | 314px | 344px | +30px |
| 14 页表格横向溢出 | 0 | 0 | 无回归 |

## 6. 自动化与门禁结果

### 6.1 新增静态断言（9 项）

文件：[tests/test_ui_spacing_r7.py](../tests/test_ui_spacing_r7.py)

覆盖：表格 cell、短线/市场复盘卡片、矩阵卡、日期列表（含选中态）、`focus-row`、`records-indent`、矩阵聚合/chip、分组头、图例与契约分行。

结果：9 passed。

### 6.2 全量回归

```text
5318 passed, 3 skipped, 2 deselected, 2 xfailed, 306 warnings in 305.22s
```

- 无失败；此前的 `test_jobs_pause_v712` 竞态本轮未复现。

### 6.3 设计系统门禁

```text
!important 252 处
模板类名 1515 个 / 版本前缀 58 个
✓ UI 预算检查通过 (!important=252, 版本前缀类=58)
```

### 6.4 GitLab CI/CD

| 流水线 | Commit | 结果 | 说明 |
|---|---|---|---|
| #106 | `92084b5f` | FAILED | `gate:ui-system` 发现契约层 9 处裸 px 间距 |
| #107 | `20033a88` | **SUCCESS** | 修复后全绿；14 个 job 全部通过 |

#107 通过项：bootstrap、security:deps / saj / secrets / static、gate:calendar-container / coverage-modules / perf / pit / rbac / split-parity / ui-system / unit、build:dist-sync。

部署说明：master 流水线不部署；`deploy:manual` 仅 `v*` tag 人工触发，本次未执行。

## 7. 缺陷记录（均已关闭）

| ID | 级别 | 描述 | 修复 |
|---|---|---|---|
| DEF-01 | P2 | CI `gate:ui-system` 报契约层 9 处裸 px 间距（非 R7 新引入，随整树提交暴露） | 改为 `var(--qc-space-*)`，提交 `20033a88` |
| DEF-02 | P2 | 市场复盘复用 research 组件，不在 `.shortterm-page-root` 内，卡片仍为 12px | 新增 `.market-review-card { padding: 16px }` |
| DEF-03 | P3 | 新增 `.qc711-matrix-legend/contract` 触发版本前缀类预算（59 > 58） | 复用现有 `.qc711-note` / `.qc711-legend` / `.text-sm-tertiary` |
| DEF-04 | P3 | `records-indent` 18px 非 4px 网格 | 改为 16px，实测 69px，仍满足 ≤72px |

## 8. 截图证据

目录：[docs/ui-audit/spacing-r7/](ui-audit/spacing-r7/)

| 文件 | 内容 |
|---|---|
| `01-timing.png` / `01b-timing-matrix.png` | 择时雷达整页 / 矩阵卡局部 |
| `02-shortterm-overview.png` | 短线复盘概览 |
| `03-shortterm-market-review.png` | 市场复盘（左日期列表） |
| `04-shortterm-ztpool.png` | 涨停池 |
| `05-shortterm-lhb.png` | 龙虎榜 |
| `06-shortterm-sector.png` | 板块资金（表格首列） |
| `07-shortterm-intraday.png` | 盘中复盘 |
| `08-ai-overview.png` | 智能评估概览 |
| `09-ai-focus.png` | 今日多时点 |
| `10-ai-watchlist.png` | 我的自选 |
| `11-ai-history.png` | 评估历史 |
| `12-ai-evaluation.png` | 评估分析 |
| `13-ai-portfolio.png` | 组合持仓 |
| `14-ai-chat-history.png` | 问股历史 |
| `01-timing-mobile.png` / `03-shortterm-market-review-mobile.png` / `06-shortterm-sector-mobile.png` / `11-ai-history-mobile.png` | 4 页移动端 |
| `15-timing-dark.png` / `16-market-review-dark.png` | 暗色主题抽查 |

## 9. 遗留与风险

1. **矩阵卡右侧 56px**：为 AI 悬浮球避让，属设计约束，视觉上仍左右不对称；本轮只补左侧到 16px。
2. **1px 级取整**：评估历史实测 69px（计算值 68px），由边框与取整造成，不影响验收。
3. **宽表白名单**：本轮 14 页均未触发横向滚动，白名单未实际启用；后续新增宽表仍需按 TC-03 检查。
4. **#106 失败记录**：保留为历史，不代表最终状态；最终以 #107 为准。

## 10. 结论

R7 间距优化已按 PRD 全部落地：表格首列、短线卡片、左栏列表、评估历史、择时矩阵五项均达到验收标准，14 页无新增横向滚动，移动端与暗色主题通过抽查。静态断言、全量回归、设计系统门禁与 GitLab CI 均通过，**本轮测试通过，可进入验收归档**。
