# 量化选股日历 设计系统 2.0（基础层）

> 版本：v7.29.0 | 日期：2026-12-02
> 唯一事实源：`frontend/css/tokens.css`（静态兜底）+ `frontend/js/themes.js`（运行期权威）
> 上游：`docs/EVAL-UI-SYSTEMATIC-7.28.md`、`docs/PRD-DESIGN-SYSTEM-2.0.md`
> 清单：`docs/design/tokens-inventory.md`、`docs/design/pages-inventory.md`

本文件替代 v6.10 版本。旧版引用的图标脚本（已删除）、4 套图标系统、未使用的 `--sp-*` 描述已删除，改为以下六层模型与可执行校验。

---

## 1. 六层模型

| 层 | 名称 | 载体 | 规则 |
|---|---|---|---|
| L1 | 原始值 | `tokens.css` 色阶 / 间距 / 圆角 | 只允许出现在令牌源文件 |
| L2 | 语义值 | surface / text / border / state / market / nav | 明暗同名、双源只减不增 |
| L3 | 角色值 | `--qc-role-*` 排版、`--qc-card-*` 密度、`--qc-elev-*` 层级 | 页面只引用角色，不自组字号/间距 |
| L4 | 组件契约 | `frontend/src/components/common/*.vue` + `.qc-*` 类 | 属性/尺寸档固定，页面不覆写 |
| L5 | 页面模式 | `PageShell` + `qc-density-*` | 每页声明密度与主操作 |
| L6 | 页面 | `frontend/js/components/**` | 不允许页面级特例样式 |

## 2. 新视觉语言

1. **数据优先**：数字 / 表格 / 图表是主角；装饰让位于可读性与密度。
2. **冷中性基底 + 单点强调**：中性面按品牌色相取极低饱和（≤6%），品牌色只出现在主 CTA、选中态、焦点、关键指标。
3. **层级三通道**：亮色 = 白卡 + resting 阴影 + 留白；深色 = 染色面层 + 内高光 + 明度差；禁止只靠描边承担层级。
4. **语义稳定**：A 股红涨绿跌不变；涨跌同时输出 `+/-` 符号。
5. **可推导**：页面任何样式必须能回溯到角色令牌或组件契约。

## 3. 色彩

| 角色 | 亮色 | 深色 | 约束 |
|---|---|---|---|
| 画布 | 冷中性 `--surface-canvas` | 石墨 `hsl(hue,20%,6%)` | 画布/卡片亮度比 ≥1.18 |
| 卡片 | 白 `#fff` | `hsl(hue,18%,15%)` | 与画布可辨 |
| 凸起面 | 白 + 阴影 | `hsl(hue,18%,22%)` | 深色卡片/凸起 ≥1.18 |
| 描边 | `--qc-border` | 运行期求解 | 装饰线 ≥2.0:1，弱于控件边界 3:1 |
| 品牌 | 单强调色（默认金色相，可切换 6 色相） | 同色相提亮 | 品牌文字对白卡/画布双基准 ≥4.5 |
| 涨跌 | `--market-*-fill/text` | 提亮档 | 填充 ≥3:1，文字 ≥4.5:1 |

运行期 `applyTheme(mode, hue)` 是唯一入口；7 色相 × 明暗 = 14 套配置由 `tests/test_theme_contrast.py` 全断言。

## 4. 排版角色（L3）

| 令牌 | 用途 |
|---|---|
| `--qc-role-page-title-*` | 页面标题 22/600 |
| `--qc-role-section-title-*` | 区块标题 18/600 |
| `--qc-role-card-title-*` | 卡片标题 16/500 |
| `--qc-role-metric-*` | 关键指标 26/600 + 等宽数字 |
| `--qc-role-body-*` | 正文 14/400 |
| `--qc-role-table-head-*` | 表头 12/500 |
| `--qc-role-caption-*` | 辅助说明 12/400 |
| `--qc-role-code-*` | 代码/参数 等宽 |

## 5. 间距 / 圆角 / 阴影 / 动效

- 间距：`--qc-space-1..12`（4–48）。新代码禁止裸 px。
- 圆角：`--qc-radius-{sm,md,lg,xl,full}` = 6/8/12/16/9999；旧名（`--card-radius`、`--radius-2`、`--r-*`）为别名。
- 阴影：`--qc-elev-{resting,raised,overlay,inset}`；深色用 `inset` 内高光。
- 动效：`--qc-motion-{fast,base,slow}` = 120/200/320ms + `--qc-motion-ease`；保留 `prefers-reduced-motion`。

## 6. 密度与空间效率

| 档位 | 触发 | 卡片内边距 | 卡片间距 | 指标卡两行 | 表格行高 | 页面边距 |
|---|---|---|---|---|---|---|
| 紧凑 | `[data-density="compact"]` / `.qc-density-compact` | 12 | 8 | ≤96px | 34 | 12 |
| 标准 | 默认 / `.qc-density-standard` | 16 | 12 | ≤120px | 40 | 16 |
| 舒展 | `[data-density="spacious"]` / `.qc-density-comfortable` | 20 | 16 | ≤150px | 48 | 24 |

空间规则：
1. 高度由内容决定，禁止固定 `min-height:280px` 撑高；图表容器用 `aspect-ratio`。
2. 栅格用 `minmax(132–150px, 168px)` + `justify-content:start`，禁止 `minmax(280px,1fr)` 拉伸短文本。
3. 指标卡信息型化：紧凑档无图标、值+标签同排；次要指标用行式「标签 + 值」。
4. 图标不承担装饰：仅主指标/主操作使用图标块，24–34px 封顶。
5. 拉伸率 = 卡片宽 ÷ 内容自然宽 ≤1.2；无效空白卡（高≥200px 且填充<30%）占比 0（v7.29.1 实测清零）。
6. 卡片栅格统一 `align-items:start`，短卡不被最高兄弟拉伸。
7. 空/载/错态：基础 160px、sm 96px、lg 240px；加载态最高 150px，骨架最多 3 行。
8. 数据页（日历/研究/短线/运营/系统）默认 `qc-density-compact`；仪表盘（策略/AI）标准。

全站逐页实测与改造前后对照见 `docs/EVAL-UI-SPACE-ALL-7.29.md`。

度量：`python tests/e2e/ui_layout_audit.py --base-url http://127.0.0.1:8000/ --out reports/ui-audit/space-latest.json`

## 7. 组件契约（L4）

| 组件 | 标签 | 关键属性 |
|---|---|---|
| PageShell | `qc-page-shell` | `title` / `subtitle` / `density` / `#actions` / `#filters` |
| StatCard | `qc-stat-card` | `label` / `value` / `delta` / `delta-type` / `icon` / `tone` / `size` |
| DataTable | `qc-data-table` | `title` / `rows` / `loading` / `error` / `empty-text` / `#pager` |
| ChartCard | `qc-chart-card` | `title` / `unit` / `aspect` / `loading` / `error` / `empty` / `aria-label` |
| FilterBar | `qc-filter-bar` | `fields` / `collapsible` / `collapsed` |
| TaskProgress | `qc-task-progress` | `label` / `percent` / `status`；事件 cancel/retry/open |
| DialogShell | `qc-dialog-shell` | `title` / `size` = sm/md/lg/xl |

注册：`frontend/src/main.js` → `window.__quantComponents`。样式：`frontend/css/components.css` 的「组件契约层」。

## 8. 图标与图表

- 图标沿用 Lucide `qc-icon`，尺寸档 14/16/20/24；语义映射集中管理。
- 图表色彩/轴/网格走 `--chart-*` 令牌，业务页不得自配 hex；容器统一用 `ChartCard`。
- 图表必须提供 `aria-label` 文本替代。

## 9. 治理门禁

| 门禁 | 脚本 | 失败 |
|---|---|---|
| 硬编码拦截 / 组件白名单 | `scripts/ci/gate-ui-system.sh` | CI 失败 |
| `!important` 预算 | `scripts/audit_ui.py --check` + `scripts/ci/ui-budget.json` | CI 失败 |
| 令牌存在性/别名/文档路径 | `tests/test_design_system_729.py` | CI 失败 |
| 组件契约 | `tests/test_component_contracts_729.py` | CI 失败 |
| 对比度 14 套 | `tests/test_theme_contrast.py` | CI 失败 |
| 视觉回归 | `tests/e2e/visual_regression.py` | 信息性（可加 --strict） |
| 空间效率 | `tests/e2e/ui_layout_audit.py` | 抽样页面报告 |

## 10. 构建与变更流程

1. 改 `frontend/css/*.css` → `python frontend/scripts/build_css.py`（禁止手改 `app.css`）。
2. 改模板/SFC → `frontend` 内 `vite build` 重建 `frontend/dist`。
3. 改模板公开面 → `QC_PARITY_REGEN=1 pytest tests/test_behavior_parity_630.py` 重建指纹。
4. 提交前：`python scripts/audit_ui.py --check` + 相关 pytest + `scripts/ci/gate-dist-sync.sh`。
