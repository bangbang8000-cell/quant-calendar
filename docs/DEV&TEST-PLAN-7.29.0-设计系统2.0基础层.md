# 开发 & 测试计划 — 量化日历 v7.29.0「设计系统 2.0 · 基础层」

- **对应 PRD**：`docs/PRD-DESIGN-SYSTEM-2.0.md`（已批准）
- **上游评估**：`docs/EVAL-UI-SYSTEMATIC-7.28.md`
- **基线**：`APP_VERSION = 7.28.0` / HEAD `95777764`
- **范围**：M0 基线治理、M1 令牌收敛与主题重塑、M2 组件契约、M3 样板页（日历 / 研究）、M4 门禁收口
- **明确不做**：页面批量重构、导航分组切换、移动端专项、逐页图表改造、业务接口与数据变更
- **执行方式**：按里程碑顺序推进，每个里程碑出口全部通过后再进入下一个；中间不询问，全部完成后统一提交人工审核

---

## 0. 执行原则与阶段门

1. **先证据后改动**：每个 FR 先补失败用例（红），再改代码（绿）。
2. **单一事实源**：视觉值只允许来自 `tokens.css` 的角色令牌或组件契约；页面不得自造规则。
3. **不破坏既有能力**：红涨绿跌、14 套对比度门禁、运行期多色相、`prefers-reduced-motion` 必须保持。
4. **别名过渡**：令牌改名一律"新名 + 别名"一个版本，禁止直接删除旧名。
5. **构建同步**：改 `frontend/css/*.css` 必须重建 `app.css`（`frontend/scripts/build_css.py`）；改模板必须重建 `frontend/dist` 与组件指纹。
6. **阶段门**：
   - M0 出口 → 审计与基线可复现；
   - M1 出口 → 主题样板经确认，14 套对比度全绿；
   - M2 出口 → 组件契约单测 + 快照通过，无新增 `!important`；
   - M3 出口 → 样板页度量达标（PRD 2.3）；
   - M4 出口 → 门禁接入 GitHub / GitLab CI，全量回归 + ops 冒烟通过 → 收口。

---

## 1. T0 前置准备（编码前必须完成）

| ID | 任务 | 产出 |
|---|---|---|
| T-729-DS-0-1 | 固化基线：全量 `pytest -m "not e2e and not network"` 并保存日志 | `tmp_729_ds_baseline.log`，确认仅存量环境失败 |
| T-729-DS-0-2 | 备份当前主题参数与令牌快照 | `backups/v7.29-ds-pre/`（`tokens.css`、`themes.js`、`app.css`） |
| T-729-DS-0-3 | 确认 `frontend` 构建链可用：`npm run build` + `build_css.py` + `gate-dist-sync.sh` | 构建日志，dist 无差异 |
| T-729-DS-0-4 | 确定样板页基线截图（日历 / 研究，明暗） | `tests/e2e/baseline/` 或 `visual_regression.py --capture` 产物 |
| T-729-DS-0-5 | 建立审计脚本骨架与输出目录 | `scripts/audit_ui.py`、`reports/ui-audit/` |
| T-729-DS-0-6 | 建立新增测试文件骨架（空用例占位） | 4 个新增测试文件可被收集 |

**出口**：基线日志、备份、构建链验证、样板页截图全部就绪；新增测试文件可被 pytest 收集。

---

## 2. M0 基线治理（B0）

### 2.1 任务分解

| ID | 任务 | 文件 | 依赖 |
|---|---|---|---|
| T-729-DS-1-1 | 审计脚本：统计令牌家族、`!important`、类名去重、版本前缀类、裸 px/hex、组件使用 | `scripts/audit_ui.py`（新增） | T0-5 |
| T-729-DS-1-2 | 冻结令牌清单：从 `tokens.css` 生成"令牌 → 值 → 引用数"表 | `docs/design/tokens-inventory.md`（新增） | 1-1 |
| T-729-DS-1-3 | 重写设计规范：删除失真引用（`icons.js`、4 套图标系统、未使用的 `--sp-*` 描述），改为六层模型与校验方式 | `docs/DESIGN-SYSTEM.md` | 1-2 |
| T-729-DS-1-4 | `!important` 预算基线：按文件记录当前值（合计 275） | `scripts/ci/ui-budget.json`（新增） | 1-1 |
| T-729-DS-1-5 | 视觉回归场景扩充：6 页（日历/研究/短线/策略/AI/系统）× 明暗，冻结接口 fixture | `tests/e2e/visual_regression.py` | T0-4 |
| T-729-DS-1-6 | 页面清单与 IA 目标表：6 分组、页面归属、主指标/主操作/密度档登记 | `docs/design/pages-inventory.md`（新增） | 1-2 |
| T-729-DS-1-7 | 空间效率基线：用 DOM 审计骨架测量 6 页卡片刻字覆盖率、无效空白卡占比、拉伸率、首屏信息块数 | `reports/ui-audit/space-baseline.json`（新增） | 1-1 |
| T-729-DS-1-8 | 密度档登记：数据页=紧凑、仪表盘=标准、引导/空态=舒展，写入页面清单 | `docs/design/pages-inventory.md` | 1-6 |

### 2.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-729-DS-1-1 | `python scripts/audit_ui.py --check` 可复现报告中的基线数字（类名 1281、`!important` 275、版本前缀 54） | 误差 ≤1% |
| TC-729-DS-1-2 | 扫描 `app.manifest.json` 全部 CSS，令牌清单条目与 `tokens.css` 声明数一致（422） | 一致 |
| TC-729-DS-1-3 | 规范文档中的每个文件路径真实存在 | 100% 存在 |
| TC-729-DS-1-4 | `visual_regression.py --report` 全场景 PASS（无差异） | 全部 PASS |
| TC-729-DS-1-5 | 预算文件格式校验（JSON schema：file → limit → current） | 通过 |
| TC-729-DS-1-6 | 空间基线：6 页均产出覆盖率/空白卡/拉伸率/信息块数四项指标，数值可复现 | 通过 |
| TC-729-DS-1-7 | 页面清单每页均有密度档字段，且数据页默认紧凑 | 100% 填写 |

### 2.3 出口标准

- 审计数字与评估报告一致，可一条命令复现。
- 视觉回归 12 个场景（6 页 × 明暗）全部可重放且无差异。
- 文档校验通过，规范不再引用不存在的文件。

---

## 3. M1 令牌收敛与主题重塑（B1 上半）

### 3.1 任务分解

| ID | 任务 | 文件 | 依赖 |
|---|---|---|---|
| T-729-DS-2-1 | 圆角收敛：`--qc-radius-{sm,md,lg,xl,full}` = 6/8/12/16/999；`--card-radius`、`--radius-2`、`--r-*` 全部映射为别名 | `frontend/css/tokens.css` | M0 |
| T-729-DS-2-2 | 间距收敛：新增 `--qc-space-1..8`（4/8/12/16/20/24/32/40），页面存量逐步替换，新代码禁用裸 px | `frontend/css/tokens.css` | 2-1 |
| T-729-DS-2-3 | 字号单轨：`--font-*` 映射到 `--qc-font-size-*`；新增 8 个角色令牌（page-title/section-title/card-title/metric/body/table-head/caption/code） | `frontend/css/tokens.css` | 2-1 |
| T-729-DS-2-4 | 别名合并：`--sidebar-width`→`--qc-sidebar-width`；`--color-up/down`→`--market-*-fill`（保留旧名映射） | `tokens.css`、`themes.css` | 2-1 |
| T-729-DS-2-5 | 主题重塑：冷中性画布 + 白卡、深色石墨面层、单点品牌强调色；保留 7 色相与中性档 | `frontend/js/themes.js` | 2-2 |
| T-729-DS-2-6 | 层级三通道：阴影三档（resting/raised/overlay）+ 深色内高光；页面级"描边优先"规则清理 | `frontend/css/themes-components.css`、`layout.css` | 2-5 |
| T-729-DS-2-7 | 动效令牌：`--qc-motion-{fast,base,slow}` = 120/200/320ms + 标准缓动，替换零星 transition | `frontend/css/animations.css` | 2-2 |
| T-729-DS-2-8 | 主题样板：明/暗两屏（日历页）供视觉定稿；定稿后回写令牌与文档 | `docs/design/theme-sample/` | 2-5 |
| T-729-DS-2-9 | 重建 `app.css` 并跑 dist-sync 校验 | `frontend/css/app.css` | 2-1~2-7 |
| T-729-DS-2-10 | 三档密度令牌：`--qc-card-pad`、`--qc-card-gap`、`--qc-row-height`、`--qc-section-gap`、`--qc-page-pad` + 页面级 `data-density` 切换 | `frontend/css/tokens.css`、`layout.css` | 2-2 |
| T-729-DS-2-11 | 卡片尺寸档收敛：padding/圆角/阴影只读密度令牌，清理 16/20/24px 混用 | `frontend/css/themes-components.css`、`layout.css` | 2-10 |
| T-729-DS-2-12 | 取消固定 `min-height:280px` 撑高：图表容器改 `aspect-ratio`，详情容器随内容 | `frontend/css/themes-pages.css` | 2-10 |

### 3.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-729-DS-2-1 | `test_color_tokens.py`：硬编码、双源、对称三项全绿 | 通过 |
| TC-729-DS-2-2 | `test_theme_contrast.py`：7 色相 × 明暗 = 14 套全部达阈值（含新品牌色） | 全绿 |
| TC-729-DS-2-3 | 别名一致性：旧名与映射后的新名 `getComputedStyle` 值完全相等（逐条断言） | 100% 相等 |
| TC-729-DS-2-4 | 圆角/间距/角色令牌存在性与默认值断言（新增静态用例） | 通过 |
| TC-729-DS-2-5 | 暗色四级面层可辨：相邻面层亮度差 ≥ 阈值、正文对比 ≥4.5 | 通过 |
| TC-729-DS-2-6 | `test_surface_ladder.py` / `test_dark_residue.py` | 通过 |
| TC-729-DS-2-7 | 视觉回归：仅日历页明暗两场景存在预期差异，其余 10 场景无差异 | 符合预期 |
| TC-729-DS-2-8 | `gate-dist-sync.sh` | 通过 |
| TC-729-DS-2-9 | 密度切换：同一卡片在 compact/standard/comfortable 下内边距、间距、行高取值符合三档表 | 通过 |
| TC-729-DS-2-10 | 静态扫描：除图表容器（`aspect-ratio`）外无 `min-height:280px` | 0 处 |
| TC-729-DS-2-11 | 卡片 padding/圆角/阴影只引用密度与圆角令牌，无裸 px（白名单外） | 通过 |

### 3.3 出口标准

- 14 套对比度全绿；别名映射零偏差。
- 主题样板明暗两屏经用户确认（M1 唯一人工确认点）。
- `app.css` 与源文件一致，无新增 `!important`。

---

## 4. M2 组件契约（B1 下半）

### 4.1 任务分解

| ID | 任务 | 文件 | 依赖 |
|---|---|---|---|
| T-729-DS-3-1 | `PageShell` / `PageHeader`：标题区 + 操作区 + 12 栅格 + 密度档 | `frontend/src/components/common/PageShell.vue`（新增） | M1 |
| T-729-DS-3-2 | `StatCard`：三档尺寸、密度变体（compact/standard/hero，compact 图标可选、双行 ≤96px）、等宽数字、涨跌双通道、空值占位 | `frontend/src/components/common/StatCard.vue`（新增） | M1 |
| T-729-DS-3-3 | `DataTable`：列宽策略、密度档（行高 32–48px）、空/错/载、分页、导出 | `frontend/src/components/common/DataTable.vue`（新增） | 3-1 |
| T-729-DS-3-4 | `ChartCard`：调色板、轴/网格/tooltip 令牌化、空错载、导出、aria、`aspect-ratio` 自适应 | `frontend/src/components/common/ChartCard.vue`（新增）+ `frontend/js/echarts-theme.js` | M1 |
| T-729-DS-3-5 | `FilterBar`：对齐、标签宽度、重置/应用顺序、折叠 | `frontend/src/components/common/FilterBar.vue`（新增） | 3-1 |
| T-729-DS-3-6 | 四态统一：基于现有 `empty-error.js`、`state-panel.js`、`qc-skeleton.js` 收敛为统一出口 | `frontend/js/components/state-panel.js`、`qc-skeleton.js` | 3-1 |
| T-729-DS-3-7 | `TaskProgress`：进度/取消/失败重试/完成跳转 | `frontend/src/components/common/TaskProgress.vue`（新增） | 3-1 |
| T-729-DS-3-8 | `DialogShell` / `DrawerShell`：尺寸档、焦点陷阱、Esc/遮罩一致 | `frontend/src/components/common/DialogShell.vue`（新增） | 3-1 |
| T-729-DS-3-9 | 全局注册与样式：`main.js` / `globals.js` 注册；组件样式进 `themes-components.css` | `frontend/src/main.js`、`globals.js` | 3-1~3-8 |
| T-729-DS-3-10 | 组件指纹更新（模板变更） | `tests/parity_golden/frontend_components_630.json`（`QC_PARITY_REGEN=1`） | 3-1~3-9 |

### 4.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-729-DS-3-1 | `StatCard`：涨/跌/平/空值 4 态渲染正确（符号 + 颜色 + 数值格式） | 通过 |
| TC-729-DS-3-2 | `StatCard`：14 套配置抽样（默认明暗 + 2 色相）对比度达标 | 通过 |
| TC-729-DS-3-3 | `DataTable`：空/错/载三态 + 分页 + 列宽不溢出（1024/1280/1440） | 通过 |
| TC-729-DS-3-4 | `ChartCard`：无硬编码色（静态扫描）、空/错/载、`aria-label` 存在 | 通过 |
| TC-729-DS-3-5 | `PageShell`：标题/操作/栅格类名契约断言；窄屏不回归 | 通过 |
| TC-729-DS-3-6 | `TaskProgress`：进度更新、取消、失败重试文案与回调 | 通过 |
| TC-729-DS-3-7 | 键盘可达：Tab 顺序、Enter/Space 触发、Esc 关闭浮层 | 通过 |
| TC-729-DS-3-8 | 组件快照（渲染 HTML 关键结构）稳定，二次运行无差异 | 通过 |
| TC-729-DS-3-9 | 回归：现有模板指纹、行数登记、组件契约测试全绿 | 通过 |
| TC-729-DS-3-10 | `StatCard` compact：两行内容高度 ≤96px，文字覆盖率 ≥55%；图标可省略 | 通过 |
| TC-729-DS-3-11 | `DataTable` 三档行高：32–36 / 40 / 48px，切换密度后列不溢出 | 通过 |
| TC-729-DS-3-12 | `ChartCard`：容器高度随宽度按 `aspect-ratio` 变化，无固定 280px | 通过 |

### 4.3 出口标准

- 8 个组件契约文档化（属性/事件/插槽/尺寸档）并入库。
- 组件单测 + 快照 + 暗色抽样全绿；无新增 `!important`。
- 现有全量回归无新增失败。

---

## 5. M3 样板页（日历 / 研究）

### 5.1 任务分解

| ID | 任务 | 文件 | 依赖 |
|---|---|---|---|
| T-729-DS-4-1 | 日历页接入 `PageShell` + `FilterBar`，替换手写指标卡为 `StatCard` | `frontend/js/components/calendar-page.js`（或其 view 拆分文件） | M2 |
| T-729-DS-4-2 | 日历页表格接入 `DataTable`：列宽策略、密度、空/错/载、分页 | 同上 + `frontend/css/themes-pages.css` | 4-1 |
| T-729-DS-4-3 | 研究页接入 `PageShell`，图表改用 `ChartCard` + 新色板 | `frontend/js/components/research/view-part1.js`、`view-part2.js` | M2 |
| T-729-DS-4-4 | 研究任务改用 `TaskProgress`（复用现有 research-jobs 异步能力） | `frontend/js/app-logic/research-jobs.js`、`research-page.js` | 4-3 |
| T-729-DS-4-5 | 清理两页版本前缀类（`qc711-*` 等）与一次性复合工具类 | 上述文件 | 4-1~4-4 |
| T-729-DS-4-6 | 重建 dist + 组件指纹 + 行数登记 | `frontend/dist`、`tests/parity_golden/`、`tests/test_module_size_630.py` | 4-5 |
| T-729-DS-4-7 | 视觉回归基线更新（仅这两页的变化经人工确认） | `tests/e2e/visual_regression.py` | 4-6 |
| T-729-DS-4-8 | 两页切默认紧凑密度：指标卡改信息型（去冗余图标/标签同行）、栅格改内容驱动、清理固定占位高度 | 上述页面文件 | 4-1~4-5 |
| T-729-DS-4-9 | 空间效率度量：覆盖率、无效空白卡占比、拉伸率、首屏信息块数对比基线 | `reports/ui-audit/space-after.json` | 4-8 |

### 5.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-729-DS-4-1 | 类名度量：两页模板类名较基线下降 ≥40% | 达标 |
| TC-729-DS-4-2 | 版本前缀类：两页范围内清零 | 0 |
| TC-729-DS-4-3 | 组件覆盖：两页指标卡/表格/图表容器 100% 走契约组件（模板扫描） | 100% |
| TC-729-DS-4-4 | 功能回归：日历页筛选、刷新、导出、涨停池分页、移动端布局不回归 | 通过 |
| TC-729-DS-4-5 | 功能回归：研究页回测批量/取消/进度、因子 IC/分层、历史记录 | 通过 |
| TC-729-DS-4-6 | 暗色 + 2 色相抽样：两页无白底/硬编码色残留 | 通过 |
| TC-729-DS-4-7 | 视觉回归：两页 4 场景（明暗 × 2 页）差异经确认后更新基线 | 通过 |
| TC-729-DS-4-8 | 全量回归 + `frontend` 构建 + `gate-dist-sync.sh` | 通过 |
| TC-729-DS-4-9 | 两页卡片文字覆盖率 ≥45%（紧凑档 ≥55%），较基线提升 | 达标 |
| TC-729-DS-4-10 | 无效空白卡占比 ≤10%、拉伸率 ≤1.2、首屏信息块数 +30% | 达标 |

### 5.3 出口标准

- 两页度量全部达标（含空间效率：覆盖率/空白卡/拉伸率/信息块数），功能回归零缺陷。
- 样板页样式 100% 可回溯到令牌或组件契约（评审抽查 20 条规则）。

---

## 6. M4 门禁与收口

### 6.1 任务分解

| ID | 任务 | 文件 | 依赖 |
|---|---|---|---|
| T-729-DS-5-1 | 门禁脚本：裸 px/hex 拦截、`!important` 预算、组件白名单、文档同步 | `scripts/ci/gate-ui-system.sh`（新增） | M2 |
| T-729-DS-5-2 | 新增静态测试：令牌存在性、别名一致性、预算、文档路径 | `tests/test_design_system_729.py`（新增） | 5-1 |
| T-729-DS-5-3 | 组件契约测试：渲染断言 + 快照 | `tests/test_component_contracts_729.py`（新增） | M2 |
| T-729-DS-5-4 | DOM 审计转正：间距/圆角/字号来源 + 空间效率四项（覆盖率/空白卡/拉伸率/信息块数），阈值可配置 | `tests/e2e/ui_layout_audit.py`（新增） | M3 |
| T-729-DS-5-5 | GitHub CI 接入：layer1 加 `gate-ui-system.sh`；`e2e-visual` 增加场景与 `--strict` 抽样 | `.github/workflows/ci.yml` | 5-1~5-4 |
| T-729-DS-5-6 | GitLab CI 接入：`scripts/gitlab/` 对应门禁同步 | `.gitlab-ci.yml`、`scripts/gitlab/` | 5-5 |
| T-729-DS-5-7 | 收口：全量回归、dist 重建、ops 8000 部署冒烟、线上截图核对 | 部署与验证日志 | 5-5 |

### 6.2 测试用例

| ID | 用例 | 期望 |
|---|---|---|
| TC-729-DS-5-1 | 故意新增裸 px / hex 的样例，门禁必须失败 | 拦截成功 |
| TC-729-DS-5-2 | `!important` 超过预算的样例必须失败 | 拦截成功 |
| TC-729-DS-5-3 | 页面出现手写 `stat-card` / `el-table` 直接调用（白名单外）时告警/失败 | 拦截成功 |
| TC-729-DS-5-4 | 文档引用不存在文件时门禁失败 | 拦截成功 |
| TC-729-DS-5-5 | `ui_layout_audit.py`：两页关键元素计算样式来自令牌（抽样 30 项） | 100% |
| TC-729-DS-5-6 | GitHub Actions 全绿（含新增门禁 job 步骤） | 通过 |
| TC-729-DS-5-7 | GitLab pipeline 通过 | 通过 |
| TC-729-DS-5-8 | ops 8000：登录、日历、研究回测、主题切换、明暗截图 | 通过 |
| TC-729-DS-5-9 | 构造"大卡片少文字"样例页，空间效率门禁必须失败（覆盖率/空白卡/拉伸率任一越界） | 拦截成功 |

### 6.3 出口标准

- 新增门禁在本地、GitHub、GitLab 三处生效且能拦截反例。
- 全量回归通过（仅存量环境失败）；ops 冒烟通过。
- PRD 2.3 度量表全部达标。

---

## 7. 测试策略总表

| 层级 | 工具 / 文件 | 覆盖 | 是否阻塞 |
|---|---|---|---|
| 令牌静态 | `tests/test_color_tokens.py`、`test_theme_contrast.py`、`test_surface_ladder.py`、`test_dark_residue.py` | 硬编码/双源/14 套对比度/面层 | 是 |
| 设计系统静态 | `tests/test_design_system_729.py`（新增） | 令牌存在、别名一致、预算、文档同步 | 是 |
| 组件契约 | `tests/test_component_contracts_729.py`（新增） | 8 组件渲染/状态/快照 | 是 |
| 前端一致性 | `tests/test_frontend_consistency.py`、模板指纹、行数登记 | qcState/组件指纹/文件规模 | 是 |
| DOM 实测 | `tests/e2e/color_audit.py`、`ui_layout_audit.py`（新增） | 计算样式与令牌同源、对比度、空间效率四项 | 是 |
| 视觉回归 | `tests/e2e/visual_regression.py` | 6 页 × 明暗、组件状态 | 抽样 strict |
| 全量回归 | `pytest -m "not e2e and not network"` | 后端 + 前端契约 | 是 |
| 构建 | `frontend` npm build、`build_css.py`、`gate-dist-sync.sh` | dist/app.css 与源一致 | 是 |
| 部署 | ops 8000 冒烟 + 截图 | 真实数据可用性 | 是 |

### 7.1 测试矩阵（主题维度）

| 主题 | 明 | 暗 |
|---|---|---|
| 中性（默认） | 全量 | 全量 |
| 7 色相抽样 | 主流程页面 | 主流程页面 |
| 高对比（若有） | 关键组件 | 关键组件 |

---

## 8. 回归范围与执行命令

### 8.1 每次提交（本地）

```powershell
# 1) lint
python -m ruff check backend/ --select=E,F,W --ignore=E501
# 2) 设计系统静态门禁
python scripts/audit_ui.py --check
python -m pytest tests/test_design_system_729.py tests/test_color_tokens.py tests/test_theme_contrast.py -q
# 3) 全量（不含 e2e）
python -m pytest tests -q -m "not e2e and not network"
# 4) CSS/dist 一致性
python frontend/scripts/build_css.py
bash scripts/ci/gate-dist-sync.sh
```

### 8.2 每个里程碑出口

```powershell
# 前端构建
cd frontend; npm run build
# 组件指纹（模板变更时）
$env:QC_PARITY_REGEN="1"; python -m pytest tests/test_frontend_consistency.py -q
# 视觉回归
python tests/e2e/visual_regression.py --report
# 定向回归
python -m pytest tests/test_component_contracts_729.py tests/test_v719_backtest_contract.py tests/test_v729_research_async.py -q
```

### 8.3 门禁口径

- 新增裸 px/hex：白名单外一律失败（白名单：图表内部计算、虚拟列表测量、SVG 路径）
- `!important`：按 `scripts/ci/ui-budget.json` 文件级上限，只减不增
- 组件白名单：指标卡/表格/图表容器必须走契约组件（模板扫描 + 白名单豁免）
- 文档同步：`DESIGN-SYSTEM.md` 引用的文件/令牌必须真实存在
- 视觉回归：两样板页 strict，其余信息性检查
- 空间效率：覆盖率、无效空白卡占比、拉伸率、指标卡高度、首屏信息块数按 `reports/ui-audit/` 基线门禁（紧凑 ≥55% / 标准 ≥45% / 空白卡 ≤10% / 拉伸率 ≤1.2）

---

## 9. 验收清单（对应 PRD 2.3）

| 度量 | 验收方式 | 阈值 |
|---|---|---|
| `!important` 总数 | `audit_ui.py` | ≤200，新增为 0 |
| 新增裸 px/hex | 门禁反例测试 | CI 拦截 |
| 圆角命名家族 | 令牌清单 + 静态断言 | 1 套（别名层除外） |
| 间距令牌使用 | 样板页 100% + 全站引用统计 | 样板页 100% |
| 样板页类名 | 审计脚本对比基线 | 下降 ≥40% |
| 版本前缀类 | 审计脚本 | 两页为 0 |
| 组件复用 | 模板扫描 | 两页 100% |
| 对比度 | `test_theme_contrast.py` | 14 套全绿 |
| 视觉回归 | `visual_regression.py` | 6 页 × 明暗基线通过 |
| 文档一致性 | 门禁 | 100% 存在 |
| 卡片文字覆盖率 | `ui_layout_audit.py` | 标准 ≥45%，紧凑 ≥55% |
| 无效空白卡片占比 | `ui_layout_audit.py` | ≤10% |
| 指标卡两行高度 | DOM 测量 | 紧凑 ≤96px，标准 ≤120px |
| 拉伸率 | `ui_layout_audit.py` | ≤1.2 |
| 首屏信息块数 | 审计报告 | 较基线 +30% |

---

## 10. 风险与回滚

| 风险 | 缓解 | 回滚 |
|---|---|---|
| 主题重塑引发大面积视觉回归 | 主题样板先确认；仅默认主题变更，多色相保留 | `themes.js` 默认参数回退 |
| 令牌改名漏改 | 别名层 + 一致性断言 | 保留别名，回退新名 |
| 组件化影响交互 | 只改两个样板页，其余页面不动 | 页面级回退到原实现（一个版本内） |
| 门禁误伤存量 | 白名单 + 只约束新增 | 临时放宽预算，限期回补 |
| 构建产物不一致 | 每次提交跑 dist-sync | 重新生成并重提 |

---

## 11. 提交拆分与版本治理

| 提交 | 内容 | 消息示例 |
|---|---|---|
| C1 | M0 审计脚本、令牌清单、文档重写、预算基线、视觉场景 | `docs(ui): 设计系统 2.0 基线审计与规范校准` |
| C2 | M1 令牌收敛 + 主题重塑 + 样板 | `feat(ui): 冷中性主题与令牌收敛（明暗样板）` |
| C3 | M2 八个组件契约 + 单测/快照 | `feat(ui): 组件契约层（StatCard/DataTable/ChartCard 等）` |
| C4 | M3 样板页改造 + dist + 指纹 | `refactor(ui): 日历与研究样板页接入设计系统` |
| C5 | M4 门禁 + CI + 收口 | `chore(ci): 设计系统门禁接入 GitHub/GitLab` |

- 版本号：收口时由 `scripts/bump_version.py` 升至 7.29.0（tag 由人工确认后创建）
- 提交前必须：全量回归 + dist 重建 + 指纹重生成 + 视觉回归报告

---

## 12. 启动顺序（批准后执行，逐步回报）

1. T0 前置准备 → 回报基线日志与构建链状态
2. M0 基线治理 → 回报审计数字与视觉基线
3. M1 令牌与主题 → 提交明暗样板供确认（唯一人工卡点）
4. M2 组件契约 → 回报组件测试与快照结果
5. M3 样板页 → 回报 PRD 度量达成情况
6. M4 门禁收口 → 全量回归 + GitHub/GitLab + ops 冒烟 → 统一提交审核
