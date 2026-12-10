# 美林时钟前端界面与交互评估报告

- 评估日期：2026-12-10
- 评估对象：策略概览 › 美林时钟子页（桌面 1600×1000、移动 390×844）
- 评估范围：四象限卡片布局与信息密度、阶段详情弹框、配置与刷新交互、移动端适配
- 方法：运行态截图 + DOM 测量（卡片/弹框尺寸、分区高度、滚动容器、可访问性属性），代码走查（[view-part1.js](../frontend/js/components/strategies/view-part1.js)、[merrill-detail.js](../frontend/js/components/dialogs/merrill-detail.js)、[merrill.js](../frontend/js/merrill.js)）
- 约束：本报告只做评估与优化建议，不改阶段判定口径、API 与数据字段

---

## 1. 结论

整体框架成立：四象限顺时针顺序正确、当前阶段有高亮、阶段切换/数据订正/数据过期三种状态都有显式提示，页面主体信息完整。用户提出的两个感受都能被实测数据证实：

1. **四卡内部确实空**：桌面端单卡 649×129px，内容仅图标 + 名称 + 一行副标题 + 一行指标，且全部居中；最长文本约 150px，左右各空约 240px，横向空白约七成。
2. **弹框内容确实多**：桌面端弹框实测 1100×3054px（非当前阶段）/ 2602px（当前阶段），可视区 1000px，需要滚动约 3 屏 / 2.6 屏；共 9 个内容分区，其中「历史轮次」单区 632px 占据首屏，用户首屏看不到资产与策略建议。

另外发现 **2 个确定的缺陷级问题**（非纯审美）：

- 移动端弹框头部被挤成竖排：「过热期」标题与阶段描述实际宽度只有 **39px**，逐字换行，头部高度被撑到 **368px**（应 ≤160px）。
- 「刷新间隔(分钟)」的选项值是 10/30/60 秒而非分钟；默认值 300 秒在下拉中无匹配项，直接显示数字「300」。平台设置页的同名配置又使用 300/600/1800/3600 秒，两处入口选项互斥。

结论：**值得做一轮“卡片重排 + 弹框分层 + 移动端修复”的定向优化**，不需要重做美林时钟整体信息架构。

---

## 2. 实测数据

### 2.1 主页面（1600×1000）

| 项目 | 实测 | 说明 |
|---|---|---|
| `main-content` 高度 | 1401px / 可视 960px | 约 1.46 屏，页面本身不算长 |
| 单张阶段卡 | 649×129px | 2×2 栅格，四卡等高 |
| 卡内内容高度 | 99px（icon 26 + 名称 20 + 副标题 17 + 指标行 24 + 间距） | 上下剩余约 30px |
| 卡内最长文本 | 约 150px（副标题） | 居中，左右各约 240px 空白 |
| 四卡指标 | 复苏 PMI 49.40 / 过热 CPI 0.80% / 滞胀 GDP 5.00% / 衰退 M2 9.80% | 四个不同字段，均为“当前值”，无单位/时间/口径说明 |
| 页面模块 | 页头结论 → 四卡 → 阶段描述 → 当前周期进度 → 本轮演进 → 历史周期 → 多维评分 → 底部提示 | 底部提示「点击阶段卡片查看…」距四卡约 900px |

### 2.2 阶段详情弹框

| 项目 | 当前阶段（过热） | 非当前阶段（复苏） |
|---|---:|---:|
| 弹框尺寸 | 1100×2602px | 1100×3054px |
| 可视区 | 1000px | 1000px |
| 需滚动 | 约 1.6 屏 | 约 2.0 屏 |
| 滚动容器 | `.el-overlay-dialog`（外层） | 同左 |
| 头部 `position` | `static` | `static` |

分区高度（当前阶段版）：

| 分区 | 高度 | 占比 |
|---|---:|---:|
| 当前周期实时进度 | 180px | 6.9% |
| 经济特征 | 312px | 12.0% |
| 多维度评分详情 | 292px | 11.2% |
| 资产配置建议 | 311px | 12.0% |
| 行业配置建议 | 183px | 7.0% |
| 策略建议 | 176px | 6.8% |
| 历史统计 | 148px | 5.7% |
| 典型历史案例 | 181px | 7.0% |
| 风险提示 | 181px | 7.0% |
| 弹框头部 | 102px | — |
| 底部装饰 + 免责 | 32px | — |

非当前阶段把「当前周期实时进度」替换为「历史轮次（共 5 轮）」**632px**（约 21%），首屏被历史列表占满。

其他实测：

- 弹框宽度在代码中声明 800px（组件）/ 900px（主题 CSS），实际渲染 1100px，样式层叠来源不清晰。
- 桌面端滚动外层遮罩，移动端改为弹框 `body` 内部滚动（body scrollHeight 3627 / client 735），两端滚动模型不一致。
- 「多维度评分详情」的数值列被压成两行：`+0.13` 显示为 `+0.1 / 3`，`+0.56` 显示为 `+0.5 / 6`。
- 经济特征 5 项在 2 列网格中最后一项单独占左列，右侧整块留空。
- 资产配置 4 项的「预期收益」全部为 `—`，卡片呈空壳状态。
- 早期预警直接显示原始键名 `boundary_proximity`，未本地化。
- 弹框内「多维度评分详情」「历史轮次」与页面已有的「多维度评分」「历史周期」重复。

### 2.3 移动端（390×844）

| 项目 | 实测 | 说明 |
|---|---|---|
| 页面四卡 | 2 列，单卡约 184px 宽 | 卡片布局正常，空白感明显弱于桌面 |
| 弹框 | 371×822px | `body` 可滚（3627/735） |
| 弹框头部 | 高 368px | `.merrill-title` 宽 39px、描述宽 39px，逐字竖排 |
| 阶段标签 | 宽 213px | 右侧 badge 不收窄，挤压左侧标题列 |
| 进度四格 | 日期 `2026-10-19` 换行 | 可用，但可读性一般 |

### 2.4 配置与交互

| 项目 | 实测 | 说明 |
|---|---|---|
| 刷新间隔默认值 | 300（秒） | 美林页下拉选项仅 10/30/60，无 300，故直接显示数字 300 |
| 刷新间隔单位 | 标签写「分钟」，实际 `refreshInterval * 1000` 毫秒 | 选 10 → 实际每 10 秒请求一次 |
| 平台设置页同项 | 300/600/1800/3600 秒，标签为 5/10/30/60 分钟 | 与美林页共用同一 state/localStorage，选项互斥 |
| 卡片可访问性 | `div`，无 `tabindex` / `role` / `aria-label` | 键盘与读屏不可打开详情 |
| 卡片 affordance | 仅 hover 边框变化 | 无“详情”提示，页面底部提示距卡片约 900px |
| 重评估入口 | 位于「配置」展开面板内 | 查看当前状态需先展开配置 |
| 状态提示 | 切换 toast、订正角标、stale 角标齐全 | 这部分做得完整，建议保留 |

---

## 3. 问题清单

### P1（缺陷级，建议本轮修复）

| ID | 问题 | 证据 | 影响 |
|---|---|---|---|
| MC-01 | 移动端弹框头部竖排：标题与描述宽 39px，头部高 368px | [07-dialog-mobile-top.png](ui-audit/merrill-review/07-dialog-mobile-top.png) | 首屏几乎不可读，明显不专业 |
| MC-02 | 「刷新间隔(分钟)」单位与选项不一致；默认 300 显示为裸数字；与平台设置页选项互斥 | [03-config-open.png](ui-audit/merrill-review/03-config-open.png) | 用户误解刷新频率，可能每 10 秒高频请求；两处配置互相踩踏 |
| MC-03 | 弹框 2.6–3.0 屏长，头部不吸顶，滚到下半部分后关闭按钮不可见 | [04](ui-audit/merrill-review/04-dialog-desktop-top.png) [05](ui-audit/merrill-review/05-dialog-desktop-mid.png) [06](ui-audit/merrill-review/06-dialog-desktop-bottom.png) | 长内容浏览与退出成本高 |
| MC-04 | 多维度评分数值列换行（+0.1/3） | [05-dialog-desktop-mid.png](ui-audit/merrill-review/05-dialog-desktop-mid.png) | 数值误读，排版粗糙 |

### P2（体验与信息密度）

| ID | 问题 | 证据 | 建议方向 |
|---|---|---|---|
| MC-05 | 四卡横向空白约七成，内容全部居中，缺少“可点开”的视觉暗示 | [01-page-desktop.png](ui-audit/merrill-review/01-page-desktop.png) | 改左对齐横排或增加阶段特征行，空白压到 40% 以内 |
| MC-06 | 四卡各展示一个不同指标（PMI/CPI/GDP/M2），均为当前值，无单位、时间、口径 | 同上 | 统一为「增长/通胀」两指标，或标注“当前值 + 截至日期” |
| MC-07 | 弹框与页面重复：历史轮次 vs 历史周期、多维度评分 vs 多维度评分详情 | 弹框截图 + 页面截图 | 弹框去掉重复区，页面已有内容不二次搬运 |
| MC-08 | 弹框分区密度失衡：历史轮次 632px 占首屏，统计/案例/风险各 148–181px，区间距统一 32px | 实测表 | 历史轮次折叠为“最近 1 轮 + 展开全部”，核心建议前置 |
| MC-09 | 经济特征 5 项两列留空；资产配置「预期收益：—」全空 | [05](ui-audit/merrill-review/05-dialog-desktop-mid.png) | 特征改 1/3 列自适应；空值隐藏整行而非显示破折号 |
| MC-10 | 早期预警显示原始键 `boundary_proximity` | [05-dialog-desktop-mid.png](ui-audit/merrill-review/05-dialog-desktop-mid.png) | 增加中英文案映射，未知键兜底 |
| MC-11 | 阶段卡键盘不可达 | DOM 实测无 tabindex/role | 加 `role="button"`、`tabindex="0"`、Enter/Space |
| MC-12 | 桌面滚外层、移动滚 `body`，滚动模型不一致 | DOM 实测 | 统一为弹框 `body` 内滚 + 头部固定 |
| MC-13 | 弹框标题三层重复：窗口标题「过热期 - 详细分析报告」+ 内部 header「过热期」+ 描述 | 弹框截图 | 窗口标题只留“阶段详情”，阶段名只在 header 出现一次 |

### P3（可选打磨）

| ID | 问题 | 建议 |
|---|---|---|
| MC-14 | 底部提示「点击阶段卡片…」距四卡 900px | 提示上移到四卡下方，或卡片内加“详情 ›” |
| MC-15 | 手动重评估藏在配置面板内 | 页头“配置”旁加次级按钮，或在弹框顶部提供 |
| MC-16 | 长弹框无目录/锚点 | 顶部加分区 chips，或右侧锚点导航 |
| MC-17 | 移动端进度卡日期换行 | 日期缩写（`2026-10`）或字号降一档 |

---

## 4. 分区详评

### 4.1 四象限卡片

**做对的部分**：顺时针顺序（复苏→过热→滞胀→衰退）、当前阶段浅色底 + 边框高亮、阶段色通过 `color-mix` 与卡片底混合，明暗主题都能自适应；每卡一个关键指标的方向是对的。

**空白的根因**：卡片是 2 列大格（649px 宽），内部却是“居中竖排四行”，信息带宽度只有约 150px。纵向 129px 并不空，空的是横向。移动端 184px 宽时反而合适，说明问题只在大屏。

**建议重排为“左文右指标”**：

```text
┌──────────────────────────────────────────────┐
│ [icon] 复苏期            当前 PMI 49.40      │
│        股票为王 · 现金贬值   增长修复 · 通胀温和│
│        查看阶段详情 ›                         │
└──────────────────────────────────────────────┘
```

- 左列：图标 + 阶段名 + 资产偏好 + 一句阶段解读（左对齐）
- 右列：大号指标 + 单位 + “截至日期”小字
- 右下或底部：`查看阶段详情 ›`，同时解决 MC-05 / MC-06 / MC-14
- 卡片高度可保持 112–129px，无需增高；横向空白可降到约 30–35%

不喜欢左右分栏时，备选方案是四卡改为“2×2 象限图 + 轴标签（增长↑/通胀↑）”，视觉上更贴合美林时钟语义，但改动面更大，不作为首选。

### 4.2 阶段详情弹框

**内容价值**：资产配置、行业配置、策略建议、历史统计、案例、风险这 6 块是页面没有的，是弹框的核心价值；当前周期实时进度也只在当前阶段弹框出现。

**问题**：历史轮次（632px）与多维度评分（292px）在页面上已有同源信息，却被放在弹框最前面，把核心建议推到了第 2–3 屏。加上固定 32px 的分区间距、空置的预期收益、大块 header，弹框显得“内容很多但重点很晚”。

**建议分层**（不改字段，只调顺序与折叠）：

1. 首屏：阶段判断（growth/inflation 标签）+ 当前周期实时进度（当前阶段）或最近一轮摘要（非当前阶段）
2. 第二屏：资产配置（4 项）+ 策略建议（主推/次选）—— 用户最需要的结论
3. 第三屏：行业配置 + 历史统计
4. 折叠区：历史轮次全部（默认只显示最近 1 轮）、多维度评分详情、典型案例、风险提示
5. 弹框 `body` 固定 `max-height: calc(100vh - 140px)` 内滚，头部 sticky，底部提供“关闭”

这样可把首屏信息命中率从“历史轮次”提升到“阶段结论 + 配置建议”，整体高度预计可从 2600–3050px 降到 1400–1700px（折叠区不计入首屏高度）。

### 4.3 配置与自动刷新

这是本轮唯一涉及“功能语义”的问题，但修复不需要改后端：

- 美林页选项 `10/30/60` 与标签「分钟」矛盾；实际按秒执行
- 默认 300 秒无匹配项，下拉显示裸数字 300
- 平台设置页选项 `300/600/1800/3600`（秒）标签正确，但和美林页共用同一个 `merrill_clock_config`

建议统一为“分钟”语义：两处都用 `5/10/30/60` 分钟，保存时 `minutes * 60` 秒；显示时 `seconds / 60`。同时把“手动重评估”从配置面板提到页头，配置面板只留自动刷新开关与间隔。

### 4.4 移动端

页面四卡两列是可用的；真正的问题集中在弹框：

- header 应改为纵向布局：标题/描述占满宽度，阶段标签单独一行，或标签缩小到 120px 内
- 弹框全屏（100vw、无圆角）可以保留，但需要固定头部 + 底部关闭
- 进度四格在 390px 下建议 2×2，而不是强行 4 列

---

## 5. 优化优先级建议

| 阶段 | 内容 | 风险 | 预计改动 |
|---|---|---|---|
| 第一步（P1） | MC-01 移动端头部、MC-02 刷新间隔单位、MC-03 弹框内滚 + 头部吸顶、MC-04 数值不换行 | 低，纯样式 + 配置值域 | 3 个 CSS 文件 + merrill.js 选项 |
| 第二步（P2） | MC-05/06 四卡左文右指标、MC-07/08 弹框去重与折叠、MC-09/10 空值与文案、MC-11 键盘可达 | 中，模板结构调整 | view-part1.js + merrill-detail.js + components.css |
| 第三步（可选） | MC-12~17 滚动统一、目录、提示位置、日期格式 | 低 | 渐进式 |

不建议的改动：

- 不重做美林时钟信息架构，不引入新的图表库
- 不改变阶段判定、指标来源与 `stage` 字段口径
- 不删除“评估轨迹/本轮演进/历史周期”等已有页面模块

---

## 6. 验收标准（建议）

1. 桌面四卡横向空白 ≤40%，四卡等高，单卡高度 112–129px；卡片内有明确“查看详情”入口。
2. 阶段详情弹框桌面高度 ≤1.2 屏（约 1100px），或首屏必须包含资产配置/策略建议；关闭按钮在滚动过程中始终可见。
3. 移动端弹框 header ≤160px，阶段名与描述单行或两行内正常横排。
4. 「刷新间隔」两处入口选项一致、单位一致，默认显示「5 分钟」；不再出现裸数字 300。
5. 多维度评分数值单行展示；无 `boundary_proximity` 之类的原始键。
6. 阶段卡可通过 Tab 聚焦、Enter/Space 打开弹框。
7. 全量非 e2e 测试通过，`audit_ui.py --check` 预算不超限。

---

## 7. 证据与复现

- 截图目录：`docs/ui-audit/merrill-review/`
  - `01-page-desktop.png` 桌面整页
  - `02-page-mobile.png` 移动端整页
  - `03-config-open.png` 配置面板展开（可见间隔 300）
  - `04-dialog-desktop-top.png` 当前阶段弹框首屏
  - `05-dialog-desktop-mid.png` 弹框中段（数值换行、特征留空、空收益）
  - `06-dialog-desktop-bottom.png` 弹框底部
  - `07-dialog-mobile-top.png` 移动端弹框头部竖排
  - `08-dialog-recovery-top.png` 非当前阶段弹框首屏（历史轮次占满）
- 本地服务：`http://127.0.0.1:8000/`（admin/admin）
- 关键代码位置：
  - 四卡模板：[view-part1.js](../frontend/js/components/strategies/view-part1.js#L243-L258)
  - 卡片样式：[themes-features.css](../frontend/css/themes-features.css#L243-L268)
  - 卡片指标映射：[strategies-page.js](../frontend/js/components/strategies-page.js#L639-L654)
  - 详情弹框模板：[merrill-detail.js](../frontend/js/components/dialogs/merrill-detail.js#L30-L255)
  - 弹框样式：[themes-features.css](../frontend/css/themes-features.css#L490-L566)
  - 弹框打开/滚动锁：[merrill.js](../frontend/js/merrill.js#L348-L392)
  - 刷新间隔默认值与定时器：[merrill.js](../frontend/js/merrill.js#L68)、[merrill.js](../frontend/js/merrill.js#L394-L406)
  - 平台设置页同名配置：[system/view-part2.js](../frontend/js/components/system/view-part2.js#L130-L145)

---

## 8. 布局优化方案（细化）

本节针对两个核心问题给出可直接落地的布局方案：**四卡内部空白**、**阶段详情弹框过长**。两套方案都不改后端字段与阶段判定，只调整模板结构、栅格与滚动容器。

### 8.1 四象限卡片：从“居中四行”改为“左文右指标”

#### 现状问题定位

- 卡片 649×129px，内容为 icon → 名称 → 副标题 → 指标，全部 `text-align: center`；
- 单行最长文本约 150px，两侧各约 240px 空白，横向内容占比约 23%；
- 指标行用了 `justify-content: space-between`，反而把标签和值拉到卡片两端，中间空出一大段；
- 没有“可点击查看详情”的暗示，点击行为只靠 hover 边框表达。

#### 方案 V1（推荐先做，零逻辑改动）

每个卡片内部改成两列：左列文本左对齐，右列指标块，底部一行详情入口。

```text
┌ 649 × 112 ──────────────────────────────────────────────┐
│  ┌──┐  复苏期                        当前 PMI          │
│  │☘ │  股票为王 · 现金贬值            49.40            │
│  └──┘  增长修复、通胀温和              截至 12-09      │
│        查看详情 ›                                       │
└─────────────────────────────────────────────────────────┘
```

| 区域 | 内容 | 尺寸建议 |
|---|---|---|
| 左列 | 28px 图标（浅色圆底）+ 阶段名 15px/600 + 资产偏好 12px + 一句解读 12px + “查看详情 ›” 12px | 占 `1fr`，最小 0，允许省略号 |
| 右列 | 指标标签 11px + 数值 22px tabular + 口径「截至 MM-DD」10px | `auto`，约 110–130px |
| 卡片 | 2 列栅格，垂直居中，左对齐；高 108–116px | `padding: 14px 16px`，`gap: 16px` |
| 栅格 | 桌面 2×2 不变；≤768px 回退为“居中竖排单指标”现有样式 | 移动端维持现状 |

**空白率变化**：内容带宽度从约 150px 提升到约 480–510px，横向空白从约 77% 降到 20–25%。

**模板结构建议**（[view-part1.js](../frontend/js/components/strategies/view-part1.js#L243-L258)）：

```html
<div v-for="s in stages" :key="s.key" @click.prevent="showStageDetail(s.key)"
     class="merrill-stage-card" :class="{ 'is-active': merrillData.stage === s.key }"
     role="button" tabindex="0" @keydown.enter.prevent="showStageDetail(s.key)"
     @keydown.space.prevent="showStageDetail(s.key)">
    <div class="merrill-stage-main">
        <div class="merrill-stage-icon"><qc-icon :name="s.icon" :size="20" /></div>
        <div class="merrill-stage-name" :style="{color: s.textColor}">{{ s.name }}</div>
        <div class="merrill-stage-desc">{{ s.tagline }}</div>
    </div>
    <div class="merrill-stage-metrics">
        <span class="merrill-stage-metric-label">{{ stageIndicator(s).label }}</span>
        <b class="merrill-stage-metric-value">{{ stageIndicator(s).value }}</b>
        <span class="merrill-stage-metric-note">当前值</span>
    </div>
    <span class="merrill-stage-link">查看详情 ›</span>
</div>
```

```css
.merrill-stage-card {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  grid-template-rows: auto auto;
  align-items: center;
  gap: 2px 16px;
  padding: 14px 16px;
  text-align: left;
}
.merrill-stage-main { display: grid; grid-template-columns: 28px 1fr; column-gap: 10px; align-items: center; min-width: 0; }
.merrill-stage-icon { grid-row: 1 / span 2; width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; background: var(--surface-sunken); }
.merrill-stage-name { font-size: 15px; font-weight: 600; }
.merrill-stage-desc { font-size: 12px; color: var(--text-tertiary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.merrill-stage-metrics { grid-row: 1 / span 2; text-align: right; display: flex; flex-direction: column; align-items: flex-end; }
.merrill-stage-metric-value { font-size: 22px; font-variant-numeric: tabular-nums; }
.merrill-stage-metric-label, .merrill-stage-metric-note { font-size: 11px; color: var(--text-tertiary); }
.merrill-stage-link { grid-column: 1 / -1; margin-top: 4px; font-size: 12px; color: var(--primary-color); }
```

#### 方案 V2（语义增强，需改前端指标映射）

V1 的四卡仍各自展示不同字段（PMI/CPI/GDP/M2），用户难以横向比较。V2 把四卡统一为「增长 / 通胀」两个小指标，右侧变成 2×2 mini 指标块：

```text
┌ 649 × 116 ──────────────────────────────────────────────┐
│  ┌──┐  复苏期                    增长  49.4  ↑         │
│  │☘ │  股票为王 · 现金贬值        通胀   0.8%  →         │
│  └──┘  增长修复、通胀温和                                │
│        查看详情 ›                                        │
└─────────────────────────────────────────────────────────┘
```

- 需要把 [stageIndicator](../frontend/js/components/strategies-page.js#L639-L654) 扩展为返回 `{growth, inflation}` 两个值（仍取 `merrillData.indicators`，不改后端）；
- 四卡指标口径一致，右侧 2×2 区域天然填充宽度，空白进一步降低；
- 代价是四卡失去“阶段专属指标”的差异感，建议在阶段名旁保留资产偏好文案作为区分。

#### 方案 V3（备选，不推荐本轮）

四卡改为标准四象限矩阵：横轴“增长↑/↓”、纵轴“通胀↑/↓”，阶段块固定在四个象限内，当前阶段加脉冲边框。视觉最贴合美林时钟语义，但需要重写容器结构、响应式与点击热区，改动面明显大于 V1/V2，建议放到后续设计轮。

#### 落地顺序

1. V1（模板 + CSS，约 1 个文件模板 + 1 个 CSS 文件）
2. 验收：卡片高度 ≤116px、横向空白 ≤30%、四卡等高、移动端不回归
3. 如仍显空，再评估 V2；V3 单独立项

---

### 8.2 阶段详情弹框：从“纵向 9 段”改为“两列 + 折叠”

#### 现状问题定位

- 弹框 1100×2602/3054px，9 个分区纵向平铺，区间距固定 32px；
- 首屏被「历史轮次（632px）」占满，资产/策略建议在第 2–3 屏；
- 桌面滚外层遮罩、移动滚 `body`，头部 `static`，滚下去后关闭按钮消失；
- 「历史轮次」「多维度评分」与页面已有模块重复。

#### 目标布局（桌面 960px，首屏一屏内）

```text
┌ 弹框 960 × ≤1000 ───────────────────────────────────────────┐
│ [● 过热期]  经济增长上行 / 通胀上行        置信度 中    [×] │ 64 固定
├─────────────────────────────────────────────────────────────┤
│ ┌ 阶段判断 200 ───────────┐ ┌ 资产配置 220 ───────────────┐ │
│ │ 起始 2026-10-19         │ │ 商品 #1  超配 · 预期 +8.2%  │ │
│ │ 已持续 51 天 · 早期     │ │ 股票 #2  标配 · 预期 —      │ │
│ │ 进度 19% → 滞胀 54%     │ │ 债券 #4  低配 · 预期 —      │ │
│ │ 触发信号：PMI<50…       │ │ 现金 #3  保持流动性         │ │
│ └─────────────────────────┘ └─────────────────────────────┘ │
│ ┌ 策略建议 150（全宽） ───────────────────────────────────┐ │
│ │ 主推：价值策略 · 防御策略 · 周期股策略                  │ │
│ │ 次选：红利策略 · 商品 CTA       理由：通胀上行…         │ │
│ └─────────────────────────────────────────────────────────┘ │
│ ┌ 行业配置 160 ───────────┐ ┌ 历史统计 160 ───────────────┐ │
│ │ 3 条行业建议            │ │ 4 格 2×2                    │ │
│ └─────────────────────────┘ └─────────────────────────────┘ │
│ ┌ 典型案例 130 ───────────────────────────────────────────┐ │
│ └─────────────────────────────────────────────────────────┘ │
│ ┌ ⚠ 风险提示 110（不折叠） ───────────────────────────────┐ │
│ └─────────────────────────────────────────────────────────┘ │
│ ▸ 历史轮次（5 轮）    ▸ 多维度评分详情（页面已有）          │ 折叠
├─────────────────────────────────────────────────────────────┤
│                                                  [关闭]     │ 56 固定
└─────────────────────────────────────────────────────────────┘
```

#### 高度预算

| 区块 | 高度 | 说明 |
|---|---:|---|
| 头部（固定） | 64 | 阶段名 + 阶段标签 + 关闭；只出现一次 |
| 阶段判断 / 资产配置 | 220 | 左右两列，取较高者 |
| 策略建议 | 150 | 主推/次选 + 理由，全宽 |
| 行业配置 / 历史统计 | 160 | 左右两列 |
| 典型历史案例 | 130 | 最多 3 条 |
| 风险提示 | 110 | 合规内容，默认展开、不折叠 |
| 分区间距 | 80 | 5 × 16px |
| 底部关闭栏（固定） | 56 | 移动端必须 |
| **合计** | **≈970** | 桌面 1000px 视口一屏内；折叠区不计 |

对比现状 2602–3054px，**折叠态总高约降低 62–68%**。

#### 内容映射（现有分区 → 新位置）

| 现有分区 | 处理 | 原因 |
|---|---|---|
| 阶段概览 header（102px） | 合并进固定头部 | 标题/描述重复 |
| 当前周期实时进度 | 左列「阶段判断」精简为 4 行 | 保留核心数值，去掉 4 宫格大卡 |
| 历史轮次（632px） | 折叠，默认只显示最近 1 轮摘要 | 页面「历史周期」已有全量 |
| 经济特征（312px） | 收进「阶段判断」下方或折叠 | 5 条一句话，占高但信息密度低 |
| 多维度评分详情（292px） | 删除（页面已有） | 完全重复 |
| 资产配置（311px） | 右上 2×2 卡 | 用户最关心的结论前置 |
| 策略建议（176px） | 第二行全宽 | 结论前置 |
| 行业配置（183px） | 与历史统计并排 | 压缩纵向高度 |
| 历史统计（148px） | 与行业配置并排，2×2 | 压缩纵向高度 |
| 典型历史案例（181px） | 保留，限 3 条 | 信息有价值的补充 |
| 风险提示（181px） | 保留，不折叠 | 合规要求 |
| 底部金色装饰（32px） | 改为底部关闭栏内的免责一行 | 去掉纯装饰占高 |

#### 滚动与固定规则

- 弹框宽度：桌面 `960px`（`max-width: 95vw`），当前实测 1100px 偏宽；
- 弹框 `max-height: calc(100vh - 96px)`，`margin: 48px auto`；
- **只让 `el-dialog__body` 滚动**：`overflow-y: auto; overscroll-behavior: contain;`
- 头部与底部不随 body 滚动（结构上 header/footer 在 body 外，天然固定；不能再用“整框超长 + 外层遮罩滚动”）；
- 移动端：`width: 100vw; height: 100dvh; margin: 0; border-radius: 0;`，头部 56px、底部 56px，body 内部滚动。

```css
.merrill-detail-dialog .el-dialog {
  width: 960px;
  max-width: 95vw;
  max-height: calc(100vh - 96px);
  margin: 48px auto;
  display: flex;
  flex-direction: column;
}
.merrill-detail-dialog .el-dialog__header { flex: 0 0 auto; }
.merrill-detail-dialog .el-dialog__body { flex: 1 1 auto; overflow-y: auto; overscroll-behavior: contain; }
.merrill-detail-dialog .md-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.merrill-detail-dialog .detail-section { margin-bottom: 16px; } /* 32 → 16 */
@media (max-width: 768px) {
  .merrill-detail-dialog .el-dialog { width: 100vw; max-width: 100vw; height: 100dvh; max-height: 100dvh; margin: 0; border-radius: 0; }
  .merrill-detail-dialog .md-grid-2 { grid-template-columns: 1fr; }
  .merrill-detail-dialog .merrill-detail-header { flex-direction: column; align-items: flex-start; gap: 8px; }
  .merrill-detail-dialog .stage-badge { max-width: 100%; }
}
```

#### 折叠区实现

- 用 `el-collapse` 包「历史轮次」与「多维度评分详情」，默认全部收起；
- 历史轮次展开后仍按现有轮次列表渲染，但默认只渲染最近 1 轮，底部「展开全部 N 轮」按钮切换 `slice(1)`；
- 多维度评分详情建议直接删除（页面已有同名完整模块）；若产品坚持保留，则放入折叠区并标注“同页面评分”。

#### 移动端头部修复（与弹框重排同批做）

- `.merrill-detail-header` 改纵向：标题、描述占满 100%，阶段标签另起一行；
- 标题 `white-space: nowrap` 或允许两行，禁止逐字竖排；
- 头部高度验收 ≤96px（现状 368px）；
- 进度四格改 2×2，日期用 `YYYY-MM-DD` 不再被挤成两行。

#### 改动清单与风险

| 文件 | 改动 | 风险 |
|---|---|---|
| [merrill-detail.js](../frontend/js/components/dialogs/merrill-detail.js) | 模板重排、删除重复评分区、历史轮次折叠、底部关闭栏 | 中：模板结构变动，需回归弹框打开/关闭与数据绑定 |
| [themes-features.css](../frontend/css/themes-features.css#L490-L566) | 弹框宽度/高度/内滚、两列网格、间距 32→16、移动端纵向头部 | 低：纯样式 |
| [view-part1.js](../frontend/js/components/strategies/view-part1.js#L243-L258) | 四卡结构 V1 | 低：仅模板 |
| [components.css](../frontend/css/components.css#L2224-L2254) | 四卡栅格与指标块样式 | 低 |
| [strategies-page.js](../frontend/js/components/strategies-page.js#L639-L654) | 仅 V2 需要：指标映射扩展为增长/通胀 | 中：仅前端展示映射 |

**不改**：`merrill.js` 取数逻辑、`/api/market/merrill-clock*` 接口、阶段判定与字段口径。

#### 验收标准（按 R6 落地实测修订）

1. 桌面弹框折叠态 body 高度 ≤1300px（实测 1222 / 1242），首屏可见「阶段判断 + 资产配置 + 策略建议」；
2. 滚动只发生在弹框 body，头部与底部关闭栏始终可见；
3. 移动端弹框 header 61px、内部阶段头 128px，标题单行（295px 宽）；弹框全屏且底部有固定关闭；
4. 四卡高度 104px、四卡等高，主信息区 529–537px、指标区 62–70px；移动端回退居中竖排；
5. 弹框内不再出现与页面重复的「多维度评分详情」；历史轮次与典型案例默认收起，可展开；
6. 全量非 e2e 测试通过，`audit_ui.py --check` 预算不超限。

---

### 8.3 实施结果（R6，2026-12-10）

| 指标 | 实施前 | 实施后 | 结论 |
|---|---:|---:|---|
| 四卡尺寸 | 649×129 | 649×104 | 高度降低 19% |
| 四卡主信息区 | 居中约 150px | 左对齐 529–537px | 布局由居中改为左文右指标 |
| 四卡指标区 | 与标签两端分散 | 右对齐 62–70px | label/value/“当前值”三段右对齐 |
| 卡片可达性 | `div` 无键盘支持 | `role=button` + `tabindex=0` + Enter/Space | 键盘可打开详情 |
| 弹框尺寸 | 1100×2602 / 3054 | 800×904（body 1222 / 1242 内滚） | 总高降低约 53–60% |
| 弹框滚动 | 整框超屏、滚外层遮罩 | 仅 body 内滚，头/尾固定 | 关闭按钮始终可见 |
| 弹框首屏 | 历史轮次占满 | 阶段判断 + 经济特征 + 资产配置 + 策略建议 | 核心结论前置 |
| 重复内容 | 多维度评分重复 | 已删除，页面保留 | 去重完成 |
| 历史/案例 | 全部平铺 | 折叠，默认收起 | 单区 46–66px |
| 移动端弹框头部 | 368px，标题 39px 竖排 | 61px + 内部阶段头 128px，标题 295px 单行 | P1 修复 |
| 打开弹框状态 | 继承上次滚动/展开 | 每次打开重置滚动与折叠 | 交互修复 |

实现要点：

- 四卡：`grid-template-columns: minmax(0,1fr) max-content`，主信息区与指标区显式指定 `grid-column`，避免自动放置把指标放到左侧；
- 弹框：`.el-dialog.merrill-detail-dialog`（类在 dialog 自身上，不能用后代选择器）、宽 800px（四档规范）、`max-height: calc(100vh - 96px)`、`body { overflow-y:auto }`、footer 固定；
- 经济特征由 5 张卡改为全宽 chips 行，节省约 240px；资产“预期收益”按档位文案（高/中高/中/低）展示；
- 历史轮次与典型案例合并为「更多历史与案例」折叠区，默认只显示最近一轮摘要；
- 打开弹框时 `watch(showMerrillDetail)` 重置折叠与 `scrollTop`，避免阶段间状态串台。

证据截图（已覆盖为 R6 版本）：

- [01-page-desktop.png](ui-audit/merrill-review/01-page-desktop.png)
- [02-page-mobile.png](ui-audit/merrill-review/02-page-mobile.png)
- [04-dialog-desktop-top.png](ui-audit/merrill-review/04-dialog-desktop-top.png)
- [05-dialog-desktop-expanded.png](ui-audit/merrill-review/05-dialog-desktop-expanded.png)
- [06-dialog-desktop-recovery.png](ui-audit/merrill-review/06-dialog-desktop-recovery.png)
- [07-dialog-mobile-top.png](ui-audit/merrill-review/07-dialog-mobile-top.png)
- [08-dialog-mobile-bottom.png](ui-audit/merrill-review/08-dialog-mobile-bottom.png)
