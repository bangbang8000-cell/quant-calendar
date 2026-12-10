# 全站内容留白与间距评估报告

- 评估日期：2026-12-10
- 评估范围：择时雷达、短线复盘（6 个二级页）、智能评估（7 个二级页）及同构的表格/列表页面
- 方法：运行态截图（1600×1000）+ DOM 实测（元素尺寸、padding、gap、line-height、首列文本起点）+ CSS 规则溯源
- 结论用途：供产品评审后编写 PRD 与开发/测试计划，本轮不改代码

---

## 1. 结论

用户提出的两个感受都能被实测数据证实，且不是单页问题，而是**缺少一套统一的“内容安全区 / 列表首列留白 / 纵向节奏”规范**：

1. **择时信号矩阵辅助信息区纵向过密**：8 个聚合 chips 两行之间仅 4px，chips 与工具行、图例行、口径说明之间均为 8px；chip 上下 padding 仅 4px；卡片左右内边距为 12px / 56px，明显不对称。
2. **左栏列表与表格首列留白偏小**：所有 `size="small"` 表格的单元格水平 padding 为 8px；短线复盘卡片内边距 12px，首列文字距卡片约 20–21px；左栏列表项水平 padding 8–12px，短线页比智能评估页（16px）更紧。
3. **页面之间不一致**：短线复盘卡片 12px、智能评估卡片 16px；表格首列 8px、矩阵表 4px；列表项 8/12/16px 混用。用户在不同二级菜单间切换时会产生“有的页面局促、有的页面正常”的观感。

建议做一轮**系统级留白规范化**：以 16px 内容安全区为基线，统一表格首列、列表项、卡片内边距与纵向节奏（8/12/16），并保留矩阵表、K 线等必要例外。改动集中在组件级 CSS，不需要逐页改模板，不涉及业务逻辑。

---

## 2. 实测数据

### 2.1 择时信号矩阵卡片

| 元素 | 实测 | 问题 | 建议 |
|---|---:|---|---|
| 卡片内边距 | `12px 56px 12px 12px` | 左右严重不对称，左侧局促、右侧大片空白 | `16px`（右侧 16，滚动条用 `scrollbar-gutter` 处理） |
| 聚合 chips 容器 | `gap: 4px`、`margin-top: 8px`、高 58px（2 行） | 两行 chips 之间只有 4px，纵向粘连 | `gap: 8px`、`margin: 12px 0` |
| 单个 chip | 239×27px，`padding: 4px 8px`，字号 12px | 上下 padding 过小，两行叠在一起显拥挤 | `padding: 6px 10px`，行高 1.5 |
| 工具行 | 高 32px，`gap: 12px`、`margin-bottom: 8px` | 与聚合区/表格之间只有 8px | 上下各 12px |
| 图例 chips | 76×22px，`padding: 0 8px`、行高 20px | 与右侧「Overlay 契约不变…」挤在同一行 | 图例独立一行，说明文字另起一行，间距 8px |
| 底部解读 | 字号 12px、行高 18px（1.5）、`margin-top: 8px` | 行高可读，但与表格距离偏小 | `margin-top: 12px`，行高 1.6 |
| 表格单元格 | 水平 padding 4px | 8 策略列宽度受限，属于刻意压缩 | 保留 4–8px，仅首列补到 8px |

证据：[01-timing-matrix.png](ui-audit/spacing-audit/01-timing-matrix.png)、[02-timing-page.png](ui-audit/spacing-audit/02-timing-page.png)

### 2.2 表格首列留白（短线复盘 / 智能评估）

| 页面 | 表格首列文字距卡片左 | 单元格水平 padding | 卡片内边距 | 评价 |
|---|---:|---:|---:|---|
| 短线复盘 · 板块资金 | 21px | 8px | 12px | 偏紧 |
| 短线复盘 · 涨停池 | 20px | 8px | 12px | 偏紧 |
| 短线复盘 · 龙虎榜 | 20px | 8px | 12px | 偏紧 |
| 择时雷达 · 矩阵 | 22px | 4px | 12px | 首列更紧 |
| 智能评估 · 评估分析 | 24px | 8px | 16px | 基本正常 |
| 设置 / 关于 | 约 24–28px | — | 16px | 正常基线 |

规则溯源：Element Plus `size="small"` 表格使用 `.el-table--small .cell { padding: 0 8px }`；项目未覆盖，因此所有小号表格首列只有 8px 单元格内边距。加上短线页卡片 12px，首列视觉留白仅 20px 左右。

证据：[04-shortterm-sector.png](ui-audit/spacing-audit/04-shortterm-sector.png)、[05-ai-evaluation.png](ui-audit/spacing-audit/05-ai-evaluation.png)

### 2.3 左栏列表项留白

| 组件 | 实测 padding | 文本距列表项左 | 文本距卡片左 | 评价 |
|---|---:|---:|---:|---|
| 市场复盘日期项 `.market-review-date-item` | 8px 12px | 15px | 约 29px | 偏紧 |
| 复盘日历 `.shortterm-date-item` | 8px 12px 8px 14px | — | — | 偏紧（列表未加载时用骨架） |
| 评估历史 `.ai-history-item` | 8px（含 checkbox） | 35px | 约 87px | 视觉尚可，水平 padding 本身偏小 |
| 我的自选 `.watchlist-item` | 8px（含 checkbox） | 36px | 约 87px | 同上 |
| 今日多时点 `.focus-row` | 8px 12px | 53px | 约 70px | 间距够，但行内 4px 过密 |
| 日期分组头 `.date-group-header` | 8px 12px | 58px | 约 74px | 可接受 |

规律：**带 checkbox 的列表靠内部元素撑出留白，纯文本列表（复盘日期、市场复盘）直接暴露 12px 的局促**；这也是“短线复盘看起来更贴边”的原因。

证据：[03-shortterm-market-review.png](ui-audit/spacing-audit/03-shortterm-market-review.png)、[06-ai-history.png](ui-audit/spacing-audit/06-ai-history.png)、[07-ai-watchlist.png](ui-audit/spacing-audit/07-ai-watchlist.png)、[09-ai-focus.png](ui-audit/spacing-audit/09-ai-focus.png)

### 2.4 卡片内边距与纵向节奏

| 场景 | 实测 | 说明 |
|---|---|---|
| 短线复盘内容卡 | `padding: 12px` | 比智能评估紧 4px |
| 智能评估内容卡 | `padding: 16px` | 作为基线 |
| 择时矩阵卡 | `12px 56px 12px 12px` | 左右不对称 |
| 卡片间距 | 8 / 12 / 16px 混用 | 短线 12、智能评估 16 |
| 列表行高 | focus-row 内 grid `gap: 4px` | 名称与评分两行过近 |
| 说明文字 | 12px / 行高 18px | 行高 1.5，偏低但可接受 |

---

## 3. 问题清单（可直接转 PRD）

| ID | 优先级 | 问题 | 影响页面 | 建议 |
|---|---|---|---|---|
| SP-01 | P1 | 择时矩阵聚合 chips 行距 4px、chip 上下 padding 4px | 择时雷达 | 行距 8、chip `6px 10px`、聚合区上下 12 |
| SP-02 | P1 | 矩阵卡左右 padding 12 / 56 不对称 | 择时雷达 | 统一 16，右侧滚动条用 `scrollbar-gutter: stable` |
| SP-03 | P1 | 小号表格首列单元格 padding 8px，短线首列总留白约 20px | 短线复盘 6 页、智能评估 7 页、研究记录、数据字典、执行历史 | `.el-table--small .cell` 水平 12px；卡片 16px |
| SP-04 | P1 | 短线卡片 `padding: 12px`，与智能评估 16px 不一致 | 短线复盘全部二级页 | 作用域内统一 16px（移动 12） |
| SP-05 | P2 | 左栏纯文本列表项水平 padding 12px | 市场复盘、复盘日历 | 列表项水平 16px，分组头 16px |
| SP-06 | P2 | 列表行内 `gap: 4px`（名称/评分两行） | 智能评估 · 今日多时点 | 行内 6–8px |
| SP-07 | P2 | 图例与「Overlay 契约不变…」挤在同一行 | 择时雷达 | 图例独立一行，说明另起一行 |
| SP-08 | P3 | 卡片间距 8/12/16 混用 | 全站 | 默认 16，紧凑列表 12，移动 12 |
| SP-09 | P3 | 表格下方说明文字距卡片 12px | 板块资金、矩阵 | 与卡片内边距对齐 16 |

---

## 4. 建议的统一规范

### 4.1 间距基线

| 场景 | 桌面 | 移动（≤768px） |
|---|---:|---:|
| 内容安全区（卡片左右内边距） | 16px | 12px |
| 卡片之间 | 16px | 12px |
| 列表项水平 padding | 16px | 12px |
| 列表项垂直 padding | 8–12px | 8px |
| 分组标题 padding | 16px | 12px |
| 表格单元格水平 padding（small） | 12px | 8px |
| 矩阵表单元格 | 4–8px（例外） | 4px |
| 纵向节奏 | 8 / 12 / 16px | 8 / 12px |
| chips 行距 | 8px | 6px |
| 说明文字行高 | 1.6 | 1.6 |

### 4.2 首列留白目标

- 普通表格：卡片 16 + 单元格 12 = **28px**（当前 20–24px）
- 矩阵表：卡片 16 + 单元格 4 = **20px**（当前 22px，基本达标，仅需修卡片不对称）
- 左栏纯文本列表：卡片 16 + 列表项 16 = **32px**（当前约 29px）
- 带 checkbox 的列表：保持 checkbox 20px + gap 8 + 列表项 12，视觉约 56px（当前 87px，偏宽但可接受，不强制收窄）

### 4.3 例外清单

- 择时矩阵 8 策略列：单元格 4–8px，不按 12px，避免列宽溢出。
- K 线抽屉 / 大表格：沿用现有紧凑间距，不参与本轮。
- 带 checkbox 的历史/自选列表：不强制改为 16px，只统一卡片与分组头。

---

## 5. 修复策略（建议分批）

### 第 1 批（P1，低风险）

```css
/* 1. 小号表格首列统一 12px（Element Plus 默认 8px） */
.el-table--small .cell { padding-left: 12px; padding-right: 12px; }

/* 2. 短线复盘作用域内卡片与内容安全区 */
.shortterm-page-root .card { padding: 16px; }

/* 3. 择时矩阵卡片左右对称 */
.qc711-matrix-card { padding-left: 16px; padding-right: 16px; }
```

需确认：矩阵表 `.qc711-matrix-table .cell` 的 4px 优先级更高，会自然保留；K 线表若使用 `--small` 需抽查。

### 第 2 批（P1/P2，矩阵纵向节奏）

```css
.qc711-matrix-aggregate { gap: 8px; margin: 12px 0; }
.qc711-agg-chip { padding: 6px 10px; line-height: 1.5; }
.qc711-matrix-tools { margin: 12px 0; }
.qc711-note { margin-top: 12px; line-height: 1.6; }
```

图例与契约说明：模板上拆成两行（图例行、说明行），不改数据。

### 第 3 批（P2，左栏列表）

```css
.market-review-date-item { padding-left: 16px; padding-right: 16px; }
.shortterm-date-item { padding-left: 16px; }
.focus-row { gap: 8px 12px; }
```

`ai-history-item` / `watchlist-item` 保持 8px 内边距（有 checkbox），只统一外层卡片 16px。

### 第 4 批（P3，间距收敛）

- 卡片间距统一为 `var(--qc-space-4)`（16px），移动 `--qc-space-3`。
- 表格说明文字与卡片内边距对齐。

---

## 6. 影响面与风险

| 风险 | 说明 | 缓解 |
|---|---|---|
| 表格列宽变化 | cell 12px 会压缩内容宽度，宽表可能出现横向滚动 | 优先只改首列 padding；对宽表保持 8px 或在 PRD 中列入白名单 |
| 矩阵 8 列拥挤 | 若误改矩阵 cell 为 12px，列宽溢出 | 通过 `.qc711-matrix-table` 特定性保留 4px，并在测试中校验列宽 |
| 已验收页面回归 | 卡片 padding 全站调整会影响设置/关于/策略卡 | 只改 `.shortterm-page-root`、`.ai-page-root`、`.qc711-*` 作用域，不动全局 `.card` |
| 移动端密度 | 16px 在 390px 下可能压缩内容 | 媒体查询回落 12px |

---

## 7. 验收标准

1. 择时矩阵：聚合 chips 行距 ≥8px、chip 上下 padding ≥6px、卡片左右 padding 对称 16px、说明与表格间距 ≥12px。
2. 表格首列：普通表格文字距卡片 ≥28px；矩阵表 ≥20px；不出现列宽溢出或新增横向滚动（白名单除外）。
3. 左栏列表：纯文本列表项文字距卡片 ≥32px；分组头 padding ≥16px。
4. 卡片：短线/智能评估/择时矩阵作用域内 padding = 16px（移动 12px），页面间差异为 0。
5. 截图抽查：择时雷达 + 短线 6 页 + 智能评估 7 页，共 14 页；重点区域无贴边、无粘连。
6. 全量非 e2e 测试通过；`audit_ui.py --check` 的 `!important` 预算不增加；`app.css` 增量 ≤2KB。
7. 不改业务逻辑、接口与数据口径。

---

## 8. 证据附录

| 文件 | 内容 |
|---|---|
| [01-timing-matrix.png](ui-audit/spacing-audit/01-timing-matrix.png) | 择时矩阵卡片局部（聚合 chips、工具行、图例、说明） |
| [02-timing-page.png](ui-audit/spacing-audit/02-timing-page.png) | 择时雷达整页 |
| [03-shortterm-market-review.png](ui-audit/spacing-audit/03-shortterm-market-review.png) | 短线复盘 · 市场复盘（左日期列表） |
| [04-shortterm-sector.png](ui-audit/spacing-audit/04-shortterm-sector.png) | 短线复盘 · 板块资金（表格首列） |
| [05-ai-evaluation.png](ui-audit/spacing-audit/05-ai-evaluation.png) | 智能评估 · 评估分析（表格首列） |
| [06-ai-history.png](ui-audit/spacing-audit/06-ai-history.png) | 智能评估 · 评估历史（左列表） |
| [07-ai-watchlist.png](ui-audit/spacing-audit/07-ai-watchlist.png) | 智能评估 · 我的自选（左列表） |
| [08-shortterm-overview.png](ui-audit/spacing-audit/08-shortterm-overview.png) | 短线复盘 · 复盘概览（左列表骨架） |
| [09-ai-focus.png](ui-audit/spacing-audit/09-ai-focus.png) | 智能评估 · 今日多时点（左列表） |

关键代码位置：

- 表格单元格：Element Plus `.el-table--small .cell`（`element-plus.css`）
- 矩阵表：`components.css` `.qc711-matrix-table .cell`（4px）、`.qc711-matrix-card` 内边距
- 矩阵聚合区：`components.css` `.qc711-matrix-aggregate`、`.qc711-agg-chip`、`.qc711-matrix-tools`、`.qc711-note`
- 短线列表：`layout.css` `.shortterm-date-item`、`components.css` `.market-review-date-item`
- 智能评估列表：`components.css` `.ai-history-item`、`.focus-row`、`.watchlist-item`
- 卡片：`components.css` `.card`、`.shortterm-page-root .card` 作用域

---

## 9. 待产品确认

1. 表格首列统一到 12px 后，宽表是否接受横向滚动？若不能，请指定白名单（如龙虎榜、用量表）。
2. 左栏纯文本列表的目标留白是 32px（16+16）还是 36px（16+20）？
3. 择时矩阵卡片允许增高约 24–32px（chips 与工具行放松）吗？
4. 智能评估带 checkbox 的列表当前视觉留白约 87px，是否需要收窄到 72px 以内？
