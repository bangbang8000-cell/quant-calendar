# UI 布局防重叠规范（v7.58.1 起）

> 事故来源：v7.58.0 在重点跟踪行插入 `.rt-row-quote` 时，没有放进「子项显式占格」的 CSS Grid 逻辑里，被自动落到 28px 状态列并 nowrap 溢出，压住「评分」。见 `docs/EVAL-v7.58.1-重点跟踪行文字重叠与布局守卫评估.md`。

## 1. 三条硬规则

### 规则 A：往「显式占格」的 Grid 行里加内容，只有两条路

本仓存在显式 `grid-row/grid-column` 定位的容器（改动前先 `grep -n "grid-row\|grid-column" frontend/css/*.css` 核对）：

| 容器 | 位置 | 状态 |
|---|---|---|
| `.focus-row`（`.detail-split` 双栏 / `@media ≤768px`） | `layout.css:794-806`、`responsive.css` | 重点跟踪行，**已有守卫生效** |
| `.qc-stock-row` | `components.css:692/844` | 策略页股票行，模板子项固定；别随手加直属子项 |
| `.merrill-stage-card` / `.merrill-stage-main` | `components.css:2285-2350` | 美林四卡，固定结构 |
| `.qc-page-body` | `components.css:1968-1970` | 页壳 12 列，只放区块级容器 |

做法：
1. **首选**：把新内容放进一个**已经占格**的单元里（例：`.focus-row-metrics` 同时装「评分 + 实时报价」），并让该单元 `display:flex; flex-wrap:wrap; min-width:0`；
2. 确实要加新直属子项：**必须**同时给 `.detail-split .focus-row-xxx`（`grid-row/grid-column`）与 `≤768px` 媒体查询里各补一份显式定位，并更新 `tests/test_ui_layout_guard_v7581.py` 的 `FOCUS_ROW_DIRECT_CLASSES` 白名单。
3. 不要在未显式占格的子项上依赖 `order` / 自动落位。

### 规则 B：行内信息块必须能换行、能收缩

- 父容器：`display:flex; align-items:center; flex-wrap:wrap; min-width:0; gap: 4px 8px;`（间距落 4px 网格）。
- 子项：`white-space: nowrap` 仅允许用于短数字（价格/百分比/数值），**不允许**在没有 `flex-wrap` 的容器里放不定长文本（信号标签、状态文案）。
- 容器不要用固定 `width` 去卡文字；必须给 `min-width: 0` 防止 flex 子项撑破父级。

### 规则 C：改任何行内结构（模板新增/移动节点、或改行容器 CSS）后，必须跑两条命令

```bash
cd /d/MyCoding/QuantCalendar/quant-calendar-dev
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_ui_layout_guard_v7581.py -q
PYTHONPATH= ./.venv/Scripts/python.exe tests/e2e/layout_overlap_audit.py
```

- 静态守卫：模板白名单 / `.rt-row-quote` 允许父容器 / CSS 显式占格 / `flex-wrap`。
- 几何审计（Playwright + 真实 `app.css`）：重叠=0、越界=0、单元素溢出=0；`--legacy-dom` 可复现旧结构（检测器自检）；`--json-out` 出报告、`--screenshots` 存档。
- **新增行内组件/页面时，把对应场景补进 `tests/e2e/layout_overlap_audit.py` 的 `SCENARIOS`**（构造要与真实模板同构：相同 class 层级、真实文案长度、最宽组合；含信号标签/延迟标签等最长情形）。

## 2. 反例与正例

反例（v7.58.0，禁止）：

```html
<div class="focus-row">            <!-- grid：子项全部显式占格 -->
  ...
  <span class="focus-row-score">评分 77.4</span>
  <span class="rt-row-quote">4.96 +1.74% <span class="rt-warn-tag">放量预警</span></span>  <!-- 没占格 → 落到 28px 状态列，nowrap 溢出压住评分 -->
  <span class="focus-row-dir">震荡</span>
</div>
```

正例（v7.58.1）：

```html
<span class="focus-row-metrics">                      <!-- 已占格（detail-split: row2/col2；≤768: row2/col2） -->
  <span class="focus-row-score">评分 77.4</span>
  <span class="rt-row-quote">4.96 +1.74% <span class="rt-warn-tag">放量预警</span></span>
</span>
```

```css
.focus-row-metrics{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:var(--qc-space-1) var(--qc-space-2);min-width:0}
.detail-split .focus-row-metrics{grid-row:2;grid-column:2;justify-content:flex-start}
@media (max-width:768px){ .focus-row-metrics{grid-row:2;grid-column:2;justify-content:flex-start} }
```

## 3. 几何审计脚本用法

```bash
python tests/e2e/layout_overlap_audit.py                             # 验收：RESULT: PASS（退出码 0）
python tests/e2e/layout_overlap_audit.py --legacy-dom                # 复现修复前：focus_* 必须 FAIL（负例自检）
python tests/e2e/layout_overlap_audit.py --json-out reports/x.json --screenshots reports/x-shots
```
判据：每个文字叶节点的 `Range.getClientRects()` 两两相交 >1px×1px 记重叠；文字超出所在行容器边界记越界；元素 `scrollWidth > clientWidth+1` 记横向溢出。`detector_sanity_legacy_focus` 期望「检出重叠」——若它不红说明检测器失灵。
