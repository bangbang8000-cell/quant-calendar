# 测试计划 — v7.37 界面体验收口（R4）

| 项 | 值 |
|---|---|
| 文档版本 | TEST-PLAN v1.0（2026-12-09） |
| 状态 | **待执行**（开发计划审批后随 Wave 执行） |
| 上游 PRD | [PRD-v7.37-UI-R4.md](PRD-v7.37-UI-R4.md) |
| 开发计划 | [DEV-PLAN-v7.37-UI-R4.md](DEV-PLAN-v7.37-UI-R4.md) |
| 调研报告 | [EVAL-UI-ROUND4.md](EVAL-UI-ROUND4.md) |
| 基线 | R3 完成后的 ops 工作区；目标 v7.37（R4） |

---

## 1. 测试分层

| 层 | 内容 | 工具 | 阻断 |
|---|---|---|---|
| L0 静态门禁 | 令牌/裸 hex 零新增、模板编译、CSS 注册表一致、组件指纹、版本治理 | pytest + `scripts/audit_ui.py --check` + `build_css.py --check` + `gen_el_registry.py --check` + `check-templates.js` | 是 |
| L1 单元/契约 | 板块资金单位归一、`fmtAmount` 负零、分页切片、页面名映射 | pytest | 是 |
| L2 结构/DOM | 标题不换行、表格不裁切、骨架收口、明细行、悬浮球显隐、字号 | pytest + Playwright DOM | 是 |
| L3 端到端 | 登录 → 7 页 → 分页/筛选 → 设置保存 → 用户删除确认 | Playwright | 是 |
| L4 视觉/性能 | 39 页全页截图（含滚动展开）、关键页明暗/移动、预算 | Playwright + 截图 + PerformanceResource | 是（超预算阻断发布） |

---

## 2. 环境与数据

- 服务：`http://127.0.0.1:8000/`，`admin/admin`；测试前备份 `data/`。
- 视口：桌面 1600×1000（主）；窄桌面 1280×900（断行回归）；移动 390×844（悬浮球/密度）。
- 主题：浅色 + 深色各跑一遍核心页面。
- 构建：L3/L4 前必须 `build_css.py` + `vite build`，禁止测旧产物。
- 数据：使用现有演示库；空态通过筛选/接口 mock 构造，不写生产数据。
- 截图：必须执行“展开内部滚动容器”协议（见 §6）。

---

## 3. 用例

### 3.1 Wave 1 — P1 缺陷

| ID | 用例 | 预期 |
|---|---|---|
| R4-01-a | 数据源 → 数据新鲜度，7 行数据 | 最后一行完整可见；容器 `scrollHeight <= clientHeight + 1` |
| R4-01-b | 1280px 窄桌面 | 无横向裁切、无行被切半 |
| R4-02-a | 执行看板 → 执行历史（空结果） | 15s 后骨架节点 = 0；出现空态 + 刷新 |
| R4-02-b | 有执行记录 | 骨架 0；表格渲染行数 > 0 |
| R4-03-a | AI 事实校验，有失败 | 明细表行数 = 计数（如 22） |
| R4-03-b | 无失败 | 空态文案 + 「立即抽查」可用 |
| R4-04-a | 美林时钟，1600px | 「美林时钟·经济周期」「过热期」「流动性」均单行；右侧按钮不截断 |
| R4-04-b | 美林时钟，1280px | 无溢出；提示语不压住徽标 |
| R4-05-a | 评估历史，右栏详情 | 「AI 智能评估」单行；chips 可换行 |
| R4-06-a | 每日复盘 | 日期在页面只出现一次；信息项（赚钱效应/情绪/涨停/数据源/AI 解读）齐全 |
| R4-06-b | 每日复盘页高 | ≤900px（原 1450px） |
| R4-07-a | 1600px / 1024px | `.ai-fab` 不存在或 `display:none` |
| R4-07-b | 390px | `.ai-fab` 可见且不遮挡底栏 |
| R4-08-a | 板块资金（THS 兜底） | 净流入带单位、量级与东财一致（如同一板块同量级） |
| R4-08-b | 板块资金（东财） | 数值不因归一被二次放大 |
| R4-08-c | 0 值/占比空 | 显示 `0` 与 `—`，不出现 `-0` |

### 3.2 Wave 2 — 布局与留白

| ID | 用例 | 预期 |
|---|---|---|
| R4-09-a | 大盘行情/重点跟踪/我的自选/评估历史/共识榜/日历 | 左卡高度 = 内容高度；底部空白 ≤24px |
| R4-09-b | 右栏切换股票/日期 | 左卡不被拉伸；滚动正常 |
| R4-10-a | 7 个不足半屏页面 | 内容 ≥视口 60%，或存在“最近更新/说明/引导”区块且文案真实 |
| R4-10-b | 1280px | 补的区块不造成横向滚动 |
| R4-11-a | 平台设置 系统配置/AI 服务 | 表单双列或最大宽度；单字段卡不占满整卡 |
| R4-12-a | 主题色 | 7 色块同尺寸；选中环一致；切换即时生效 |
| R4-13-a | 用户与权限 | 3 行结构一致；admin 显示「当前账号」且无删除；有状态开关位 |
| R4-13-b | 删除其他用户 | 二次确认；取消不删除 |
| R4-15-a | 系统状态 | 3 段空态合并；页高 ≤1100px；7 张指标卡无空洞 |
| R4-16-a | 调度任务 | 16 条同名任务合并为 1 行汇总；展开可见明细；重试可用 |
| R4-20-a | 研究/策略/短线 | 同页同名标题 ≤2 层 |
| R4-20-b | 策略工作台 母本策略 | 表单左对齐；卡片高度 ≤内容+32px |
| R4-20-c | 研究概览 回测对比 | 空值 `—`；列宽合理、无大片空白 |

### 3.3 Wave 3 — 长列表、文本、空态

| ID | 用例 | 预期 |
|---|---|---|
| R4-14-a | 研究记录 | 50/页；页码/总数正确；翻页保留筛选；回顶 |
| R4-14-b | 数据字典 | 100/页；表头 sticky；横向不溢出 |
| R4-14-c | 末页 | 行数 = 余数；无空白页 |
| R4-17-a | 短线概览/涨停/板块/研究记录 | 数据文本计算字号 ≥12px |
| R4-17-b | 1600px | 表格无横向溢出；必要时容器可横滚 |
| R4-18-a | 组合收益曲线/通知中心/策略市场 | 空态含图标+标题+说明+行动 |
| R4-18-b | 点击空态行动 | 跳转/刷新符合文案 |
| R4-19-a | 用量统计 无数据 | 趋势区显示“暂无调用数据”+行动，不留空坐标轴 |
| R4-19-b | 页面热度 | 中文页面名（短线复盘/量化日历…），无英文 id |

### 3.4 横切回归

| ID | 用例 | 预期 |
|---|---|---|
| X-01 | 登录 → 7 一级菜单 → 全部页签 | 无控制台 error；无空白页 |
| X-02 | 浅色/深色切换 | 新增区块、空态、分页在暗色对比度达标 |
| X-03 | 39 页全页截图 | 无“裁切/永久骨架/明细缺失/标题断行” |
| X-04 | 平台设置保存 | 保存成功、刷新后值保留 |
| X-05 | 移动端 390px | 无横向滚动；悬浮球不遮挡底栏 |
| X-06 | 版本/页面标题 | ABOUT 版本 7.33.0 与 APP_VERSION 一致（本轮不 bump） |

---

## 4. 自动化落点

| 文件 | 覆盖 |
|---|---|
| `tests/test_r4_ui_contract.py` | R4-01/02/03/04/05/07/14/18/19 的模板与 DOM 契约 |
| `tests/test_sector_flow_units.py` | R4-08 单位归一、负零、占比空值 |
| `tests/test_r4_layout.py` | R4-09/10/15/16/20 的布局类、页签合并、汇总表结构 |
| `tests/e2e/visual_regression.py` | 39 页截图清单与关键页明暗/移动 |
| `tests/test_behavior_parity_630.py` | 模板结构变化后的行为指纹（需 `QC_PARITY_REGEN=1` 重建） |

---

## 5. 性能与预算

| 指标 | R4 上限 | 说明 |
|---|---:|---|
| app.css | ≤343KB | R3 337KB；超出即失败，不静默放宽 |
| 首屏解码 | ≤2.35MB | R3 2.28MB |
| 短线 DOM | ≤1200 | R3 1128 |
| 控制台 error | 0 | 新增 error 即阻断 |

> 280KB / 2.0MB 仍是后续目标；本表只做 R4 回归护栏。

---

## 6. 截图复核协议

1. 登录页截 1 张。
2. 遍历侧边栏 7 个一级入口，读取全部 `.qc-top-tab`，逐个点击。
3. 每页等待 1.5–2.5s，执行滚动容器展开（`overflow-y:auto/scroll` 且 `scrollHeight > clientHeight`）。
4. `full_page=True` 截图，记录高度。
5. 涉及 canvas 的页面（K 线/雷达）**以 DOM canvas 尺寸为准**，不因全页截图空白判失败。
6. 输出 `docs/ui-audit/r4-after/` 与 `index.json`。

---

## 7. 出口标准

- 8 项 P1 全部通过（100%）。
- P2 12 项全部通过；未通过项必须有用户确认的延期记录。
- L2 DOM 用例全绿；L3 主流程全绿；L0/L1 全绿。
- 39 页复核无新增 P1；截图与基线对照结论写入 `ACCEPTANCE-v7.37.md`。
- app.css / 首屏 / DOM 三项不超 R4 上限。
- `vite build` 成功，本地 8000 可登录并走查。

---

## 8. 执行命令

```bash
# 构建
cd frontend && python3 scripts/build_css.py
PATH=/tmp/node-v22.14.0-linux-x64/bin:$PATH node node_modules/vite/bin/vite.js build

# 非 e2e 全量
cd /home/evergreen/QuantCalendar/quant-calendar-ops
PATH=/tmp/node-v22.14.0-linux-x64/bin:$PATH PYTHONPATH=/tmp/testlibs \
  /home/evergreen/QuantCalendar/.venv-ops/bin/python -m pytest -q -m "not e2e"

# R4 专项
PATH=/tmp/node-v22.14.0-linux-x64/bin:$PATH PYTHONPATH=/tmp/testlibs \
  /home/evergreen/QuantCalendar/.venv-ops/bin/python -m pytest -q \
  tests/test_r4_ui_contract.py tests/test_sector_flow_units.py tests/test_r4_layout.py

# 结构变化后
QC_PARITY_REGEN=1 pytest tests/test_behavior_parity_630.py
```
