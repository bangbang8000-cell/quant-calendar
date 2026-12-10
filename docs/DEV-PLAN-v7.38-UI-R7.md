# 开发计划 — 全站内容留白与间距规范化（v7.38 / UI-R7）

- 版本：v7.38-UI-R7
- 日期：2026-12-10
- 关联：[PRD-v7.38-UI-R7.md](PRD-v7.38-UI-R7.md)、[TEST-PLAN-v7.38-UI-R7.md](TEST-PLAN-v7.38-UI-R7.md)
- 原则：只改 CSS 与 1 处矩阵模板结构；不改业务逻辑、接口、字段

---

## 1. 现状与代码定位

| 项 | 现状 | 位置 |
|---|---|---|
| 小号表格 cell | `.el-table--small .cell { padding: 0 8px }`（Element Plus 默认） | `element-plus.css`，项目未覆盖 |
| 短线页面根 | `.shortterm-page-root`（字号覆盖） | `components.css:926` |
| 短线卡片 | 继承 `.card`，内边距 12px | `components.css` 基础 `.card` |
| 市场复盘日期项 | `padding: 8px 12px 8px 14px`；选中态 `padding-left: 12px` | `layout.css:630-642` |
| 复盘日历日期项 | 同上 | `layout.css:559-571` |
| 评估历史缩进 | `.records-indent { padding-left: 34px }` | `themes-pages.css:736` |
| 分组头 | `padding: 8px 12px` | `themes-features.css:51` |
| 今日多时点行 | `column-gap: 12px; row-gap: 4px; padding: 8px 12px` | `layout.css:373-382` |
| 矩阵聚合区 | `gap: 4px; margin-top: 8px` | `themes-pages.css:1172` |
| 聚合 chip | `padding: 4px 8px` | `themes-pages.css:1173` |
| 矩阵卡 | `padding-right: 56px`（悬浮球避让） | `components.css:1704` |
| 矩阵图例 | 图例、警告/契约说明同处一个 `.qc711-note` | `overlay-radar.js:160-175` |

---

## 2. 技术方案

### 2.1 表格（FR-S1）

在 `components.css` 末尾新增（覆盖 Element Plus）：

```css
/* v7.38 (R7): 小号表格首列留白 8 → 12 */
.el-table--small .el-table__cell .cell {
    padding-left: 12px;
    padding-right: 12px;
}
@media (max-width: 768px) {
    .el-table--small .el-table__cell .cell {
        padding-left: 8px;
        padding-right: 8px;
    }
}
```

说明：

- 只作用于 `size="small"`，矩阵表为 `size="mini"`，其 `.qc711-matrix-table .cell` 4px 不受影响。
- 若个别 small 表仍拥挤，统一在该表容器加 `table-layout`/列宽调整，不逐页改 padding。
- 不加 `!important`（当前预算 252/275）。

### 2.2 短线卡片（FR-S2）

```css
.shortterm-page-root .card { padding: 16px; }
@media (max-width: 768px) {
    .shortterm-page-root .card { padding: 12px; }
}
```

不改全局 `.card`，避免影响设置/关于/策略卡。

### 2.3 日期列表（FR-S3）

在 `layout.css` 修改四处：

```css
.market-review-date-item,
.shortterm-date-item { padding: 8px 16px; }

.market-review-date-item.is-active,
.shortterm-date-item.is-active { padding-left: 16px; }
```

同步修复选中态文本左移 2px 的跳动。

### 2.4 分组头与评估历史缩进（FR-S3）

```css
.date-group-header { padding: 8px 16px; }
.records-indent { padding: 4px 0 4px 16px; } /* 34 → 16 */
```

`records-indent` 同时用于问股历史（`ai/view-part2.js:32,63`），两组列表视觉留白统一到 72px 以内：

`卡片 16 + 缩进 16 + item 8 + checkbox 20 + gap 8 = 68px`（实测约 69px）。

### 2.5 今日多时点行（FR-S3）

```css
.focus-row { row-gap: 8px; padding: 8px 16px; }
@media (max-width: 768px) {
    .focus-row { padding: 8px 12px; row-gap: 4px; }
}
```

### 2.6 择时矩阵（FR-S4）

`themes-pages.css`：

```css
.qc711-matrix-aggregate { gap: 8px; margin: 8px 0 4px; }
.qc711-agg-chip { padding: 4px 12px; line-height: 1.5; }
.qc711-matrix-contract { margin-top: 0; font-size: var(--qc-font-size-xs); color: var(--text-tertiary); line-height: 1.6; }
.qc711-matrix-legend { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
```

增高预算：chips 行距 +4、聚合区下边距 +4、图例/契约拆行 +22，合计 **+30px**（314 → 344），控制在 +32 内。chip 垂直 padding 保持 4px，表格上方间距保持 8px。

> 实现时复用现有 `.qc711-note` 与 `.qc711-legend`，不新增 `.qc711-*` 类，避免触发“版本前缀类 ≤58”预算。

`components.css` 矩阵卡（左 16、右避让 56 保留）：

```css
.qc711-matrix-card { padding-left: 16px; padding-right: 56px; }
@media (max-width: 1024px) {
    .qc711-matrix-card { padding-left: var(--qc-space-3); padding-right: var(--qc-space-4); }
}
```

模板拆分（`overlay-radar.js:160-175`）：图例行与说明行分开，文案不变：

```html
<div class="qc711-matrix-legend">
    <span class="qc711-legend" aria-label="信号图例">
        <!-- 现有 5 个 chip 与「查看口径」保持不变 -->
    </span>
</div>
<div class="qc711-matrix-contract">
    <span v-if="simulatedWarn">⚠ 数据源含模拟数据（真实行情不可用），信号仅供研究参考。</span>
    <span v-else>Overlay 契约不变：矩阵只承载仓位系数，不产持仓、不进日历。</span>
</div>
```

### 2.7 说明文字对齐（FR-S5）

表格下方说明容器（如 `.table-note`、`.qc711-note`）若依赖卡片 padding，保持现状即可；短线页卡片改为 16 后自动对齐，无需逐页改。

---

## 3. 任务拆解

| ID | 任务 | 文件 | 依赖 | 验收 |
|---|---|---|---|---|
| D-01 | 小号表格 cell 12px（移动 8px） | `components.css` | — | TC-01/02/03 |
| D-02 | 逐页列宽巡检与调整（短线 6 页、智能评估 7 页） | 各 `view-part*.js` 列配置 | D-01 | TC-03/04 |
| D-03 | 短线作用域卡片 16px | `components.css` | — | TC-06 |
| D-04 | 日期列表项 16px（含选中态） | `layout.css` | — | TC-08/09/10 |
| D-05 | 分组头 16px、`.records-indent` 16px | `themes-features.css`、`themes-pages.css` | — | TC-11/12 |
| D-06 | `focus-row` row-gap 8、水平 16 | `layout.css` | — | TC-13 |
| D-07 | 矩阵间距 + 图例拆行 + 卡片左 16 | `themes-pages.css`、`components.css`、`overlay-radar.js` | — | TC-05/07/14~19 |
| D-08 | 新增静态断言测试 | `tests/test_ui_spacing_r7.py`（新增） | D-01~D-07 | TC-22 |
| D-09 | 截图归档与文档更新 | `docs/ui-audit/spacing-r7/`、ACCEPTANCE | D-01~D-08 | TC-25 |

> D-02 只调整列 `width` / `min-width` / `show-overflow-tooltip`，不改字段与排序。

---

## 4. 实施顺序

1. **批次 A（表格）**：D-01 → D-02 → 截图检查 14 页 → 修复溢出。
2. **批次 B（列表与卡片）**：D-03 → D-04 → D-05 → D-06。
3. **批次 C（矩阵）**：D-07（先 CSS，再模板拆行）。
4. **批次 D（固化）**：D-08 静态测试 → D-09 截图/文档 → 全量回归。

每批次结束执行：

```bash
cd frontend && python3 scripts/build_css.py
export PATH=/tmp/node-v22.14.0-linux-x64/bin:$PATH && node node_modules/vite/bin/vite.js build
cd .. && python3 scripts/audit_ui.py --check
PATH=/tmp/node-v22.14.0-linux-x64/bin:$PATH PYTHONPATH=/tmp/testlibs \
  /home/evergreen/QuantCalendar/.venv-ops/bin/python -m pytest -q -m "not e2e"
```

---

## 5. 风险与缓解

| 风险 | 触发点 | 缓解 |
|---|---|---|
| 表格列宽溢出 | D-01 后每列 +8px | D-02 逐页量 `scrollWidth`；必要时缩列宽、省略号；宽表白名单允许滚动 |
| 矩阵表被误改 | 全局规则命中 mini 表 | 只写 `.el-table--small`；矩阵为 `size="mini"`，并保留 4px 专用规则 |
| 悬浮球遮挡 | 矩阵卡右侧 | 保留 56px 避让，只加左侧 16px |
| 已验收页面回归 | `.card` 全局调整 | 用 `.shortterm-page-root` 作用域 |
| 移动端更挤 | 16px 卡片 | 媒体查询回落 12/8px |
| 主题差异 | 暗色下对比 | 视觉抽查暗色，间距与颜色无关 |

---

## 6. 回滚

- 纯 CSS/模板改动，回滚即还原以下文件：
  - `frontend/css/components.css`
  - `frontend/css/layout.css`
  - `frontend/css/themes-pages.css`
  - `frontend/css/themes-features.css`
  - `frontend/js/components/overlay-radar.js`
  - `frontend/tests/test_ui_spacing_r7.py`（若已新增）
- 重新执行 `build_css.py` 与 `vite build` 即可恢复。

---

## 7. 交付物

- 更新后的 `app.css` 与 dist 构建产物
- 14 页截图（桌面 + 移动）与 DOM 测量结果
- `tests/test_ui_spacing_r7.py` 静态断言
- ACCEPTANCE 追加 R7 验收记录
