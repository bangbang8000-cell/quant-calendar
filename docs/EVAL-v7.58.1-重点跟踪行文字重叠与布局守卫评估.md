# v7.58.1 评估报告：重点跟踪行文字重叠（实时行情 × 评分）与全站布局重叠风险排查

| 项 | 内容 |
|---|---|
| 报告版本 | **v1.2（评估 + 拍板 + 实施/发版/部署回写）** |
| 日期 | 2026-12-29 |
| 状态 | 待实施（拍板已由大师授权：按学徒建议执行） |
| 基线 | `APP_VERSION = 7.58.0`，dev `master` = `9cd0b50f`（工作区干净）；gitlab / origin / synology `master` 均为 `9cd0b50f`；本地 ops 仓 `9cd0b50f` 干净；ubuntu 生产双端 health = 7.58.0 |
| 关联文档 | PRD / DEV-PLAN / TEST-PLAN v7.58.1；上一版 `EVAL-v7.58-行情持久显示与全站实时接入评估.md`（本例 `.rt-row-quote` 由 v7.58 FR-759-U10/U11 引入） |

## 1. 现场现象

- 位置：「智能评估 → 重点跟踪 → 当日多时点结果」行（中栏「档位分组列表」）。
- 现象：每行第二行「评分 77.4」被实时报价「4.96 +1.74%」压住，文字叠在一起无法辨认（大师截图：4.96 与 评/分/77.4 重叠；个别行还叠有信号标签）。
- 触发条件：v7.58.0 上线后，只要该行对应的实时报价（`rtRow(code)` 非空）到达即出现；无报价的行不显示 `.rt-row-quote`，所以不是所有行都叠。上线前（7.57.5）无此元素，不重叠。

## 2. 复现（真实 CSS + 模板同构 DOM，无替代品）

新增几何审计脚本 `tests/e2e/layout_overlap_audit.py`（Playwright headless chromium，加载真实 `frontend/lib/element-plus.css` + `frontend/css/app.css`；DOM 与 `focus-view.js` 模板逐类同构；对每个文字叶节点用 `Range.getClientRects()` 取实际绘制矩形两两求交，>1px×1px 记重叠；并检测文字越出所在行容器）。

**修复前（当前 v7.58.0 结构，`--legacy-dom`）输出**（`reports/v7.58.1/layout-before.json`，截图 `reports/v7.58.1/screens-before/`）：

```
[PASS] detector_sanity_legacy_focus overlaps=1 outOfBounds=0 overflow=1
        overlap: score x price  (20.2x16 px)
[FAIL] focus_detail_split overlaps=2 outOfBounds=0 overflow=2
        overlap: score x price  (20.2x16 px)  ×2 行
[FAIL] focus_detail_split_narrow overlaps=1 outOfBounds=0 overflow=1
        overlap: score x price  (20.2x16 px)
[FAIL] focus_wide overlaps=0 outOfBounds=0 overflow=2
        overflow: dir  scrollWidth-clientWidth=8
[FAIL] focus_mobile overlaps=1 outOfBounds=0 overflow=1
        overlap: score x price  (24x16 px)
[PASS] history_footer overlaps=0 outOfBounds=0 overflow=0
[PASS] watchlist_quote overlaps=0 outOfBounds=0 overflow=0
[PASS] stock_strip overlaps=0 outOfBounds=0 overflow=0
RESULT: FAIL focus_detail_split,focus_detail_split_narrow,focus_wide,focus_mobile
```

- 中栏双栏（`.detail-split`，420px 模拟 35% 中栏）实测：`评分 77.4` 与报价价格 `4.96` 重叠 20.2×16px（两行各一处），评分元素自身横向溢出 32px；移动 390px 下重叠 24×16px；宽屏 5 列时方向列 `dir` 横向溢出 8px（6 个子项挤 5 列）。与大师截图逐项吻合。
- `detector_sanity_legacy_focus` 用旧结构自证「检测器能检出这个已知 bug」，避免门禁失灵。

## 3. 根因

### 3.1 主因（P0）：把普通行内元素塞进了一个「子项经过显式网格定位」的 CSS Grid 行

1. `.focus-row` 是 5 列 grid：`frontend/css/layout.css:377-392` → `grid-template-columns: 28px minmax(0,1fr) auto auto auto`，子项按源码顺序自动落位：状态｜名称｜档位｜评分｜方向。
2. 中栏双栏模式把同一行改成 **3 列 2 行**，并逐个子项写死网格坐标：`layout.css:798-803`
   ```
   .detail-split .focus-row { grid-template-columns: 28px minmax(0, 1fr) auto; }
   .detail-split .focus-row-status  { grid-row: 1; grid-column: 1; }
   .detail-split .focus-row-name    { grid-row: 1; grid-column: 2; ... }
   .detail-split .focus-row-tier    { grid-row: 1; grid-column: 3; }
   .detail-split .focus-row-score   { grid-row: 2; grid-column: 2; text-align: left; }
   .detail-split .focus-row-dir     { grid-row: 2; grid-column: 3; }
   ```
   `≤768px` 窄屏同样处理：`frontend/css/responsive.css:427-438`。
3. v7.58（FR-759-U10）在 `focus-view.js:129-133` 把 `.rt-row-quote` 作为 `.focus-row` 的**直属子项**插在评分与方向之间（`focus-view.js` 模板 124-134 行）。**它没有拿到任何 `grid-row/grid-column`**。
4. CSS Grid 自动放置算法把未定位的 `.rt-row-quote` 放进第一个空闲格：第 2 行第 1 列（即 28px 宽的状态列；状态点只占第 1 行）。
5. 该元素自身 `display:inline-flex; white-space: nowrap`（`themes-market.css:1020`），且 grid item 默认 `min-width:auto` 不收缩 → 内容按文字宽度从 28px 轨道向右溢出绘制，正好压在右侧第 2 行第 2 列的 `评分 77.4`（第 2 列与第 1 列之间只有 12px gap）。
6. 宽屏（未包裹 `.detail-split`）时 5 列 grid 进来了 6 个子项 → 第 6 项（方向）落第 2 行第 1 列 / 或 `.rt-row-quote` 被挤到新行，行高错乱并溢出。

一句话：**v7.58 新增的报价块是按「普通 inline 流」写的，但它被放进了一个「子项必须显式占格」的 grid 行**；自动落位落在 28px 轨道 + nowrap 溢出 = 重叠。

### 3.2 放大因素

1. `themes-market.css:1020` `.rt-row-quote` 全局 `nowrap`、无 `max-width` / 无换行；该样式同时供评估历史使用（历史 footer 是 `flex-wrap: wrap`，`themes-market.css:1145-1152`，所以历史页没出事——只是运气好，父容器本身可换行）。
2. `.focus-row` 没有 `overflow` 约束；文字溢出直接可见。
3. 无任何「渲染几何」门禁：v7.58 的测试是 Node 逻辑消费端（27 例）+ 模板编译（checked=9）+ 组合公式对拍，**没有一条检查真实 CSS 下的盒模型重叠**（与 v7.58 遗留「真实浏览器 E2E 未跑」同源）。模板编译只能证明标识符接线正确，证明不了摆得下。

## 4. 全软件「类似问题」排查（综合结论）

### 4.1 排查方法

1. **结构性扫描**：对 `frontend/css/*.css`（排除生成物 `app.css`）全量 grep `grid-template-columns`、`grid-row`、`grid-column`，列出「对子项做显式网格定位」的容器（这类容器新增子项而不同步 CSS 必出自动落位事故）。
2. **v7.58 新增行内元素逐点核对**：`.rt-row-quote`（focus-view / history-record）、`.watchlist-quote` 新增的 `.quote-delay-tag/.quote-closed-tag/.rt-warn-tag`、`.rt-stock-strip`、`.rt-signal-bar`、`.portfolio-rt-hint`、`.quote-basis-hint` 的父容器 flex/grid 规则。
3. **真实 CSS 几何审计**：`layout_overlap_audit.py` 8 个场景（上面第 2 节，含旧结构负例）；历史/自选/详情场景均 PASS。

### 4.2 排查结论表

| # | 位置 | 容器机制 | 结论 | 处置 |
|---|---|---|---|---|
| 1 | 重点跟踪 `.focus-row` | grid，`.detail-split`/`≤768px` 下子项全部显式定位 | **P0 缺陷（本例）** | v7.58.1 修复（模板 + CSS） |
| 2 | 评估历史 `.history-footer` | flex + `flex-wrap: wrap`（`themes-market.css:1145`） | 无重叠（审计 PASS）；但 `.rt-row-quote` 自身 nowrap 仍是隐患 | 保留，纳入守则 |
| 3 | 自选 `.watchlist-quote` | `.detail-split` 下 `flex-basis:100%; flex-wrap: wrap`（`layout.css:921-925`）；全宽 flex 不换行但行宽充足 | 无重叠（审计 420px PASS） | 保留；建议加 `flex-wrap: wrap` 作为窄宽兜底（同一修复内做，低风险） |
| 4 | 个股详情 `.rt-stock-strip` | flex + `flex-wrap: wrap`（`themes-market.css:1002-1010`） | 无重叠（审计 320px PASS） | 无需改 |
| 5 | 自选信号聚合条 `.rt-signal-bar` | flex，无 `flex-wrap`（`themes-market.css:980`） | 当前文案短（「放量预警 2 · 涨速预警 1」）未溢出；多条信号/窄屏可溢出 | 补 `flex-wrap: wrap`（同一修复内做） |
| 6 | 组合卡片标题 `.portfolio-rt-hint`、详情口径提示 `.quote-basis-hint` | 行内 span，随文字换行 | 无重叠（纯 inline） | 无需改 |
| 7 | `.qc-stock-row`（策略页股票行） | grid 显式列（`components.css:692/844`），模板子项固定为 4 项 | 非本轮引入；模板为固定结构 | 登记入守则适用对象；不改 |
| 8 | `.merrill-stage-card`（美林四卡） | grid 显式区域（`components.css:2285-2350`） | 模板固定 4 子块 | 同上；不改 |
| 9 | `.qc-page-body`（页壳 12 列） | `grid-column: span 12` 只作用于直属区块 | 模板固定 | 同上；不改 |

> 结论：**实际发生重叠的只有重点跟踪行这一处**；同类风险点集中在「grid 显式定位容器新增子项」与「nowrap 文本无换行兜底」两类，已用静态守卫 + 几何审计双保险收口。

## 5. 修复方案（系统性、标本兼治）

### M1 止血：重点跟踪行结构 + CSS（P0）

- 模板（`frontend/js/components/focus-view.js`）：把「评分 + 实时报价」收进一个容器 `<span class="focus-row-metrics">…</span>`，使 `.focus-row` 的直属子项在**三种布局模式下都是固定 5 个**（状态｜名称｜档位｜指标组｜方向）。
- CSS（`frontend/css/layout.css`）：
  ```
  .focus-row-metrics{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:4px 8px;min-width:0}
  .detail-split .focus-row-metrics{grid-row:2;grid-column:2;justify-content:flex-start}
  ```
  （`≤768px` 同理，见 `responsive.css`；`var(--qc-space-1/2)` 均为 4px 网格。）
- 兜底：`.focus-row-metrics` 内 `flex-wrap: wrap`，信号标签等再多也换行增高、不叠字；`.focus-row` 行高由 grid 自动行高容纳。
- 顺带：`.rt-signal-bar` 补 `flex-wrap: wrap`；`.detail-split .watchlist-quote` 已有 wrap（保持）。

### M2 防再发：静态守卫 + 几何审计 + 规范（P0/P1）

1. **静态守卫测试** `tests/test_ui_layout_guard_v7581.py`：
   - 断言 `focus-view.js` 模板里 `.focus-row` 直属子项类名 ∈ 白名单 `{focus-row-status, focus-row-name, focus-row-tier, focus-row-metrics, focus-row-dir}`，且 `.rt-row-quote` 不出现在 `.focus-row` 直属层（必须位于 `.focus-row-metrics` 内）；
   - 断言 `.rt-row-quote` 全站只出现在白名单父容器（`focus-view.js` 的 `.focus-row-metrics`、`history-record.js` 的 `.history-footer`）；
   - 断言 CSS：`.focus-row-metrics` 规则含 `display:flex` + `flex-wrap` + `min-width:0`；`.detail-split .focus-row-metrics` 与 `responsive.css` 的 `.focus-row-metrics` 均有 `grid-row: 2; grid-column: 2;`；
   - 断言 `.detail-split .focus-row` 的每个直属子类都有显式 `grid-row/grid-column`（从 CSS 反查，新增子项不写定位即红）。
2. **浏览器几何审计** `tests/e2e/layout_overlap_audit.py`（本轮新增，可重复执行）：
   - 场景：legacy 自检（必须检出重叠）＋重点跟踪 4 形态（双栏 420/320、宽屏 1200、移动 390）＋评估历史＋自选＋详情实时条；
   - 判据：重叠 = 0、越界 = 0、单元素横向溢出 = 0；退出码 0/1。
   - 纳入本地验收命令与 CI 可选任务；v7.58.1 的验收以此脚本输出为证据。
3. **规范文档** `docs/UI-LAYOUT-GUARD.md`：写明规则（grid 显式行新增子项必须显式占格；行内信息块必须自带 `min-width:0` + 可换行兜底；改行内结构必须跑几何审计）；并在 `.workbuddy/skills/qc-release-workflow/references/gates.md` 补一条门禁（本地产物，不入库）。

### M3 工作量与风险

| 项 | 估算 | 风险 |
|---|---|---|
| M1 模板 + CSS + 重建 app.css/dist | 0.3 人日 | 低：只动一个行模板与 4 处 CSS；组件指纹黄金需重生成（focus-view） |
| M2 静态守卫 + 审计脚本 + 规范文档 | 0.5 人日 | 低：新增测试/脚本，不影响运行时 |
| 发版 7.58.1 + 三端 + 部署 + 文档回写 | 0.3 人日 | 低：patch 版，回滚锚点 7.58.0 |
| 合计 | **~1.1 人日** | |

## 6. 待拍板项 → **拍板结论（大师授权：按学徒建议执行，2026-12-29）**

| 编号 | 决策点 | 学徒建议 | 结论 |
|---|---|---|---|
| D1 | 版本号 | **v7.58.1**（patch，仅修布局与测试，不改数据/接口/功能语义） | 采用 v7.58.1 |
| D2 | 修复方式 | 模板将 `评分+报价` 收进 `.focus-row-metrics`；CSS 显式放置 + `flex-wrap` 兜底（不隐藏报价、不删评分） | 采用 |
| D3 | 范围 | 修重点跟踪 + `.rt-signal-bar` 换行兜底 + 自选 `.watchlist-quote` 兜底；**不**重排历史行/其它页视觉 | 采用 |
| D4 | 防再发 | 静态守卫测试 + Playwright 几何审计（含旧结构负例）+ `docs/UI-LAYOUT-GUARD.md` 规范 | 采用 |
| D5 | 后端/接口 | 无改动（纯前端 CSS/模板 + 测试 + 文档） | 采用 |
| D6 | 部署 | 发版后按流程部署 ubuntu 双端（ops/dev） | 采用 |

## 7. 遗留与说明

1. 几何审计为「真实 CSS + 模板同构 DOM」的组件级渲染，不等于登录态整页 E2E；部署后建议人工打开「重点跟踪」扫一眼（已写入 TEST-PLAN 遗留）。
2. v7.58.0 已记录的 WS 4401 握手问题（HTTP 403 而非 4401）仍为已登记遗留，不在本 patch 处理。
3. 其它显式 grid 区域（股票行/美林卡/页壳）本轮只登记不改，纳入守则约束。

---

## 8. 实施与验收回写（2026-12-29，v7.58.1）

### 8.1 交付范围

- **M1 止血**：`focus-view.js` 模板把评分 + 实时报价收进 `.focus-row-metrics`；`layout.css` 新增 `.focus-row-metrics`（flex + wrap + min-width:0）并改为双栏下 `grid-row:2;grid-column:2`；`responsive.css` 的 `≤768px` 同规则；`.rt-signal-bar`、`.watchlist-quote` 补 `flex-wrap: wrap` 兜底；`app.css` 重新生成、`dist` 重建。
- **M2 防再发**：新增 `tests/test_ui_layout_guard_v7581.py`（7 条静态守卫）、`tests/e2e/layout_overlap_audit.py`（Playwright 几何审计 8 场景，含 legacy 负例自证）、`docs/UI-LAYOUT-GUARD.md`（规则 A/B/C + 反例正例 + 审计用法）；技能 `references/gates.md` 补「布局几何门禁」条目（`.workbuddy/` 私有区，未入库）。
- **M3 版本**：v7.58.1（patch）。

### 8.2 被实测修正的假设（逐条）

| # | 原假设 | 实测事实 | 处理 |
|---|---|---|---|
| 1 | 初版审计脚本输出 `score × pct 35.6×16`、`outOfBounds=5` | 脚本两处缺陷：① 父容器 `.rt-row-quote` 与子节点同时打 `data-audit` → 报 `quote × price` 假重叠；② 越界检查按名称取首个匹配元素，把第二行元素的矩形算到第一行行框 → 假越界 | 修正检测器（仅文字叶节点、按节点归属判行）后重跑：修复前真实重叠为 `score × price 20.2×16`（420px）/ `24×16`（390px），宽屏为 `dir` 溢出 8px；**结论（重叠存在）不变，数值以 `layout-before.json` 为准** |
| 2 | 「只补 CSS 给 `.rt-row-quote` 一个 `grid-row:2;grid-column:2` 即可」 | 双栏/移动的第 2 行第 2 列已被 `.focus-row-score` 占用，直接放置会继续叠 | 改为模板收口：评分+报价合入 `.focus-row-metrics` 一个已占格单元，内部 flex + wrap（已实施） |
| 3 | 「改动只涉及 `focus-view.js` + 两处 CSS」 | 还需：重新生成 `css/app.css`（`build_css.py`，`test_v718_ui` 强校验）、重建 `dist`（bundle 更名 `index-Bd9P9Llq.js`）、重生成组件指纹黄金（FocusView `template_len` 8465→8711、`template_sha` 变化、新增类 `focus-row-metrics`） | 已全部完成并入库 |

### 8.3 验证证据（关键项）

| 项 | 结果 |
|---|---|
| 修复前几何审计（legacy DOM） | `focus_detail_split / _narrow / focus_wide / focus_mobile` 均 FAIL；`detector_sanity_legacy_focus` 检出 `score × price 20.2×16`（检测器有效） |
| 修复后几何审计 | **8 场景全 PASS**（`layout-after.json`：focus 4 场景 `overlaps=0 / outOfBounds=0 / perItemOverflow=0`；history/watchlist/stock_strip 保持 PASS） |
| 静态守卫 | `tests/test_ui_layout_guard_v7581.py` **7 passed**；故意删掉 `.detail-split .focus-row-metrics` 的 `grid-column: 2` → **2 failed**（守卫有效），还原后 7 passed（`reports/v7.58.1/guard-negative-mutation.txt`） |
| 定向回归 | 12 个相关文件 **255 passed**（含 `test_behavior_parity_630` 指纹重生成后的普通模式、`test_logic_factory_parity_630`、`test_frontend_consistency`、`test_v515x_focus_list`、`test_ui_spacing_r7`、`test_spacing_grid`、`test_v718_ui`、`test_bundle_budget_v534`、`test_portfolio`、`test_v66_watchlist_render`、`test_frontend_setup_wiring`） |
| 模板 / 构建 / 预算 | `check-templates.js` `checked=9 failed=0`；`npm run build` 成功（32.4s）；`report_bundle_size.py --gate` 全过（entry 862.4KB）；`test_bundle_budget_v534` 绿 |
| 全量回归 | **5664 passed, 5 skipped, 4 deselected, 4 xfailed, 1 xpassed, 1 failed**（1458.97s）；唯一失败 `tests/test_data_lineage.py::TestPrune::test_caps_entries`：Windows `os.replace` 对 gitignored 本地 `data/lineage.json` 报 `PermissionError [WinError 5]`（环境性文件锁，与本轮前端改动无关）；单文件复跑 **16 passed**（多次）→ 判为环境假红，已如实记录 |
| 产物 | `frontend/css/app.css` 已重建；`dist` 新 bundle `index-Bd9P9Llq.js`；指纹黄金仅 FocusView 预期变化 |

### 8.4 遗留

1. 几何审计是「真实 CSS + 模板同构 DOM」的组件级渲染，不是登录态整页 E2E；部署后建议人工打开「智能评估 → 重点跟踪」扫一眼（已写入 TEST-PLAN 遗留）。
2. v7.58.0 遗留的 WS 4401 握手（服务端 close 在 accept 之前 → HTTP 403）仍在，未在本 patch 处理。
3. 本地全量回归的 `test_data_lineage` 环境假红已登记，CI（Linux）全量为准。

---

## 9. 发版与生产部署记录（2026-12-29 19:43）

| 项 | 结果 |
|---|---|
| 提交链 | `5a6a8ded`（fix）→ `a54a2f15`（docs 回写）→ `78739567`（bump 7.58.0→7.58.1；annotated tag `v7.58.1` 对象 `291c06ed` → `78739567`） |
| GitLab master 流水线 | **pipeline 579 success**（14 job 全绿：bootstrap / security×4 / gate×8（含 gate:unit 全量）/ build:dist-sync） |
| GitLab tag 流水线 | **pipeline 580**：阻塞 job 全绿（gate:version / build:package / build:dist-sync / security×4 / gate×7 / bootstrap），`deploy:manual` 为手动阶段未触发（管线状态 `manual` 属预期） |
| GitHub Actions · CI | run **52510944771 success**（12m15s；11 个硬 job 全绿） |
| GitHub Actions · Docker Build & Publish | run **52510944883 success**：`build-and-push` **按设计跳过**（`.github/workflows/docker-publish.yml`：tag push 仅关键版本 patch==0 构建镜像；patch 版不产 GHCR 镜像），`prune-versions` 已执行。如需为 7.58.1 补镜像可 `workflow_dispatch` mode=build |
| 三端 git | gitlab / origin(GitHub) / synology：`master` = `78739567`、tag `v7.58.1` 一致；本地 ops 仓 ff 至 `78739567` |
| 制品 | `qc-update-7.58.1.tar.gz`，sha256 `f09fc4ac01706520e15d1e70bc0f3bde26a83370c0ed9c720ad6536e578ab261`，49,659,546 B，2006 文件（`git -c core.autocrlf=false archive`；`dist/index.html` entry=blob `078e7501…` OK） |
| 部署执行 | `server_upgrade.sh`：ops 7.58.0→7.58.1（备份 `pre-20261229-194236-ops`）、dev 7.58.0→7.58.1（备份 `pre-20261229-194300-dev`） |
| 部署校验 | `verify_deploy.py --version 7.58.1` **PASS**：双端 tracked **1906/1906** 文件逐字节一致（diff=0）；health `7.58.1 ok`、self_check `9/1/0`；manifest `78739567` / `v7.58.1` / `f09fc4ac0170`；首页注入 `v=7.58.1`、bundle `index-Bd9P9Llq.js`；重启后 ERROR/Traceback=0；双端 `.env` mtime 未变；`/tmp` 制品已清理；磁盘余 44G |
| 冒烟发现 | 无新增；v7.58.0 的 WS 4401 握手（HTTP 403）仍在遗留册 |

## 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v1.0 | 2026-12-29 | 初稿：根因定位（grid 自动落位 + nowrap 溢出）、修复前几何复现、全站排查、方案与拍板结论 |
| v1.1 | 2026-12-29 | 实施回写：§8 交付范围、被实测修正假设 3 条、验证证据、遗留 |
| v1.2 | 2026-12-29 | 追加 §9 发版与生产部署记录（提交链/CI 579·580/GitHub run/三端/双端 7.58.1 校验） |
