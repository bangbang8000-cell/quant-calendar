# 评估：指标卡栅格「同行不等高」（7.31.4）

> 需求来源：用户 2026-12-08 报障 ——「策略概览 → 概览」里「93 当前在池股票 ↑48」这一格排版出错，
> 高度与其他三格不一致；要求一并评估修复同类、潜在、周边问题。
> 性质：纯前端版式缺陷，**不动数据口径、不动 API**。

---

## 1. 现象与实测（证据）

登录后进入 `#strategies`，量 `.dashboard-grid` 四个 `.qc-stat` 的 `getBoundingClientRect().height`：

| 卡片 | 修复前高度 | 修复后高度 |
|---|---|---|
| 交易日总数 | 79px | 80px |
| 覆盖股票数 | 79px | 80px |
| 选股策略数 | 79px | 80px |
| **当前在池股票（带 ↑48）** | **104px** | 80px |

- 差值 **25px**，正好是「一行角标」的高度。
- 修复前 `.dashboard-grid` 的 `align-items` 实测为 `start`（不是 `stretch`），所以**没有任何机制**会把同排卡片拉齐。
- 采集脚本：`tests/e2e/stat_row_gate.py`（本轮新增），修复前输出 `FAIL strategies .dashboard-grid h=[79,79,79,79→104]`，修复后 `OK h=[80,80,80,80]`。

---

## 2. 根因（三层，缺一层都复发）

| 层 | 事实 | 后果 |
|---|---|---|
| **模板层** | `strategies/view-part1.js` 把趋势胶囊塞进 StatCard 的**默认插槽** | 插槽是 `.qc-stat__content` 这个 flex column 的**新一行** |
| **组件层** | `StatCard.vue` 的渲染顺序是 `value → delta → label → slot`，全部纵向堆叠 | 带角标 = 三行，不带 = 两行 → 高度天然不同 |
| **栅格层** | `.dashboard-grid` / `.qc-stat-row` 在 v7.29.1 被统一设成 `align-items: start`（本意是"短卡片别被最高兄弟拉伸"） | 指标卡行也吃到了这条规则 → 行内不等高无人兜底 |

**关键判断**：v7.29.1 那条规则对「混合内容卡片栅格」（行情/实验室/复盘）是对的，
但对**只装指标卡的栅格**（`.dashboard-grid` / `.qc-stat-row`）是反需求 —— 指标卡是同类元素，行内必须等高。

---

## 3. 影响面盘点（全站 23 处带插槽的 StatCard）

| 类别 | 处数 | 说明 | 处置 |
|---|---|---|---|
| 内联角标（趋势胶囊 / 状态点 / 状态图标） | 4 | 本应和数值同一行 | **改为 `#meta` 具名插槽**（本轮） |
| 旧手写体（插槽内 `.stat-value` + `.stat-label`） | 5 | 排版未走契约，字号比兄弟卡小一档 | 执行看板 2 处改 `.qc-stat__value/__label`（本轮）；其余为整组同构，暂留 |
| 副行说明（`.stat-sub`） | 9 | 确实需要第二行文字（如「下次自动更新 19:59」） | 保留，靠**栅格拉伸**保证行内等高 |
| 其它（`el-input` / tooltip / 免责声明） | 5 | 表单型、说明型卡片，本就多行 | 不动 |

**同类缺陷（同批修掉）**：

1. **执行看板**（`#ops/execution`）「执行结果」四卡：卡 1 多一行 `.stat-sub`、卡 2 多一行 `.stat-icon`、卡 4 用旧 `.stat-value` 体 —— 三处不等高 + 字号不一致。修复后四卡均 92px。
2. **策略研究**「当前策略」卡：把 34px 的 `.stat-icon` 方框塞进插槽，同排卡片被整体撑高 34px，状态点却看着像块色块。改为 `#meta` 内联小圆点。

---

## 4. 周边问题：趋势胶囊的涨跌色是反的

| 位置 | 修复前 | 修复后 |
|---|---|---|
| `.stat-trend.up` | `--success-text` = 绿 `rgb(21,128,61)` | `--market-up-text` = 红 `rgb(198,40,40)` |
| `.stat-trend.down` | `--danger-text` = 红 | `--market-down-text` = 绿 |

同一页「今日一屏 → 池变动」用的是 `.today-pool-val.up { color: var(--market-up-text) }`（红），
两处对**同一个指标**给了两种颜色。按中国市场口径（涨=红）统一到 `--market-*`，
底色用 `color-mix(in srgb, var(--market-up-text) 12%, transparent)` 由同一色值派生，深色主题自动跟随
（实测 `dark-pro` 下 `rgb(255,128,128)`，即 `--market-up-text` 的暗色档）。

---

## 5. 修复方案

1. **组件层（治本）** `StatCard.vue`：新增 `.qc-stat__main` 行，把 `value` / `delta` / `#meta` 插槽放在同一行；
   默认插槽仍追加在标签之后，供确实需要整行内容的场景使用。
   → 「带角标」不再改变行数，天然等高。
2. **栅格层（兜底）** `.dashboard-grid` / `.qc-stat-row` 改 `align-items: stretch`，并加 `.qc-stat { height: 100% }`；
   同时把这两个容器从 v7.29.1 的 `align-items: start` 名单里移出（混合内容栅格保持 `start` 不变）。
   → 即使将来有人往插槽里塞第二行，同行也不会高低不齐。
3. **模板层** 4 处内联角标改用 `#meta`；执行看板 2 处旧 `.stat-value/.stat-label` 归一为契约类。
4. **闸门** 新增 `tests/e2e/stat_row_gate.py`：登录后遍历 `.dashboard-grid / .qc-stat-row / .stats-grid / .qc-kpi-grid`，
   按 top 分行断言「同行高度差 ≤ 1px」，并顺带断言标签未被 ellipsis 截断、内容不溢出卡片边界。

---

## 6. 验收判据（可判定）

| # | 判据 | 证据 |
|---|---|---|
| A1 | 策略概览四卡高度差 ≤ 1px | `stat_row_gate.py` → `h=[80,80,80,80]` |
| A2 | 执行看板「执行结果」四卡高度差 ≤ 1px | 实测 `h=[92,92,92,92]` |
| A3 | 1440 / 1024 / 390 三个视口无溢出、无截断 | 实测 `overflow=[0,0,0,0]`，`labelTruncated=[false×4]` |
| A4 | ↑48 胶囊与「93」同一行且完整落在卡片内 | 实测 `inCard=true`，宽 46px |
| A5 | 涨=红、跌=绿 | 实测 `rgb(198,40,40)`；深色 `rgb(255,128,128)` |
| A6 | 模板静态校验 39 个模板 0 错 | `validate_templates_731.js` → PASS |
| A7 | 组件契约 7/6、手写 stat-card 0 | `audit_component_contract_731.py` → PASS |

---

## 7. 遗留与说明

- **视觉基线**：`tests/e2e/screenshots/baseline/` 里策略概览那张会与本次改动产生 diff。
  该检查在 CI 是 `--report` 非阻塞（`continue-on-error: true`），故本轮未重建基线；
  下次统一 `--capture` 时一并刷新，避免只刷一张导致基线版本混乱。
- **旧手写体 3 处**（分层回测 `v-for`、综合评分卡、评分维度卡）仍用 `.stat-value/.stat-label`：
  它们是整组同构，组内不存在高低差，属于「契约未覆盖」而非「版式错误」，登记到 7.32.0 一并归一。
- 本轮**未改版本号、未打 tag**：属补丁级修复，等发布指令。
