# 开发计划 — v7.37 界面体验收口（R4）

| 项 | 值 |
|---|---|
| 文档版本 | DEV-PLAN v1.0（2026-12-09） |
| 状态 | **待审批**（文档通过后才开工） |
| 上游 PRD | [PRD-v7.37-UI-R4.md](PRD-v7.37-UI-R4.md) |
| 调研报告 | [EVAL-UI-ROUND4.md](EVAL-UI-ROUND4.md) |
| 测试计划 | [TEST-PLAN-v7.37-UI-R4.md](TEST-PLAN-v7.37-UI-R4.md) |
| 基线 | R3 完成后的 ops 工作区（APP_VERSION 7.33.0，代码注释到 v7.36） |
| 目标 | 20 项 FR（8 P1 + 12 P2），不改业务逻辑与口径 |
| 截图基线 | `docs/ui-audit/r4-review/` |

---

## 0. 总原则

1. **先文档后编码**：PRD 与两计划审批通过才动手。
2. **按 Wave 提交**：每批独立可构建、可截图、可回退。
3. **只碰展示层**：唯一后端改动是 R4-08 的 THS 净额单位归一。
4. **不静默放宽预算**：R3 的 280KB / 2.0MB 仍是最终目标；R4 只登记临时上限并在 Wave 4 复核。
5. **每批必做**：构建 CSS → vite build → 受影响测试 → 截图复核。

---

## 1. 已定方案（D4 决策，待审批确认）

| 决策 | 方案 | 依据 |
|---|---|---|
| D4-01 复盘形态 | 单表合并：日期 / 赚钱效应 / 情绪 / 涨停数 / 数据源状态 / AI 解读 | 纯展示，信息不丢，页高 1450→≤900 |
| D4-02 长列表 | 客户端分页：研究记录 50/页、数据字典 100/页 | 不新增接口，保留筛选 |
| D4-03 AI 悬浮球 | ≥1024px 隐藏；<768px 保留；header AI 入口已有 | 一劳永逸，避免逐页排除 |
| D4-04 单位归一 | 后端 `sector_flow._fetch_ths_industry_flow` 净额 ×1e8 | 源头归一，避免前端按 source 猜测 |
| D4-05 不足半屏 | 补“最近更新/说明/引导”轻量区块，不造假数据 | 让页面“完整”而非“填满” |
| D4-06 字号 | 只改点名页面的数据文本到 12px，不动全局阶梯 | 避免全局回归 |
| D4-07 两栏 | `align-items:flex-start`，列表卡高度自适应 | 最小改动，可回退 |
| D4-08 空态 | 统一 `qc-state-panel`（图标 + 原因 + 行动） | 既有契约 |
| D4-09 标题 | 同页同名标题最多 2 层；Card 内标题降级为区块标题 | 消除 R4-20 重复 |
| D4-10 版本 | 注释标 `v7.37 (R4 / <模块>)`；APP_VERSION 不动 | 沿用 R1–R3 惯例 |

---

## 2. 分波实施

### Wave 0 — 基线与契约（不改业务）

| 任务 | 内容 | 产物 |
|---|---|---|
| W0-01 | 固化 39 页截图基线：拷贝 r4-review 为 `r4-baseline/`，index.json 保留 | `docs/ui-audit/r4-baseline/` |
| W0-02 | 截图脚本入库（登录、遍历页签、展开滚动容器、全页截图） | `scripts/capture_ui.py` |
| W0-03 | 新增契约测试：R4-01/02/03/04/05/07/08/14/18/19 | `tests/test_r4_ui_contract.py`、`tests/test_r4_layout.py` |
| W0-04 | 新增后端单位测试：THS 净额归一 | `tests/test_sector_flow_units.py` |
| W0-05 | 记录 R4 预算到预算文件：app.css ≤343KB、首屏 ≤2.35MB、短线 DOM ≤1200 | `scripts/ci/ui-budget.json` |

> W0 只加测试与脚本，不改页面；契约测试先红后绿。

### Wave 1 — P1 可见缺陷（R4-01 ~ R4-08）

| 任务 | 需求 | 改动点 | 验证 |
|---|---|---|---|
| W1-01 | R4-01 新鲜度裁切 | `system/view-part1.js`（数据源卡）+ `components.css` 表格容器 | 7 行全部可见；容器不溢出 |
| W1-02 | R4-02 执行历史骨架 | `system/view-part2*.js`（执行历史）+ `system-page.js` loading 收口 | 15s 后骨架 0；空态可见 |
| W1-03 | R4-03 失败明细 | `system/view-part2*.js`（AI 事实校验） | 明细行数 = 计数；空态有行动 |
| W1-04 | R4-04 美林断行 | `strategies/view-part1.js` + `themes-pages.css` | 1600/1280 宽度不换行、不截断 |
| W1-05 | R4-05 评估历史标题 | `ai/view-part1.js` + `components.css` | 标题单行；chips 换行 |
| W1-06 | R4-06 复盘去重 | `shortterm/view-part1.js` + `research/logic-market-review.js` | 日期只出现一次；页高 ≤900 |
| W1-07 | R4-07 悬浮球 | `index.html` + `themes-pages.css` | 1600 隐藏、390 保留 |
| W1-08 | R4-08 板块资金 | `backend/shortterm/sector_flow.py` + `shortterm/view-part2.js` + `shortterm-page.js` | 单位/量级/`-0`/占比四项通过 |

### Wave 2 — 布局与留白（R4-09 ~ R4-13、R4-15、R4-16、R4-20）

| 任务 | 需求 | 改动点 | 验证 |
|---|---|---|---|
| W2-01 | R4-09 左卡拉齐 | 六页两栏容器 + `components.css` | 左卡底部空白 ≤24px |
| W2-02 | R4-10 不足半屏 | 7 页补轻量区块（最近更新/说明/引导） | 内容 ≥60% 或区块可解释 |
| W2-03 | R4-11 设置表单 | `system/view-part1b.js` + 设置页布局类 | 双列/最大宽度；单字段不全宽 |
| W2-04 | R4-12 主题色 | 设置页主题色区 + `components.css` | 7 色块同尺寸；切换生效 |
| W2-05 | R4-13 用户行 | `system/view-part2b.js` | 3 行结构一致；当前账号无删除 |
| W2-06 | R4-15 系统状态 | `system/view-part1.js` | 空态合并；页高 ≤1100；指标无空洞 |
| W2-07 | R4-16 任务队列 | `system/view-part1.js` | 16 卡 → 1 汇总表 + 展开 |
| W2-08 | R4-20 标题/母本表单 | 研究/策略/短线相关模板 + 卡片标题类 | 同页标题 ≤2 层；表单左对齐 |

### Wave 3 — 长列表、文本与空态（R4-14、R4-17 ~ R4-19）

| 任务 | 需求 | 改动点 | 验证 |
|---|---|---|---|
| W3-01 | R4-14 分页 | `research/view-part2.js`（研究记录）+ `system/view-part2.js`（数据字典） | 50/100 每页；sticky 表头；翻页回顶 |
| W3-02 | R4-17 字号 | 短线/研究指定页样式类 | 计算字号 ≥12px；无横向溢出 |
| W3-03 | R4-18 空态 | 组合持仓、通知中心、策略市场 | 图标+说明+行动三件套 |
| W3-04 | R4-19 用量空态 | `system/view-part1.js`（用量） | 空数据文案+行动；页面热度中文名 |

### Wave 4 — 回归与验收（不改功能）

| 任务 | 内容 |
|---|---|
| W4-01 | 39 页重新截图（同协议），生成 `r4-after/` 与 index |
| W4-02 | 逐页对照 EVAL 的 20 项，标记通过/未通过 |
| W4-03 | 全量非 e2e 测试 + 行为指纹重生成（如模板结构变化） |
| W4-04 | 构建 CSS + vite build，本地 8000 启动供人工核对 |
| W4-05 | 输出 ACCEPTANCE-v7.37.md（通过项/遗留项/性能数字） |

---

## 3. 文件触达清单

| 层 | 文件 |
|---|---|
| 模板 | `frontend/js/components/system/view-part1.js`、`view-part2.js`、`view-part2b.js`、`strategies/view-part1.js`、`ai/view-part1.js`、`ai/view-part2.js`、`shortterm/view-part1.js`、`shortterm/view-part2.js`、`research/view-part2.js` |
| 逻辑 | `frontend/js/components/system-page.js`、`shortterm-page.js`、`research/logic-market-review.js` |
| 全局 | `frontend/index.html`、`frontend/css/themes-pages.css`、`frontend/css/components.css` |
| 构建 | `frontend/css/app.css`（由 `scripts/build_css.py` 生成，不手改） |
| 后端 | `backend/shortterm/sector_flow.py`（仅单位归一） |
| 测试 | `tests/test_r4_ui_contract.py`、`tests/test_r4_layout.py`、`tests/test_sector_flow_units.py`、`tests/e2e/visual_regression.py` |
| 脚本 | `scripts/capture_ui.py`、`scripts/ci/ui-budget.json` |

---

## 4. 回归门禁

### 4.1 每批必跑

```bash
# 构建（CSS 必须先于 vite）
cd frontend && python3 scripts/build_css.py
PATH=/tmp/node-v22.14.0-linux-x64/bin:$PATH node node_modules/vite/bin/vite.js build

# 受影响测试
cd /home/evergreen/QuantCalendar/quant-calendar-ops
PATH=/tmp/node-v22.14.0-linux-x64/bin:$PATH PYTHONPATH=/tmp/testlibs \
  /home/evergreen/QuantCalendar/.venv-ops/bin/python -m pytest -q -m "not e2e"
```

### 4.2 结构变更后

```bash
QC_PARITY_REGEN=1 pytest tests/test_behavior_parity_630.py
python scripts/audit_ui.py --check
python frontend/scripts/gen_el_registry.py --check
```

### 4.3 截图复核

- 每批只截受影响页面；Wave 4 全量 39 页。
- 必须使用“展开内部滚动容器”的协议，否则会漏掉裁切/长表。

---

## 5. 预算与性能

| 指标 | R3 实测 | R4 临时上限 | 最终目标 |
|---|---:|---:|---:|
| app.css | 337KB | ≤343KB | 280KB（R5） |
| 首屏解码 | 2.28MB | ≤2.35MB | 2.0MB（R5） |
| 短线 DOM | 1128 | ≤1200 | ≤1500 |
| `!important` | 未降 | 零新增 | 继续下降 |

> R4 的临时上限只防“本轮把债务做大”，**不替代** 280KB/2.0MB 目标，也不修改对应 xfail 的语义。

---

## 6. 风险与回退

| 风险 | 缓解 |
|---|---|
| 分页改动影响既有 DOM 契约测试 | 保留原数据数组，只切片渲染；同步更新契约 |
| `nowrap` 导致窄屏溢出 | 头部改两行布局；1280px 必测 |
| 两栏 `flex-start` 后图表尺寸变化 | 复用现有 resize 监听；改后手动验证 K 线/雷达 |
| THS 单位归一被误认为口径变更 | PRD 明确“字段与口径不变，仅单位归一”；加单测对比东财量级 |
| 补内容区块被理解为“造数据” | 只展示已有元信息（最近更新时间/说明/入口），不虚构指标 |

回退：按 Wave 独立提交；CSS 保留旧类名；后端只改一个归一函数，可单独回滚。

---

## 7. 完成定义（DoD）

- 20 项 FR 全部有验收证据（截图或 DOM 断言）。
- 8 项 P1 全绿；P2 未完成项必须经用户确认后登记，不得静默跳过。
- 39 页复核无新增“裁切/永久骨架/明细缺失/标题断行”。
- 全量非 e2e 通过；构建成功；本地 8000 可登录。
- 版本号与 CHANGELOG 按发布节奏处理（本轮不中途 bump APP_VERSION）。
