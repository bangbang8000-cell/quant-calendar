# 开发计划 7.31.0：可信度重建 · 视觉体系落地 · 研究工作台重构

> 依据：`PRD-7.31.0-可信度视觉与研究工作台.md`、`docs/EVAL-2026-12-07-VISUAL-RESEARCH.md`
> 基线：`APP_VERSION = 7.30.2`；开发期保持 `7.30.2`，发布前统一升至 `7.31.0`（待大师拍板）
> 分支建议：`feat/7.31-credibility-visual`（从 `master` 切出）
> 并行策略：**A（可信度）/ B（视觉）/ C（工作台）三线并行**；唯一硬依赖为 `FR-C3 → FR-A1/A6/A11`

---

## 1. 范围与原则

| 项 | 约定 |
|---|---|
| 本期交付 | A 线 11 条 FR（计算口径）、B 线 8 条 FR（视觉体系）、C 线 6 条 FR（研究工作台），共 23 条 |
| 本期不做 | 数据源分层调整、鉴权/RBAC 改造、新策略或新因子品类、历史回测原地覆盖 |
| 核心原则 | **先写门禁（红）→ 改码（绿）→ 留证据**；每条 FR 有独立开关与回滚路径 |
| 口径红线 | 同一指标只允许一个计算实现；旧口径结果标 `legacy`，新口径另存，禁止静默改数 |
| 版本 | 代码 `APP_VERSION` 开发期不动；7.31.0 由大师拍板后走 bump 脚本 |

---

## 2. 架构改造总览

### 2.1 A 线：计算口径单一化

```text
【现状】
backtest.run_backtest ─┬─ 假敏感性(base×(1+pct))
                       ├─ ExecutionConfig(cost_model 被忽略)
                       ├─ benchmark(金额反推/位置对齐/累计当年化)
                       └─ compute_period_metrics(total/n 当均值)

【目标】
run_backtest
  ├─ sensitivity.evaluate(pct) → 完整重跑 → variants（真实值）
  ├─ CostModel（唯一实例）→ 事件引擎 / 向量引擎 / 归因 / 报告
  ├─ BenchmarkV2（日期 join + 净值归一 + 复利年化）
  └─ MetricsV2（算术均值 + Sortino + 逐笔盈亏比 + ∑|Δw| 换手）
       ↓
  BacktestResult{engine_version, caliber_version, cost_model_version,
                 recalibration_required, warnings}
       ↓
  backtest_history（legacy / v7.31 双轨并存）
```

### 2.2 B 线：设计系统 2.0 从基础层推到页面层

```text
tokens.css（L1 原始值）
   ↓ 双轨
themes.css + themes.js → research-dark / research-light（L2 语义）
   ↓
--qc-role-*（L3 排版角色）+ --qc-card-* / --qc-row-height（密度）
   ↓
components.css 契约层（L4：7 个组件）
   ↓
PageShell + 密度档（L5）→ 12 个核心页面（L6，无页面级特例）
   ↓
echarts-theme.js（唯一图表配置源）
```

### 2.3 C 线：研究域 IA 收敛

```text
7 成员 → 6 成员
  量化研究 → 4 页签（策略运行 / 因子研究 / 个股评分 / 参数扫描）
  策略管理 + 策略回测 → 策略工作台（管理 | 回测）
  研究记录 ← 唯一记录入口（backtest-history 深链重定向）
  形态匹配 / 策略市场 → 引导 + 结论句 / 官方种子
```

---

## 3. WBS 任务分解

### Stage 0：基线与保护（P0）

| WBS | 任务 | 文件 | 验收 |
|---|---|---|---|
| WBS-0.1 | 锁定 7.30.2 基线：备份回测历史、截图、导航配置 | `data/backups/7.30.2-final/`、`assets/screenshots/baseline/` | 备份可读、日期完整 |
| WBS-0.2 | 记录 23 条 FR 的"旧值"快照（收益/IR/IC/换手/截图） | `reports/baseline-7.30.2.json` | 每条 FR 有对应旧值 |
| WBS-0.3 | 建立三线开关（`qc_caliber_v2`/`qc_theme_dark`/`qc_research_ia_v2`） | `backend/config.py`、`frontend/js/preferences.js` | 开关可独立关闭并回退 |
| WBS-0.4 | 新增门禁骨架（A/B/C 各一）并接 CI | `scripts/ci/gate-caliber-731.sh` 等 | 当前状态下能列出违规点 |

### Stage 1：A 线 — 计算口径致命项（FR-A1~A5，P0）

| WBS | 对应 FR | 任务 | 文件 | 验收 |
|---|---|---|---|---|
| WBS-1.1 | FR-A1 | 参数敏感性改可注入 evaluate 真重跑 + legacy 标记 | `backend/backtest.py:254-277` | `spread_ratio` 不再恒 0.4 |
| WBS-1.2 | FR-A2 | 分层回测改"每期等权→期序列复利"+ Spearman 单调性 | `backend/strategy_sdk/factor_engine.py:181-210` | 合成样例手算一致 |
| WBS-1.3 | FR-A3 | 多窗口收益统一 `shift(-N)`，删除 `×w` 近似 | `backend/factor_ic.py:584-621` | 源码无 `fr[wkey] = ... * w` |
| WBS-1.4 | FR-A4 | 基准层：净值归一 / 日期 join / 复利年化 / `benchmark_v2` | `backend/benchmark.py:41-118`、`backend/walkforward.py:122-142` | 首项收益 ≠ 999999 |
| WBS-1.5 | FR-A5 | 撮合 PIT 字段：停牌/ST/停板用未复权价；缺失给 warnings | `backend/backtest_execution.py:410-452` | 构造停牌/ST bar 生效 |

### Stage 2：A 线 — 绩效/IC/版本（FR-A6~A11，P0/P1）

| WBS | 对应 FR | 任务 | 文件 | 验收 |
|---|---|---|---|---|
| WBS-2.1 | FR-A6 | 成本模型贯穿主回测/向量/归因/报告，落 `cost_model_version` | `backend/backtest.py:283-405`、`backend/vector_backtest.py` | 保守档与默认档结果不同 |
| WBS-2.2 | FR-A7 | 日期解析改 `bisect` + `requested/effective_start` 回显 | `backend/backtest.py:328-343,574-594` | 非交易日不静默回退 |
| WBS-2.3 | FR-A8 | Sharpe/波动率/Sortino/盈亏比/换手率口径统一 | `backend/backtest.py:141-195`、`:441-443` | 手算对照一致 |
| WBS-2.4 | FR-A9 | IC 4 位小数 + Newey-West t + FDR 校正 | `backend/factor_ic.py:109-140,433-508` | 名义 t 与调整 t 分字段 |
| WBS-2.5 | FR-A10 | 幸存者覆盖率披露 + 禁称守护 | `backend/survivorship.py`、`backend/disclosure_terms.py` | 低于阈值禁"已治理" |
| WBS-2.6 | FR-A11 | `engine_version`/`caliber_version`/`recalibration_required` + 双轨历史 | `backend/backtest_history_store.py` | 新旧记录并存 |
| WBS-2.7 | A 线总 | 旧值/新值/手算值对照报告 | `reports/caliber-diff-7.31.0.md` | 11 条 FR 全覆盖 |

### Stage 3：B 线 — 视觉基础层（FR-B1/B2/B8，P1）

| WBS | 对应 FR | 任务 | 文件 | 验收 |
|---|---|---|---|---|
| WBS-3.1 | FR-B1 | 新增 `research-dark` 令牌族；双轨切换与持久化 | `frontend/css/themes.css`、`frontend/js/themes.js`、`frontend/js/preferences.js` | 16 套对比度全绿 |
| WBS-3.2 | FR-B2 | 7 个契约组件接入 ≥6 个，每组件 ≥3 页面引用 | `frontend/src/components/common/*`、`frontend/js/components/**` | 静态门禁通过 |
| WBS-3.3 | FR-B8 | `!important` 275→≤50；`qc711-*` 清零；裸 px 令牌化 | `frontend/css/*.css` | `audit_ui.py --check` 通过 |
| WBS-3.4 | FR-B1 | 重跑 `build_css.py` + `vite build` | `frontend/css/app.css`、`frontend/dist/` | dist 与源码同步 |

### Stage 4：B 线 — 页面层（FR-B3~B7，P1）

| WBS | 对应 FR | 任务 | 文件 | 验收 |
|---|---|---|---|---|
| WBS-4.1 | FR-B3 | 指标分层协议：每页主指标 ≤3、主操作 =1、三级折叠 | 12 个核心页面组件 | 页面登记表签字 |
| WBS-4.2 | FR-B4 | 数字三段式排版 + 缺失值 tooltip | `frontend/js/fmt.js`、`frontend/css/components.css` | 截图无同字号连写 |
| WBS-4.3 | FR-B5 | 图表配置收口 `echarts-theme.js`；4 类图表加结论句 | `frontend/js/charts.js`、`echarts-theme.js`、`js/components/research/*` | 业务 JS hex = 0 |
| WBS-4.4 | FR-B6 | 12 页 × 明暗双轨截图基线，纳入 strict | `tests/e2e/visual_regression.py`、`docs/design/pages-inventory.md` | 24 张基线通过 |
| WBS-4.5 | FR-B7 | 系统配置改分组设置面板（左组 + 右表单 + 保存状态） | `frontend/js/components/system/*` | 7 项零丢失对拍 |

### Stage 5：C 线 — IA 与页面（FR-C1/C2/C4/C5/C6，P2）

| WBS | 对应 FR | 任务 | 文件 | 验收 |
|---|---|---|---|---|
| WBS-5.1 | FR-C1 | 研究域 7→6；策略管理/回测合并双页签；记录唯一入口 | `frontend/js/nav-merge-core.js`、`components/research/*` | 成员数=6，入口=1 |
| WBS-5.2 | FR-C2 | 量化研究 4 页签化；PTrade 预览改抽屉 | `components/research/view-part1.js`、`logic-*.js` | 首屏 DOM -40% |
| WBS-5.3 | FR-C4 | IC/形态/分层/净值结论句 + 4 术语 tooltip | `components/research/logic-factor.js`、`pattern-lab.js` | 结论句非空 |
| WBS-5.4 | FR-C5 | 官方策略种子幂等发布；发布表单改选择器 | `backend/marketplace.py`、`components/marketplace-panel.js` | stats.total ≥4 且幂等 |
| WBS-5.5 | FR-C6 | 研究记录详情结构化；裸 JSON 收折叠 | `components/research/view-part2.js` | 主视图无 `<pre>` |

### Stage 6：C 线 — 可信度审计面板（FR-C3，依赖 A 线）

| WBS | 对应 FR | 任务 | 文件 | 依赖 | 验收 |
|---|---|---|---|---|---|
| WBS-6.1 | FR-C3 | DSR / PBO-CSCV / 跨折 CV 计算模块 | `backend/credibility_audit.py`（新增） | WBS-1.1/2.1/2.6 | 注明试验次数与分块数 |
| WBS-6.2 | FR-C3 | PBO>0.5 显式警示，不得隐藏 | 同上 | WBS-6.1 | 警示可见 |
| WBS-6.3 | FR-C3 | 回测结果页「审计」区，字段后端自算 | `components/research/view-part2.js` | WBS-6.1 | 前端无自算逻辑 |

### Stage 7：门禁、回归与发布（P0）

| WBS | 任务 | 验收 |
|---|---|---|
| WBS-7.1 | A/B/C 三线门禁脚本接入 CI | 违规即失败 |
| WBS-7.2 | 全量 `pytest -m "not e2e"` | 0 failed，新增用例全绿 |
| WBS-7.3 | 24 张截图基线 strict + 0 pageerror | 通过 |
| WBS-7.4 | 文档回写（七道流程第 7 道）：评估/PRD/DEV/TEST 四份同步 | 偏差与修订记录齐全 |
| WBS-7.5 | 版本号 7.31.0 + CHANGELOG（待大师拍板） | `gate:version` 通过 |
| WBS-7.6 | dev→ops 对齐（排除 `.env`）+ 双端 `/api/health` | 版本一致 |

---

## 4. 实施顺序与并行策略

```text
Stage 0（基线）────────────────────────────────────────┐
   ├─ A 线：Stage 1 → Stage 2 → WBS-2.7 对照报告      │
   ├─ B 线：Stage 3 → Stage 4                          ├─→ Stage 7
   └─ C 线：Stage 5 ───────→ Stage 6（依赖 A 线完成）──┘
```

**并行纪律**：
- A / B / C 三线各自独立开关，任一线可单独关闭回退；
- **禁止**在 A 线对照报告完成前发布 B/C 的结论性文案；
- WBS-6.x 必须等 WBS-1.1 / 2.1 / 2.6 绿灯才开始；
- 视觉基线（WBS-4.4）需等 B 线全部完成后一次性锁定，避免中途重拍。

---

## 5. WBS → 验收命令映射

> Windows 解释器：`.venv/Scripts/python.exe`；下列命令在 `quant-calendar-dev` 根目录执行。

| WBS | 验收命令 |
|---|---|
| WBS-1.1 | `.venv/Scripts/python.exe -m pytest tests/test_sensitivity_real_731.py -q` |
| WBS-1.2 | `.venv/Scripts/python.exe -m pytest tests/test_layer_backtest_731.py -q` |
| WBS-1.3 | `.venv/Scripts/python.exe -m pytest tests/test_forward_return_731.py -q && grep -rn "fr\[wkey\].*\* w" backend/ || true` |
| WBS-1.4 | `.venv/Scripts/python.exe -m pytest tests/test_benchmark_alignment_731.py -q` |
| WBS-1.5 | `.venv/Scripts/python.exe -m pytest tests/test_execution_constraints_731.py -q` |
| WBS-2.1 | `.venv/Scripts/python.exe -m pytest tests/test_cost_model_wiring_731.py tests/test_ptrade_parity.py -q` |
| WBS-2.2 | `.venv/Scripts/python.exe -m pytest tests/test_backtest_date_resolve_731.py -q` |
| WBS-2.3 | `.venv/Scripts/python.exe -m pytest tests/test_metrics_caliber_731.py -q` |
| WBS-2.4 | `.venv/Scripts/python.exe -m pytest tests/test_ic_statistics_731.py -q` |
| WBS-2.5 | `.venv/Scripts/python.exe -m pytest tests/test_survivorship_coverage_731.py -q` |
| WBS-2.6 | `.venv/Scripts/python.exe -m pytest tests/test_engine_version_dual_731.py -q` |
| WBS-2.7 | `.venv/Scripts/python.exe scripts/caliber_diff_report.py --out reports/caliber-diff-7.31.0.md` |
| WBS-3.1 | `.venv/Scripts/python.exe -m pytest tests/test_theme_contrast.py tests/test_theme_research_dual_731.py -q` |
| WBS-3.2 | `.venv/Scripts/python.exe scripts/audit_component_contract_731.py --check` |
| WBS-3.3 | `.venv/Scripts/python.exe scripts/audit_ui.py --check` |
| WBS-3.4 | `cd frontend && npx vite build && cd .. && bash scripts/ci/gate-dist-sync.sh` |
| WBS-4.1 | `.venv/Scripts/python.exe tests/e2e/ui_layout_audit.py --base-url http://127.0.0.1:8000/ --out reports/ui-audit/7.31.json` |
| WBS-4.3 | `grep -rEn "#[0-9a-fA-F]{3,8}" frontend/js/components/research/ frontend/js/backtest.js || true` |
| WBS-4.4 | `.venv/Scripts/python.exe -m pytest tests/e2e/visual_regression.py --strict -q` |
| WBS-5.1 | `.venv/Scripts/python.exe -m pytest tests/test_research_nav_731.py -q` |
| WBS-5.4 | `curl -s http://127.0.0.1:8000/api/marketplace/stats` |
| WBS-6.1 | `.venv/Scripts/python.exe -m pytest tests/test_credibility_audit_731.py -q` |
| WBS-7.2 | `.venv/Scripts/python.exe -m pytest tests/ -m "not e2e" -q` |
| WBS-7.3 | `.venv/Scripts/python.exe -m pytest tests/e2e/visual_regression.py --strict -q` |
| WBS-7.5 | `bash scripts/ci/gate-version.sh` |

---

## 6. 分支与提交

| 项 | 约定 |
|---|---|
| 分支 | `feat/7.31-credibility-visual` |
| 提交粒度 | 每个 Stage 至少 1 个提交；前缀 `feat\|fix\|test\|ci(7.31): ...` |
| A/B/C 并行 | 各自使用 `feat/7.31-a-*` / `feat/7.31-b-*` / `feat/7.31-c-*` 子分支，按 Stage 7 前合并 |
| 禁止 | 不跳过门禁；不 `[skip ci]`；不在开发期推 `master` |
| 发布 | 大师拍板版本 → bump 7.31.0 → 打 tag → CI 构建 → 人工部署 |

---

## 7. Definition of Done

- [ ] 23 条 FR 全部有绿测与证据文件（WBS → AC 一一对应）
- [ ] A 线：8 处致命 + 9 处严重口径错误清零，对照报告完成
- [ ] B 线：组件契约 ≥6/7、`!important` ≤50、`qc711-*`=0、24 张基线通过
- [ ] C 线：研究域 6 成员、回测记录唯一入口、DSR/PBO 可见
- [ ] 全量 `pytest -m "not e2e"` 0 failed；CI 全绿；0 pageerror
- [ ] 评估/PRD/DEV/TEST 四份文档回写完成（含修订记录）
- [ ] dev→ops 对齐（排除 `.env`），双端 `/api/health` 一致
- [ ] 版本号由大师拍板后统一，代码未提前改动

---

## 8. 风险与回退

| 风险 | 回退方式 |
|---|---|
| A 线改变历史回测数值 | `qc_caliber_v2=false` 切回旧口径；旧记录标 legacy 保留 |
| 视觉大改破坏用户路径 | `qc_theme_dark=false` 回亮色；保留旧布局入口 |
| 组件接入体积超标 | 分批接入，每批跑体积门禁；超限即停该批 |
| C 线导航改动权限错位 | 权限键映射表 + 旧深链重定向回退 |
| PIT 字段数据源缺失 | 标 `unknown` + warnings，不默认 False |
| 三线合并冲突 | 子分支各自独立，Stage 7 前按 A→B→C 顺序合并 |

---

## 9. 实施状态（2026-12-07 二次回写）

| Stage | 状态 | 证据 |
|---|---|---|
| Stage 0 基线 | **完成**（分支 `feat/7.31-credibility-visual`；组件契约基线 0/6、手写卡片 69 → 收口后 7/7、0） | `reports/component-contract-731-baseline.json`、`scripts/audit_component_contract_731.py` |
| Stage 1–2（A 线） | **完成**（FR-A1~A11；A 线专项 31 项 + 全量定向 225 项通过） | `tests/test_*_731.py`、`reports/caliber-diff-7.31.0.md` |
| Stage 3（B1/B2） | **完成**：B1 双轨令牌；B2 七个契约组件全部接入业务页（PageShell 3 / StatCard 8 / DataTable 3 / ChartCard 3 / FilterBar 4 / TaskProgress 3 / DialogShell 3），手写 `.stat-card` 模板 **69 → 0** | `audit_component_contract_731.py`（6/6→7/7 PASS）、`tests/e2e/dom_probe_731.py` |
| Stage 4（B3/B5/B6） | **完成**：B3 指标分层（一级带图标 standard、二级 compact）；B5 图表色值收口（非兜底硬编码 46→0）；B6 截图基线 16 张（含 research/research_dark） | `audit_chart_colors_731.py`、`tests/e2e/screenshots/baseline/` |
| Stage 4（B7 设置页） | **未完成**（本轮未重构：系统配置 42 个区块的字段分组/搜索/危险操作隔离需独立批次） | — |
| Stage 5（C1/C2/C5） | C1 **已由 7.28.2 达成**（6 成员，锁定测试）；C2 量化研究页签化 **已由 7.28.2 达成**（`qrTab`：策略运行/因子研究/个股评分/参数扫描，本轮补 DOM 抽检证据）；C5 官方种子完成 | `test_research_nav_731.py`、`test_marketplace_seed_731.py`、`dom_probe_731.py` |
| Stage 6（C3/C4） | **完成**：C3 后端 DSR/PBO/Bootstrap + 前端审计面板；C4 结论句（`research_conclusion.py`，Web 面板展示「可用/观察/不可用/不足以判定」+ 判据） | `test_credibility_audit_731.py`、`test_credibility_api_731.py`（9 项）、`test_research_conclusion_731.py`（10 项） |
| Stage 6（C6 记录详情） | **未完成**（现有详情已含关键字段 + 原始 JSON 折叠；「结构化摘要卡」未做） | — |
| Stage 7 回归/发布 | **完成（分支内）**：定向回归 **301 passed / 99.72s**；组件契约 7/7；图表非兜底硬编码 0；模板 39/0；`gate-ui-system` 与 `gate-dist-sync` 本地预跑通过；版本 **7.30.2 → 7.31.0**；提交 `3a03d371`（源码/文档/测试）+ `06d234e6`（构建产物）；已推 GitLab `feat/7.31-credibility-visual`（触发门禁流水线）与 GitHub 同名分支。**未打 tag、未合 master** —— 发布动作待拍板 | `git log --oneline`、TEST-PLAN §14.1 |

### 本轮额外发现（评估报告未覆盖的缺陷）

| 缺陷 | 证据 | 修复 |
|---|---|---|
| `qc-stat-card` 曾在 6 处模板当组件用，但页面标题等契约结构被历史规则 `[data-navmode="subnav"] .qc-page-head{display:none}` 连带隐藏，**PageShell 标题渲染成 0×0 不可见** | Playwright 实测 `h1` 宽高为 0 | `css/layout.css` 增加 PageShell 直接子 header 的例外规则 |
| 项目存在多个同名 `fmtPct` 实现（其中一个带 `+` 号且固定 2 位），IC 胜率被渲染成 `+48.42%` | 页面实读文本 | 改为显式 `(x*100).toFixed(0)+'%'`，口径唯一 |
| IC 衰减表 `ic_mean` 只保留 2 位小数，0.012 与 0.019 显示相同 | `factor_ic.py` | 改 4 位 |
| 组件契约审计脚本只扫 `.js`，漏 `.vue`，且把"组件定义里的 name"误算作业务接入 | 脚本逻辑 | 改为只认「标签使用」并排除组件实现目录 |
| 业务模板是运行时编译的字符串，`vite build` 不校验 → 标签不配平照样构建成功 | `vite build` 49s 通过但模板可能有错 | 新增 `frontend/scripts/validate_templates_731.js`（按 part1+part2 装配后编译，39 模板 0 错） |

**仍未完成**：B7（设置页重构）、C6（记录详情结构化）。二者需独立批次，不在本轮宣称完成。

---

## 10. 发版过程记录：tag 之后被 CI 打回的三轮（v7.31.0 → 7.31.1 → 7.31.2）

> 本节如实记录"本地绿灯、CI 红灯"的过程与根因。发版不是打 tag 就完事。

### 10.1 第一轮：v7.31.0 — layer1 锁文件漂移

- **现象**：`layer1-lint-contract` 在「校验依赖锁文件未漂移 (FR-3.10.2)」失败，后续 job 全部 skipped；Docker 镜像反而**构建成功**（`build-and-push` 2m11s，ghcr 已有 v7.31.0）。
- **根因**：`requirements.in` 写的是 `fastapi>=0.100.0`（**无上界**），锁文件是 2026-12-04 的快照；上游 12-07 发布 patch（`fastapi 0.165.1→0.165.2`、`opentelemetry-api 1.45.3→1.46.1`），重解析必然不一致。**非代码缺陷，是门禁与约束写法不匹配**。
- **处置**：用 CI 同版本 `uv 0.11.7` 重解析，确认仅 3 处差异（含 dev 侧 `filelock 4.3.2→4.3.3`），落盘保持原行尾（`git diff` 仅 3 行）。装新版本本地回归 41 项通过后发 **v7.31.1**。
- **为什么不移 v7.31.0 tag**：ghcr 已用该 tag 发布镜像，移动 tag 会造成镜像与源码不一致。按语义发 patch 版。

### 10.2 第二轮：v7.31.1 — layer2 16 项结构门禁

本地只跑了 28 个定向文件（301 passed），**没跑 layer2 的结构门禁**，于是这批全在 CI 才暴露：

| # | 门禁 | 真因 | 性质 |
|---|---|---|---|
| 1 | `test_frontend_setup_wiring` | 研究页模板引用 `credibilityAudit*`，但 `app-logic.js` 的 `qcState` 未暴露 | **功能缺陷**：该块会静默不渲染（本项目经典坑） |
| 2 | `test_logic_factory_parity` | 同上，`__workspace` 解构清单缺 3 项 | **功能缺陷** |
| 3 | `test_design_system_729` | 类名 `qc-stat-textual` 改为 `variant="textual"`，但契约样式没实现 | **视觉回退**：文本型指标字号降档丢失 |
| 4 | `test_bar_fill_softness` | 内联进度条已换 `qc-task-progress`，文件内不再出现 `--bar-fill` 字样 | 门禁口径过时 |
| 5 | `test_color_tokens` / `test_tokens_no_hardcode` | `logic-factor.js` 4 处 canvas 兜底色散在调用点 | 口径问题：集中成表 |
| 6 | `test_frontend_consistency` | 用了不存在的 `mt-12`；`.qc-audit` 只有子类无基类 | 真实样式缺口 |
| 7 | 同上（键数） | `qcState` 578 → 582（C3 新增 4 项未登记） | 未登记 |
| 8 | `test_behavior_parity_630` | 组件公开面指纹随契约接入变化 | 有意变更，重建基准 |
| 9 | `test_module_size_630` / `five_dim_audit` E1 | `backtest.py` 798 行、`factor_ic.py` 707 行超 700 | 未登记待拆分 |
| 10 | `test_silent_except_630` | `backtest.py` 幸存者覆盖率兜底 `except Exception: pass` | 未写原因 |
| 11 | `test_v718_ui` | `el-table` 改 `qc-data-table`，`:data` → `:rows`；`el-registry` 未重生成 | 门禁口径过时 + 产物未重建 |
| 12 | `test_v725_research_style` | 页面头改 `qc-page-shell`（内部渲染 `qc-page-head`），门禁只认字面量 | 门禁口径过时 |

### 10.3 修法原则（本轮实际执行）

- **只改口径过时的门禁**（#4/#11/#12）：先在源码/组件里把语义真正落地（`.qc-task__fill → var(--bar-fill)`、`.qc-stat.is-textual` 真写出来），再让门禁承认新写法，并在断言处写明"为什么这不等于放水"。
- **不为了绿灯改检查**：#1/#2/#3 是真实缺陷，修代码；#8 是有意变更，重建基准但核对 diff；#9/#10 是登记而非豁免。
- **消除双源**：`module_size_allowlist.py` 抽成单一来源，`test_module_size_630` 与 `five_dim_audit::check_e1` 共用——此前两处各写一份白名单，正是"测试绿、五维红"的成因。

### 10.4 教训（写进流程）

1. **发版前必须在本地跑 layer2 全量**（`pytest tests/ -m "not e2e and not network"`），定向回归不能替代——结构门禁（指纹/键数/行数/静默异常/注册表）恰恰不在改动面附近。
2. **打 tag 前把 layer1 四项都本地跑**：锁漂移、ruff、版本纪律、dist-sync（注意 `gate-dist-sync` 内含 `npm ci`，Windows 下会超时，改跑 `git diff --exit-code` 判据）。
3. `requirements.in` 无上界 → 锁文件门禁会随上游 patch 发版变红，属**周期性**问题，需在发布节奏里预留"刷新锁文件"一步。

---

## 11. 7.31.4 补丁：指标卡栅格同行等高（2026-12-08）

> 来源：用户报障「策略概览 → 概览」第四格（93 当前在池股票 ↑48）比同排高一行。
> 评估见 `docs/EVAL-7.31.4-指标卡栅格等高.md`。

### 11.1 WBS

| 编号 | 工作项 | 产物 | 验收命令 |
|---|---|---|---|
| T-7.31.4-1 | StatCard 增 `.qc-stat__main` + `#meta` 插槽，`delta` 与数值同排 | `frontend/src/components/common/StatCard.vue` | `node frontend/scripts/validate_templates_731.js` → 39 模板 0 错 |
| T-7.31.4-2 | 指标卡栅格 `align-items: stretch` + `.qc-stat{height:100%}`；从 v7.29.1 的 `start` 名单移出 | `frontend/css/components.css`、`themes-market.css` | `python frontend/scripts/build_css.py --check` |
| T-7.31.4-3 | 4 处内联角标改 `#meta`（策略概览趋势胶囊 / 执行看板状态图标 / 研究页状态点） | `strategies/view-part1.js`、`strategies/view-part2.js`、`research/view-part1.js` | 闸门 `stat_row_gate.py` |
| T-7.31.4-4 | 执行看板旧 `.stat-value/.stat-label` 归一为契约类（字号与兄弟卡一致） | `strategies/view-part2.js` | 同上 |
| T-7.31.4-5 | 趋势胶囊涨跌色改 `--market-up/down-text`（涨=红） | `themes-market.css` | 实测 `rgb(198,40,40)` |
| T-7.31.4-6 | 新增「同行等高」闸门并接入 GitHub Actions `e2e-visual` | `tests/e2e/stat_row_gate.py`、`.github/workflows/ci.yml` | `python tests/e2e/stat_row_gate.py` |
| T-7.31.4-7 | 组件指纹基准重建（有意变更） | `tests/parity_golden/frontend_components_630.json` | `QC_PARITY_REGEN=1 pytest tests/test_behavior_parity_630.py` |

### 11.2 实测结果

| 页面 | 修复前 | 修复后 |
|---|---|---|
| 策略概览 KPI 四卡 | `[79,79,79,104]` | `[80,80,80,80]` |
| 执行看板「执行结果」四卡 | 高度不等（卡1 多副行 / 卡2 多图标行） | `[92,92,92,92]` |
| 日历「股票池」四卡 | `[38,38,38,38]` | 不变（未受影响的对照组） |
| 短线复盘两行 | `[90×5]`、`[90×3]` | 不变 |
| 智能评估六卡 | `[79×6]` | 不变 |

### 11.3 本地全量回归的 3 条「假红灯」（写清楚，免得下次又当回归）

| 失败项 | 真因 | 性质 |
|---|---|---|
| `test_p2_v712::test_seed_extract_strategy` / `test_seed_run_publishes_and_is_idempotent` | `ValueError: path is on mount 'C:', start on mount 'D:'` —— `os.path.relpath` 跨盘符，**Windows 本地专有** | 环境，CI(Linux) 不受影响 |
| `test_terminology_unified::test_no_pinggu_leftover_in_active_sources` | `data/groups.json` 里残留「评股」；`data/` 被 `.gitignore` 忽略（`git check-ignore` 已证），属本地运行期数据漂移 | 本地数据，非代码 |
| `test_behavior_parity_630::test_frontend_component_fingerprints_unchanged` | 本轮有意改模板 | 已 `QC_PARITY_REGEN=1` 重建基准（diff 仅删 `stat-icon/success/flex-baseline-gap-8` 三个类名与两个 sha） |
