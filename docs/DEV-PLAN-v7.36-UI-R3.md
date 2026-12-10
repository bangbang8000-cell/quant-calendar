# 开发计划 — PRD v7.34 界面体验优化（R3 品牌精修与性能收口）

| 项 | 值 |
|---|---|
| 文档版本 | DEV-PLAN v1.0（2026-12-09） |
| 状态 | **已实施**（2026-12-09：Wave 0–5 完成；Wave 6 DOM 达标，app.css/首屏仍超预算，已登记 R4） |
| 上游 PRD | [PRD-v7.34-UI-REFRESH.md](PRD-v7.34-UI-REFRESH.md) §6.3 / §7.3（PAG-05~08）/ §7.4 / §7.7 |
| R1 计划 | [DEV-PLAN-v7.34-UI-REFRESH.md](DEV-PLAN-v7.34-UI-REFRESH.md)（已完成） |
| R2 计划 | [DEV-PLAN-v7.35-UI-R2.md](DEV-PLAN-v7.35-UI-R2.md)（结构已完成，性能债务转入本阶段） |
| 测试计划 | [TEST-PLAN-v7.36-UI-R3.md](TEST-PLAN-v7.36-UI-R3.md) |
| 基线 | R2 完成后的 ops 工作区（v7.33.0 代码 + R1/R2 改动，未提交） |
| 目标版本 | v7.36.0（R3） |
| 不包含 | 业务逻辑 / 数据口径 / API 契约 / 策略算法变更 |

## 0. R3 目标与非目标

**目标：** 把 R1/R2 建立的视觉与结构基线，推进到二级页质感、品牌资产、动效与性能收口，解决 R2 遗留的 3 个硬指标：

1. 美林时钟 / 大盘行情 / 择时雷达三个二级页仍是“图表堆叠”，缺少结论、关键指标与统一图表语言。
2. 智能评估、策略研究、运行监控仍有遮挡、11px 长文、空态无行动、健康状态不可一眼读取。
3. 性能债务未清：app.css 492KB、dist JS 2.52MB、短线 DOM 约 4,900，均未达到 R2 预算，顺延到 R3。

**R3 范围（PRD §6.3 的 P2 项）：**

| 页面 / 层 | 本阶段做什么 |
|---|---|
| 美林时钟 | 四象限补关键指标、时间轴图例常驻、激活态金色描边+浅金底、标题区一句结论 |
| 大盘行情 | 不可用指标隐藏或“— + 原因”、去卡中卡、MA 图例 12px 可开关、统一图表调色板 |
| 择时雷达 | 矩阵固定表头、列与策略一一对应、4 个图例 chip + “查看口径”、空态行动、最近信号 |
| 智能评估 | 警告条不遮挡二级标签、核心指标 ≤4 + 更多、推荐卡只留 4 要素、评分分布中性柱 |
| 策略研究 | 标题 22px、保留 5 KPI + 表格 + 快捷入口、空值统一灰“—”、快捷入口“最近使用/推荐”、本周重点 |
| 运行监控 | 系统健康总分 + 4 个关键状态、空态全部 `qc-empty` + 行动、新鲜度表固定表头、紧凑密度 |
| 品牌与动效 | 字标、登录品牌视觉、动效编排（120/200/320）、减少动效、移动端手势/底部 Sheet |
| 性能与治理 | app.css ≤280KB、首屏解码 ≤2.0MB、短线 DOM <3,500、债务不增长并下降 |

**非目标（明确不做）：**

- 不改任何 API、数据表、策略计算、评分口径、行情口径。
- 不重做全部约 40 个二级页；只做 PRD 点名的 6 个页面 + 登录/品牌层。
- 不引入第二套组件库、不升级 Vue/Element Plus 大版本、不重写路由。
- 不做完整品牌 VI/Logo 重设计；R3 只做字标、登录品牌视觉与动效资产。
- 不为“高级感”新增大面积 blur、渐变、3D、粒子。

## 1. 已定方案（若需调整请在审批时指出）

| 决策 | 方案 | 依据 |
|---|---|---|
| D3-01 页面范围 | 只做 PAG-05/06/07/08 + 登录品牌视觉 + 动效 + 性能；其余页面仅做统一主题回归 | PRD §6.3 |
| D3-02 美林关键指标 | 四象限各补 1 个“阶段关键指标”，值取现有 `merrillData.indicators`：复苏=PMI、过热=CPI、滞胀=GDP、衰退=M2；缺失显示“—”，不新增接口 | 不改数据口径 |
| D3-03 行情不可用指标 | 先隐藏；必须保留的位置显示“—”，hover/说明给原因（如“指数无总市值概念”），不再用大号“指数不适用”占位 | PAG-05 |
| D3-04 择时图例 | 按信号语义收敛为 4 个 chip：买入/加仓（红）、卖出/减仓（绿）、持有（金）、观望（灰）；“查看口径”打开现有 `matrix.legend` 与 Overlay 契约说明 | VIZ-01 |
| D3-05 智能评估指标卡 | 保留 4 张核心（评估总数/覆盖股票/自选股/组合持仓），其余（重点跟踪/自动评估/AI 调用）收进“更多指标” | PAG-06 |
| D3-06 策略研究空值 | 统一 `QuantFmt` 灰“—”；禁止用红色“-”表示空值；涨跌色只用于真实涨跌 | VIZ-03 |
| D3-07 运行监控健康 | 前端聚合现有 health/startup/freshness 数据为“健康总分 + 4 状态”，不新增后端接口 | PAG-08 |
| D3-08 品牌与动效 | 字标使用现有字体与品牌金；登录品牌视觉为低对比抽象 K 线/日历网格/数据流；动效只动 transform/opacity；`prefers-reduced-motion` 关闭非必要动画 | FND-04、PAG-01 |
| D3-09 性能口径 | 首屏以 PerformanceResource 实测为准（index + vendor + 首屏 CSS），不再用“dist 全量 JS 之和”冒充首屏；同时保留包体预算 | PERF-01 |
| D3-10 债务策略 | R3 内 `!important`、裸 hex、内联样式、card 变体“零新增”；`!important` 先降 30%（275→≤190），PRD <50 作为后续版本目标并登记 | GOV-03 |

> D3-10 是唯一需要用户确认的“降级目标”：PRD 要求 `!important` <50，但该债务横跨主题/组件/页面三层，R3 一次性清零会把页面回归风险推到不可控。建议 R3 先做到“零新增 + 降 30%”，剩余进 R4 债务清单。

## 2. 分波实施

### Wave 0 — 基线与新契约（不改业务）

| 任务 | 内容 | 产物 |
|---|---|---|
| W0-01 | 记录 R3 基线：R3 涉及 7 个页面 × 明暗 × 桌面/移动截图；首屏 PerformanceResource 清单（传输/解码）；LCP/INP/CLS；短线 DOM 与 12px 节点；app.css 体积；`audit_ui.py` 债务数字 | `docs/ui-audit/r3-baseline/` |
| W0-02 | 新增 R3 契约测试：美林/行情/择时/AI/研究/监控/品牌/动效/性能预算 | `tests/test_r3_ui_polish.py`、`tests/test_r3_perf_budget.py` |
| W0-03 | 扩展视觉回归页面清单：加入美林/行情/择时/AI/研究/监控/登录品牌 | `tests/e2e/visual_regression.py` |
| W0-04 | 更新 `scripts/ci/ui-budget.json`：登记 R3 新预算与“只减不增”项 | 预算文件 |

**退出：** 基线可复现；新用例先红；性能测量脚本可在本地重复跑出同一组数字。

### Wave 1 — 美林 / 行情 / 择时（PAG-05）

| 任务 | 文件 | 验收 |
|---|---|---|
| W1-01 美林标题结论 | `frontend/js/components/strategies/view-part1.js`、`strategies-page.js` | 标题区有一句“当前阶段 + 对策略的含义”，不新增接口 |
| W1-02 四象限关键指标 | 同上 | 每个象限卡底部显示 1 个阶段关键指标（PMI/CPI/GDP/M2），缺失“—”；不挤压阶段名 |
| W1-03 激活态 | `themes-pages.css` 或现有 merrill 样式 | 激活卡为金色描边 + 浅金底；非激活卡保持中性；暗色不刺眼 |
| W1-04 时间轴图例 | `view-part1.js` | 图例常驻，说明实色=已发生/斜纹=预测/宽度∝时长；不再只在 hover 才懂 |
| W1-05 美林空态/加载 | `view-part1.js`、`qc-skeleton` | “加载中...”改骨架；空态用 `qc-empty` + 行动（刷新/重评估） |
| W1-06 行情不可用指标 | `view-part1.js`、`view-part2.js`、`dialogs/index-detail.js` | 不可用指标隐藏或“— + 原因”；大号“指数不适用”清零 |
| W1-07 行情去卡中卡 | 行情模板 + CSS | 指标区从“卡中卡”改为分组行/分隔线；MA 图例 12px 且可开关 |
| W1-08 择时矩阵表头 | `overlay-radar.js` | 矩阵固定表头；列与 `matrix.strategies` 一一对应；横向滚动时首列固定 |
| W1-09 择时图例与口径 | `overlay-radar.js` | 4 个语义 chip + “查看口径”弹层；图例文字不再整段 12px |
| W1-10 择时空态/下半部 | `overlay-radar.js` | 空态给行动（去自选股/刷新）；下半部补“最近信号/如何解读”说明 |
| W1-11 三页图表统一 | `echarts-theme.js`、`charts.js` | 三页共用调色板、轴/图例/提示框 12px、网格弱化 |

**退出：** 三页无整段小字图例；矩阵列清晰；空态有行动；截图通过。

### Wave 2 — 智能评估（PAG-06）

| 任务 | 文件 | 验收 |
|---|---|---|
| W2-01 警告条让位 | `frontend/js/components/ai/view-part1.js`、全局提示层 | 警告/陈旧提示不遮挡二级标签；改为内容区细条或通知中心 |
| W2-02 核心指标 ≤4 | `ai/view-part1.js` | 首屏 4 张核心指标；其余进“更多指标”折叠；图标线性统一 |
| W2-03 推荐卡收敛 | `ai/view-part1.js` | 每列只保留：策略名、匹配度、1 句理由、1 个行动；删除 tag 云与 11px 长文 |
| W2-04 评分分布 | `ai/view-part1.js`、`watchlist/analytics.js` | 中性柱状图 + 低分红色描边；不整条高饱和红；标签可读 |
| W2-05 快捷操作避让 | `ai/view-part1.js`、FAB 规则 | 快捷操作不被 FAB 遮挡；输入聚焦/滚动到底部时 FAB 收起 |
| W2-06 移动端 | `ai/view-part1.js` + 响应式 | 390/320 无横向滚动；推荐卡单列 |

**退出：** 顶部标签完整可见；推荐卡无 11px 长文；评分分布可读。

### Wave 3 — 策略研究（PAG-07）

| 任务 | 文件 | 验收 |
|---|---|---|
| W3-01 标题与本周重点 | `frontend/js/components/research/view-part1.js`、`research-page.js` | 页面标题 22px（角色令牌）；标题下补“本周研究重点”一句话（由现有注册表/回测数据推导，缺失给默认文案） |
| W3-02 保留结构 | 同上 | 5 KPI + 跨策略对比表 + 快捷入口不删不改语义 |
| W3-03 空值统一 | `view-part1.js`、`research/view-part2.js`、`fmt.js` | 空值统一灰“—”；红色“-”清零；数字等宽 |
| W3-04 快捷入口标记 | `view-part1.js`、`recent.js` | 增加“最近使用/推荐”标记；顺序可按最近使用微调，但不改变入口集合 |
| W3-05 表格/图表统一 | `echarts-theme.js`、研究表格样式 | 表头 12/500、正文 ≥13、空值“—”；图表走统一主题 |

**退出：** 空值不误导；标题层级正确；表格可读；5 个入口全部可达。

### Wave 4 — 运行监控（PAG-08）

| 任务 | 文件 | 验收 |
|---|---|---|
| W4-01 健康总分 + 4 状态 | `frontend/js/components/system/view-part1.js`、`system-page.js` | 顶部仪表盘：健康总分 + 4 个关键状态（数据/调度/自检/新鲜度）；前端聚合，不新增接口 |
| W4-02 空态行动化 | `system/view-part1.js`、`view-part1b.js`、`view-part2b.js` | 所有“暂无数据”改 `qc-empty`：图标 + 原因 + 行动（刷新/运行自检） |
| W4-03 新鲜度表固定表头 | `view-part1.js`、`themes-pages.css` | 长表固定表头；空行合并为带操作的提示，不再逐行空白 |
| W4-04 紧凑密度 | `system` 页容器 | 监控页保持紧凑密度但卡片留白收敛；无大面积空白卡 |
| W4-05 截图与状态 | 视觉回归 | 健康/警告/错误三态可读；暗色对比度达标 |

**退出：** 健康状态一眼可读；无“暂无数据”裸文案；无大面积空白卡。

### Wave 5 — 品牌资产 / 登录 / 动效（PAG-01、FND-04）

| 任务 | 文件 | 验收 |
|---|---|---|
| W5-01 字标 | `Header.vue`、`Sidebar.vue`、登录页 | 字标统一；品牌金面积 ≤5%；不新增大图 |
| W5-02 登录品牌视觉 | 登录页模板与 CSS | 右侧/背景低对比抽象 K 线/日历网格/数据流；不再 2/3 空白；主 CTA 唯一 |
| W5-03 动效令牌 | `css/animations.css`、`tokens.css` | hover 120ms、展开 200ms、转场 320ms；只动 transform/opacity |
| W5-04 动效编排 | 页面切换/卡片 hover/数字变化/列表插入删除 | 同一套缓动；不引发布局抖动；`prefers-reduced-motion` 生效 |
| W5-05 移动端手势/Sheet | `mobile-gestures.js`、Dialog 组件、`MobileNav.vue` | 弹窗/详情用底部 Sheet；FAB 滚动/输入时收起；底栏不被遮挡 |
| W5-06 登录错误态 | 登录页 | 错误提示行内可见；对比度与焦点态达标 |

**退出：** 登录页构图平衡；动效一致且可关闭；移动端无遮挡。

### Wave 6 — 性能、治理与发布（PERF / GOV）

| 任务 | 内容 | 验收 |
|---|---|---|
| W6-01 首屏实测 | Playwright `PerformanceResource` 采集首屏 JS/CSS 传输与解码；记录 LCP/INP/CLS | 有可复现数字，不用 dist 总量代替首屏 |
| W6-02 CSS 收口 | `scripts/build_css.py` 增加保守压缩（去注释/空白）；按审计清单删除 0 引用选择器；合并重复声明 | app.css ≤280KB |
| W6-03 EP 样式按需 | `src/el-registry.js` 按组件引入 `element-plus/es/components/*/style/css`；移除 `index.html` 全量 `element-plus.css` | 首屏 CSS 显著下降；无组件样式缺失 |
| W6-04 JS 首屏收口 | 非首屏语言包（en/ja/ko/zh-TW）改动态加载；页面级大模块移入对应 lazy-entry；保留 vendor 分包 | 首屏解码 ≤2.0MB；dist 总量只减不增 |
| W6-05 短线 DOM | `shortterm/view-part1.js`、`view-part2.js`、`view-part1b.js` | 长表虚拟化/轻量表格/减少每页行数；DOM <3,500，12px 节点 <800 |
| W6-06 债务收敛 | `themes-components.css`、`themes.css`、`themes-features.css`、`layout.css` | `!important` 275→≤190 且零新增；裸 hex/内联样式/card 变体不增长 |
| W6-07 全量回归 | `pytest -m "not e2e"` + L0–L3 + 28 张截图 | 全绿；差异逐张说明 |
| W6-08 发布收敛 | 版本号 `7.36.0`；`build_css.py` + `vite build`；本地 ops:8000 启动 | 供用户人工核对 |

**退出：** 预算项全部达标或有用户书面豁免；构建产物与源码一致；本地可验收。

## 3. 文件影响面（预估）

- 美林/行情/择时：`frontend/js/components/strategies/view-part1.js`、`view-part2.js`、`strategies-page.js`、`frontend/js/components/overlay-radar.js`、`frontend/js/components/dialogs/index-detail.js`
- 智能评估：`frontend/js/components/ai/view-part1.js`、`frontend/js/components/ai-page.js`、`frontend/js/watchlist/analytics.js`
- 策略研究：`frontend/js/components/research/view-part1.js`、`view-part2.js`、`frontend/js/components/research-page.js`
- 运行监控：`frontend/js/components/system/view-part1.js`、`view-part1b.js`、`view-part2b.js`、`frontend/js/components/system-page.js`
- 品牌/登录/动效：登录页模板与 CSS、`frontend/src/components/Header.vue`、`Sidebar.vue`、`MobileNav.vue`、`frontend/css/animations.css`、`tokens.css`
- 图表：`frontend/js/echarts-theme.js`、`frontend/js/charts.js`
- 样式：`frontend/css/themes-pages.css`、`themes-market.css`、`themes-components.css`、`themes-features.css`、`components.css`
- 构建/性能：`frontend/src/globals.js`、`src/el-registry.js`、`src/main.js`、`vite.config.mjs`、`frontend/index.html`、`frontend/scripts/build_css.py`、`frontend/js/i18n.js` 与 `js/locales/*`
- 短线 DOM：`frontend/js/components/shortterm/view-part1.js`、`view-part2.js`、`view-part1b.js`
- 测试：`tests/test_r3_ui_polish.py`、`tests/test_r3_perf_budget.py`、`tests/e2e/visual_regression.py`、`tests/parity_golden/frontend_components_630.json`

> 页面模板仍以 JS 模板字符串为主，改结构必须同步 `frontend/index.html` 与 `frontend/dist` 构建；不允许只改源码不构建。

## 4. 性能方案（R3 重点）

### 4.1 首屏口径

- 用 Playwright 打开登录后的策略概览，采集 `PerformanceResource` 中 `initiatorType` 为 script/link 的资源，分别统计 `transferSize` 与 `decodedBodySize`。
- 首屏 = `index-*.js` + `vendor-vue-*.js` + `vendor-ep-*.js` + `vendor-lucide-*.js` + `app.css` + EP 样式 + 首屏字体；不把懒加载 chunk 算入首屏。
- 同时记录“dist JS 总量”作为包体预算，避免只优化首屏却让总量膨胀。

### 4.2 削减顺序

1. **EP CSS 按需**：先做，收益明确且不碰业务逻辑；用组件级 style 引入替换 356KB 全量 CSS。
2. **app.css 压缩 + 死规则删除**：保守压缩（不改变选择器语义），再按审计清单删除确认 0 引用的规则。
3. **语言包按需**：默认只加载 zh-CN；切换到其他语言时动态加载。
4. **业务首屏拆分**：把仅页面使用的 `portfolio`、`backtest`、`ai-chat`、`research` 等模块移入对应 lazy-entry；`main.js` 只保留壳层与全局契约。
5. **Element Plus 组件复核**：用 `scripts/gen_el_registry.py` 与实际模板扫描结果对照，删除确实未使用的组件（需先跑全量模板测试）。

### 4.3 短线 DOM

- 先测：记录“总览 / 涨停复盘 / 龙虎榜 / 板块 / 盘中异动”5 个标签的 DOM 数与 12px 节点数。
- 优化顺序：减少默认渲染行数 → 长表改 `qc-virtual-list` 或轻量表格 → 移除表格内重复标签/空占位。
- 目标：短线总览 DOM <3,500；12px 节点 <800；滚动不卡顿。

## 5. 风险与回退

| 风险 | 影响 | 对策 |
|---|---|---|
| 美林关键指标映射被理解为改口径 | 高 | 只在 UI 层取现有 indicators，文案标明“阶段关键指标”，不改后端 |
| 行情隐藏指标导致信息缺失 | 中 | 必须保留的位置显示“— + 原因”，并提供查看口径 |
| 择时矩阵固定表头/列宽破坏横向滚动 | 中 | 先截图验收 390/768/1440；保留首列 fixed |
| 智能评估删卡过度 | 中 | 只把非核心指标收进“更多”，入口仍可达 |
| CSS 压缩/删规则误伤主题 | 高 | 保守压缩；删规则前跑对比度/表面阶梯/截图；逐文件小步提交 |
| EP 按需样式漏组件 | 高 | 全量模板扫描 + 32 组件逐页走查；漏样式即回退整表 |
| 首屏拆分引入加载竞态 | 中 | 懒加载模块保持现有 `lazy-entry` 契约；失败有降级 |
| `!important` 清理引发层叠回归 | 高 | 先零新增，再按文件降 30%；每文件改完即跑主题/截图 |
| 性能目标一次性达不到 | 中 | Wave 0 先实测；按削减清单逐项做；未达标项在 Wave 6 报告列明，不静默降标 |

**回退：** R3 不引入双轨开关；每波独立可回退，回退方式为 `git revert` 对应 wave 提交，不影响数据与 API。EP 样式按需若造成组件异常，单独回退 W6-03 即可恢复全量 CSS。

## 6. DoD 清单

- [ ] 美林四象限有阶段关键指标；时间轴图例常驻；激活态金色描边+浅金底；标题区一句结论。
- [ ] 行情无大号“指数不适用”；不可用指标“— + 原因”；MA 图例 12px 可开关；无卡中卡。
- [ ] 择时矩阵固定表头；列与策略一一对应；4 个图例 chip + 查看口径；空态有行动。
- [ ] 智能评估顶部标签完整可见；核心指标 ≤4；“更多指标”可达；推荐卡 4 要素；评分分布中性。
- [ ] 策略研究标题 22px；5 KPI + 表格 + 快捷入口保留；空值灰“—”；快捷入口有最近/推荐标记。
- [ ] 运行监控有健康总分 + 4 状态；无裸“暂无数据”；新鲜度表固定表头。
- [ ] 登录页构图平衡；字标统一；动效 120/200/320 且减少动效生效。
- [ ] app.css ≤280KB；首屏解码 ≤2.0MB；短线 DOM <3,500、12px 节点 <800。
- [ ] `!important` 275→≤190 且零新增；裸 hex/内联样式/card 变体不增长。
- [ ] 全量测试通过；28 张视觉基线更新并可解释；本地 ops:8000 启动供人工核对。

## 7. 审批

批准后按 **Wave 0 → Wave 6** 顺序执行；每波完成后给出可核对结果。若某波需要产品决策（尤其是 D3-10 的 `!important` 目标、性能预算是否允许两阶段达成），停下来说明选项，不擅自扩张。

| 角色 | 结论 | 日期 |
|---|---|---|
| 产品/用户 | 已批准（2026-12-09） | |
| 开发 | Wave 0–5 已实施；Wave 6 部分达成 | |

## 8. 实施结果（2026-12-09）

| 项 | 结果 |
|---|---|
| 美林时钟 | 标题区一句阶段结论；四象限补 PMI/CPI/GDP/M2 阶段关键指标；激活态金色描边+浅金底；时间轴图例常驻 |
| 大盘行情 | 指数总市值改「— + 原因」；K 线 tooltip 过滤「不适用」；MA 图例 12px |
| 择时雷达 | 矩阵 `max-height=520` 固定表头；4 个图例 chip + 查看口径；空态提供「去添加自选股/刷新矩阵」；补矩阵解读 |
| 智能评估 | 核心指标 4 张 + 更多指标；推荐卡收敛为名称/匹配度/理由/行动；评分分布中性柱 + 低分红描边；ElMessage 改右上角轻提示 |
| 策略研究 | 标题改「策略研究」；本周研究重点；快捷入口「推荐/最近使用」；年化空值灰色「—」 |
| 运行监控 | 顶部健康总分 + 4 状态；新鲜度/自愈空态改 `qc-state-panel` + 刷新；新鲜度表 `max-height=360` 固定表头 |
| 平台设置 | 按用户复核意见移除左侧分组导航与吸底保存栏，恢复原纵向卡片布局；子页仍用顶部二级标签切换 |
| 品牌/动效 | 侧栏 `qc-wordmark`；登录品牌视觉（抽象 K 线）；动效令牌 120/200/320ms；减少动效沿用现有规则 |
| 短线 DOM | 总览由约 5,325 → **1,128**；行业强度默认 20 行 + 展开全部 |
| app.css | 510 KB → **337 KB**（新增保守压缩），目标 280 KB 未达 |
| 首屏解码 | 2.42 MB → **2.28 MB**，目标 2.0 MB 未达 |
| dist JS 总量 | 2.52 MB → **2.42 MB**，未增长 |
| `!important` | 275 → **275**（零新增；降 30% 目标未达） |
| 测试 | 全量非 e2e **5310 passed / 3 skipped / 2 xfailed**；R3 契约 8 项通过 |

### 8.1 平台设置布局回退（2026-12-09 用户复核）

用户明确不需要「平台设置」左侧配置菜单。R2 的 6 组左导航 + 吸底保存已整体移除：

- 页面恢复原纵向卡片布局，子页切换继续使用顶部二级标签。
- 移除 `SETTINGS_GROUPS`、`settingsDirty`、`systemSaveCurrent`、`systemResetCurrent` 与相关 CSS。
- 配置保存回到原有「保存全部配置 / 重置配置」入口，不再提供吸底保存栏。
- `test_r2_ui_structure.py` 改为断言左导航/吸底保存不存在，防止回归。

### 8.2 性能未达项与后续

- app.css 剩余 57 KB：需要把 `themes-pages.css` 按域拆成按需加载的页面 CSS，或继续清理高置信死规则。R3 已完成压缩与死规则评估，未做拆分以避免登录后 FOUC。
- 首屏剩余 0.28 MB：`vendor-ep` 906 KB 占大头。下一步为 `el-table`、`date-picker` 等重组件做异步注册 + Vite 独立分包；本轮未动注册表，避免模板渲染空组件的回归。
- `!important` 275 → 190：本轮只做到零新增；主题层清理需要逐文件回归，未在 R3 内强推。

> 上述两项性能预算在 `tests/test_r3_perf_budget.py` 以 `xfail` 显式登记，不静默降标；R4 继续收口。
