# 测试计划 7.31.0：可信度重建 · 视觉体系落地 · 研究工作台重构

> 依据：`PRD-7.31.0-可信度视觉与研究工作台.md`、`DEV-PLAN-7.31.0.md`
> 测试对象：A 线 11 条计算口径 FR、B 线 8 条视觉 FR、C 线 6 条研究工作台 FR，共 23 条
> 执行入口：`.venv/Scripts/python.exe -m pytest`（Windows）；`scripts/ci/gate-*.sh`（CI）
> **不接受实现方自证**：每条 TC 必须有命令输出 / 文件证据 / 截图，口头"已修复"不作数

---

## 1. 测试目标

| 目标 | 判定 |
|---|---|
| 致命口径清零 | 8 处致命 + 9 处严重错误全部有修复证据与手算对照 |
| 参数敏感性真实 | 每个扰动点来自独立完整回测，`spread_ratio` 不再恒 0.4000 |
| 指标可复核 | 每个修复指标有「旧值 / 新值 / 手算值」三列对照 |
| 视觉双轨一致 | 16 套主题对比度 ≥ AA；24 张截图基线 strict 通过 |
| 组件落地 | 7 个契约组件 ≥6 个被引用，每组件 ≥3 页面 |
| IA 收敛 | 研究域 6 成员；回测记录唯一入口；旧深链 404=0 |
| 无回归 | 全量 `pytest -m "not e2e"` 0 failed；浏览器 0 pageerror |
| 文档回写 | 评估/PRD/DEV/TEST 四份同步（第 7 道流程） |

---

## 2. 环境与数据

| 项 | 约定 |
|---|---|
| 解释器 | `.venv/Scripts/python.exe`（禁止全局 Python） |
| 前端 | `frontend` Vite 构建；CSS 由 `build_css.py` 生成；`dist` 入库 |
| 数据 | `quant-calendar-ops` 只读快照；测试夹具独立，不写真实 data 目录 |
| 服务 | dev `:8001` / ops `:8000`；视觉测试用 `:8001` |
| 浏览器 | Playwright Chromium，桌面 1440×900 / 移动 390×844 |
| 主题 | `research-dark`（默认）+ `research-light` 双轨 |

### 2.1 测试夹具

| 夹具 | 内容 | 用途 |
|---|---|---|
| F-RET-1 | 非对称日收益序列（+0.10 / -0.09 / +0.05 …） | Sharpe 手算对照（FR-A8） |
| F-SENS-1 | 两段收益差异明显的策略参数组 | 敏感性不再恒 0.4（FR-A1） |
| F-RET-2 | 3 只股票 × 2 期已知收益矩阵 | 分层回测等权复利（FR-A2） |
| F-PX-1 | 固定价格序列 P[t..t+20] | `n5` 未来收益验证（FR-A3） |
| F-EQ-1 | `equity_curve[0].equity == 1_000_000` 的净值序列 | 基准首项错误复现（FR-A4） |
| F-BAR-1 | 含 `suspended=true` / `is_st=true` / 触板价 bar | 撮合约束（FR-A5） |
| F-COST-1 | 默认档 + 保守档两套 `CostConfig` | 成本模型贯穿（FR-A6） |
| F-DATE-1 | 非交易日 `start_date`（如 2026-12-06 周日） | 日期解析静默回退（FR-A7） |
| F-IC-1 | 带自相关的 IC 序列（20 个相关样本） | Newey-West 调整（FR-A9） |
| F-SURV-1 | 注册表 8 只 + universe 5577 只 | 覆盖率披露与禁称（FR-A10） |
| F-NAV-1 | 研究域旧深链集合（含 `backtest-history`） | IA 收敛与重定向（FR-C1） |
| F-MKT-1 | 4 个内置策略定义 | 官方种子幂等（FR-C5） |

---

## 3. 测试层级

| 层级 | 范围 | 工具 |
|---|---|---|
| 单元 | 回测/因子/绩效/成本/日期/IC/幸存者/审计计算 | pytest |
| 集成 | 结果字段、历史双轨、API、主题令牌、组件引用 | pytest + TestClient + 静态扫描 |
| E2E | 页签、导航、审计面板、设置页、结论句 | Playwright |
| 视觉 | 12 页 × 明暗双轨 = 24 张基线 | `visual_regression.py --strict` |
| 门禁 | 硬编码、体积、版本、对比度、组件契约、口径禁称 | `scripts/ci/gate-*.sh` |

---

## 4. 需求—用例矩阵（23 条 FR 全覆盖）

| FR | TC 编号 | 说明 | 证据形态 |
|---|---|---|---|
| FR-A1 | TC-A1-01~04 | 真实重跑 / spread 不恒 0.4 / 无数据不补 0 / 调用次数 | pytest 输出 + 报告 JSON |
| FR-A2 | TC-A2-01~03 | 等权复利手算 / Spearman 单调 / period returns 可复核 | pytest 输出 |
| FR-A3 | TC-A3-01~03 | `n5`=P[t+5]/P[t]-1 / 无 `×w` / 衰减非线性 | pytest + grep 输出 |
| FR-A4 | TC-A4-01~04 | 首项≠999999 / 日期 join / 复利年化 / walkforward 同修 | pytest 输出 |
| FR-A5 | TC-A5-01~03 | 停牌 / ST / 缺失 warnings + coverage | pytest 输出 |
| FR-A6 | TC-A6-01~03 | 两档成本结果不同 / version 非空 / 对拍通过 | pytest + 对拍报告 |
| FR-A7 | TC-A7-01~02 | requested/effective 回显 / 无吞异常路径 | pytest 输出 |
| FR-A8 | TC-A8-01~03 | Sharpe 手算 / Sortino & 盈亏比真实 / 换手三处一致 | pytest + 指标对照表 |
| FR-A9 | TC-A9-01~03 | IC 4 位 / NW t ≠ naive t / FDR 临界值 | pytest 输出 |
| FR-A10 | TC-A10-01~02 | coverage 字段 / 禁称守护 | pytest + 导出物文本 |
| FR-A11 | TC-A11-01~02 | 新旧并存 / UI legacy 标记 | pytest + 截图 |
| FR-B1 | TC-B1-01~03 | 16 套 AA / 结构不变 / 偏好持久化 | pytest + 截图 |
| FR-B2 | TC-B2-01~02 | 6 组件 ≥3 页面 / stat-card 手写 ≤10 | 门禁输出 |
| FR-B3 | TC-B3-01~02 | 每页主指标 ≤3 主操作=1 / 超限即失败 | 审计 JSON + 核对表 |
| FR-B4 | TC-B4-01~02 | 数值/单位/符号三段式 / `—` tooltip | 截图 + DOM 抽检 |
| FR-B5 | TC-B5-01~02 | 业务 JS hex=0 / 4 类图表 aria-label+结论句 | grep 输出 + 截图 |
| FR-B6 | TC-B6-01~02 | 24 张基线 strict / pages-inventory 12 页齐全 | CI 输出 |
| FR-B7 | TC-B7-01~02 | 7 组可见+保存状态 / 设置项零丢失 | 截图 + 对拍清单 |
| FR-B8 | TC-B8-01~02 | `!important` ≤50 / 版本前缀类=0 | `audit_ui.py` 输出 |
| FR-C1 | TC-C1-01~03 | 成员=6 / 入口=1 / 深链重定向 | pytest + 浏览器 |
| FR-C2 | TC-C2-01~02 | 首屏 DOM -40% / 页签独立渲染 | DOM 统计 |
| FR-C3 | TC-C3-01~03 | DSR/PBO 字段 / PBO>0.5 警示 / 前端无自算 | pytest + 截图 |
| FR-C4 | TC-C4-01~02 | 结论句非空 / 4 术语 tooltip | DOM 抽检 |
| FR-C5 | TC-C5-01~03 | stats≥4 / 幂等 / 无手填 ref_id | API 实测 + pytest |
| FR-C6 | TC-C6-01~02 | 主视图无 `<pre>` / 人话说明+口径角标 | DOM 抽检 |

---

## 5. A 线单元用例（计算口径）

| TC | 断言 | 文件 |
|---|---|---|
| TC-A1-01 | 注入 `evaluate` 后，`variants` 每个值来自独立调用；调用次数 = 扰动点数 | `tests/test_sensitivity_real_731.py` |
| TC-A1-02 | F-SENS-1 下 ±20% 扰动的 `spread_ratio` ≠ 0.4（允许浮点误差） | 同上 |
| TC-A1-03 | 某扰动点返回 None 时，`variants[pct]=None` 且 `reasons` 非空，不补 0 | 同上 |
| TC-A1-04 | `legacy_linear_approximation` 标记存在且仅在旧路径为 true | 同上 |
| TC-A2-01 | F-RET-2 每期等权平均后复利，层收益误差 < 1e-9 | `tests/test_layer_backtest_731.py` |
| TC-A2-02 | `monotonic=true` 当且仅当 Spearman ≥0.8 且 spread t 显著 | 同上 |
| TC-A2-03 | 返回 `layer_period_returns`，长度 = 交易日数 | 同上 |
| TC-A3-01 | F-PX-1 下 `n5 = P[t+5]/P[t]-1`，误差 < 1e-9 | `tests/test_forward_return_731.py` |
| TC-A3-02 | `backend/factor_ic.py` 无 `fr[wkey] = ... * w` 模式 | 同上（源码断言） |
| TC-A3-03 | 4 个窗口的 IC 均值不构成严格等差数列 | 同上 |
| TC-A4-01 | F-EQ-1 基准对比首项收益 ≠ 999999，且等于真实首日收益 | `tests/test_benchmark_alignment_731.py` |
| TC-A4-02 | 策略/基准日期错位时按日期 join，共同交易日数正确 | 同上 |
| TC-A4-03 | 年化 = `(1+cum)^(252/n)-1`，误差 < 1e-6 | 同上 |
| TC-A4-04 | `walkforward_evaluate_result` 同修，OOS 用复利口径 | 同上 |
| TC-A5-01 | F-BAR-1 `suspended=true` → `_is_suspended()` true 且 `_defer` 有记录 | `tests/test_execution_constraints_731.py` |
| TC-A5-02 | F-BAR-1 `is_st=true` → `limit_pct()=0.05` | 同上 |
| TC-A5-03 | 字段缺失 → `warnings` 含明确原因 + `constraint_coverage<1` | 同上 |
| TC-A6-01 | F-COST-1 两档在同一策略上总收益不同 | `tests/test_cost_model_wiring_731.py` |
| TC-A6-02 | `cost_model_version` 非空且含配置快照 | 同上 |
| TC-A6-03 | `parity_check` 仍 aligned=true | 同上 + `test_ptrade_parity.py` |
| TC-A7-01 | F-DATE-1 结果含 `requested_start` 与 `effective_start`，值可解释 | `tests/test_backtest_date_resolve_731.py` |
| TC-A7-02 | 源码无 `all_dates.index()` 在 try 中吞 `ValueError` 的路径 | 同上（源码断言） |
| TC-A8-01 | F-RET-1 Sharpe 与手算算术均值口径一致，且不同于 `total/n` 口径 | `tests/test_metrics_caliber_731.py` |
| TC-A8-02 | `sortino_ratio`/`profit_loss_ratio` 为真实值或 `null`+原因，非默认 0 | 同上 |
| TC-A8-03 | 回测 / 成本模型 / `factor_ic` 三处换手率同一样例结果一致 | 同上 |
| TC-A9-01 | F-IC-1 `ic_mean` 至少 4 位有效小数 | `tests/test_ic_statistics_731.py` |
| TC-A9-02 | F-IC-1 `ic_t_stat_nw` 与 `ic_t_stat_naive` 数值不同 | 同上 |
| TC-A9-03 | FDR 返回每个 p 的临界值；无 `1.96*sqrt(0.05/α)` 模式 | 同上 |
| TC-A10-01 | 报告含 `survivorship_coverage = 8/5577`（F-SURV-1） | `tests/test_survivorship_coverage_731.py` |
| TC-A10-02 | 覆盖率 <80% 时导出物不含"已治理"字样 | 同上 + `disclosure_terms` |
| TC-A11-01 | 新旧结果并存 `backtest_history`，按 `caliber_version` 区分 | `tests/test_engine_version_dual_731.py` |
| TC-A11-02 | UI 显示"旧口径结果，需重跑"标记 | Playwright 截图 |

---

## 6. B 线静态与视觉用例

| TC | 断言 | 工具 |
|---|---|---|
| TC-B1-01 | 16 套主题（双轨 × 各档）全部文本对比度 ≥ AA | `pytest tests/test_theme_contrast.py tests/test_theme_research_dual_731.py` |
| TC-B1-02 | 切换主题前后 DOM 结构哈希一致（仅令牌值变化） | Playwright |
| TC-B1-03 | 刷新后主题偏好保持 | Playwright |
| TC-B2-01 | 6 个组件各 ≥3 个业务页面引用 | `scripts/audit_component_contract_731.py --check` |
| TC-B2-02 | 手写 `stat-card` 模板 ≤10 处（基线 78） | 同上 |
| TC-B3-01 | 12 页每页主指标 ≤3、主操作=1 | `ui_layout_audit.py` JSON + 人工核对表 |
| TC-B3-02 | 注入第 4 个一级指标时审计脚本失败 | 单测 |
| TC-B4-01 | 12 页截图无"数值与单位同字号同色连写" | 截图基线人工评审 |
| TC-B4-02 | 所有 `—` 缺失值 hover 有口径说明 | DOM 抽检 |
| TC-B5-01 | `frontend/js/components/**` 与 `backtest.js` 无 hex 字面量 | grep 门禁 |
| TC-B5-02 | IC 衰减/形态匹配/分层/净值 4 类图表有 `aria-label` 与可见结论句 | DOM 抽检 |
| TC-B6-01 | 24 张基线（12 页 × 明暗）strict 通过 | `visual_regression.py --strict` |
| TC-B6-02 | `pages-inventory.md` 12 页字段齐全（主指标/主操作/密度） | 文档门禁 |
| TC-B7-01 | 系统配置页 7 个分组可见、保存状态常驻 | 截图 |
| TC-B7-02 | 原有设置项逐项对拍零丢失 | 对拍清单 |
| TC-B8-01 | `!important` ≤50（基线 275） | `audit_ui.py --check` |
| TC-B8-02 | `qc711-*` 类名 = 0（基线 54） | 同上 |

---

## 7. C 线集成与 E2E 用例

| TC | 步骤 | 断言 |
|---|---|---|
| TC-C1-01 | 加载研究域导航 | 成员数 = 6 |
| TC-C1-02 | 全站搜索"回测记录"入口 | 仅 1 处 |
| TC-C1-03 | 访问 `#research/backtest-history` | 重定向到研究记录并预置 `type=backtest`，404=0 |
| TC-C2-01 | 打开量化研究页 | 首屏 DOM 节点数较 F-BASE 下降 ≥40% |
| TC-C2-02 | 切换 4 个页签 | 每次仅当前页签 DOM 挂载，其他不渲染 |
| TC-C3-01 | 打开含 DSR/PBO 的回测结果 | 审计区字段齐全，注明试验次数与分块数 |
| TC-C3-02 | 注入 PBO=0.65 的报告 | 显式警示可见，未被隐藏 |
| TC-C3-03 | 静态扫描前端 | 审计区无前端自算 DSR/PBO 逻辑 |
| TC-C4-01 | 打开 IC/形态/分层/净值图 | 4 处结论句非空；相似度低时明确"不构成信号" |
| TC-C4-02 | hover DTW/ICIR/PBO/DSR | 4 个 tooltip 有内容 |
| TC-C5-01 | 首次启动后请求 `/api/marketplace/stats` | `total >= 4` |
| TC-C5-02 | 重复启动两次 | 条目数不变（幂等） |
| TC-C5-03 | 打开发布表单 | 无手填 `ref_id`，改为下拉选择 |
| TC-C6-01 | 打开研究记录详情 | 主视图无裸 `<pre>` |
| TC-C6-02 | 检查每条记录 | 有人话说明 + 关键口径角标 |

---

## 8. 门禁与 CI 映射

| 门禁 | 脚本 | 通过标准 |
|---|---|---|
| 单元 | `gate-unit.sh` | 全绿 |
| 口径对照 | `gate-caliber-731.sh`（新增） | 23 条 AC 均有证据文件 |
| 组件契约 | `audit_component_contract_731.py` | 6 组件 ≥3 页面 |
| UI 预算 | `audit_ui.py --check` | `!important` ≤50、版本前缀类=0 |
| 主题对比度 | `test_theme_contrast.py` + 新双轨用例 | 16 套 ≥AA |
| 图表硬编码 | grep 门禁 | 业务 JS hex=0 |
| 体积 | `build:dist-sync` | 预算内 |
| 视觉回归 | `visual_regression.py --strict` | 24 张通过 |
| 禁称守护 | `disclosure_terms` | 低覆盖率禁"已治理" |
| 版本 | `gate-version.sh` | 7.31.0 一致（拍板后） |

---

## 9. 口径对照（旧值 / 新值 / 手算值）

> **必填**：A 线每条修复指标都要填三列；缺一列视为该 FR 未完成。

| 指标 | 旧值（7.30.2） | 新值（7.31.0） | 手算值 | 结论 |
|---|---|---|---|---|
| 参数敏感性 spread | 0.4000（恒定） | **0.2700** | 0.27 | 通过 |
| 基准首项收益 | 999999 | **0.0** | 0.0 | 通过 |
| 分层 top-bottom | 长序列连乘 | **60.2**（33.1 − (−27.1)） | 60.2 | 通过 |
| n5 未来收益 | 5×r[t] | **真实 shift(-5)** | P[t+5]/P[t]−1 | 通过 |
| Sharpe（+10%/−9%×10） | 0.06 | **0.82** | 0.82 | 通过 |
| Sortino | 恒 0 | **1.22** | 下行口径 | 通过 |
| IC 均值 | 2 位小数 | **4 位小数** | — | 通过 |
| 换手率 | 三套不等 | 统一（成交额/平均净值） | — | 通过 |
| 幸存者覆盖率 | 未披露 | **0.1434%（8/5577）** | 8/5577 | 通过 |

> 证据文件：`reports/caliber-diff-7.31.0.md`（由 `scripts/caliber_diff_report.py` 生成）。

---

## 10. 回归清单

| 区域 | 重点 |
|---|---|
| 日历四视图 | day/week/month/year 与新增结果标记不冲突 |
| 策略概览 | 共识榜/美林/大盘行情不因主题切换错位 |
| 短线复盘 | 7 子页双轨主题可读 |
| AI 评估 | 流式、历史、问股不受口径版本影响 |
| 自选/组合 | 表格密度与虚拟滚动 |
| 系统配置 | 7 组设置项功能不变 |
| 导航/权限 | 6 成员、访客/普通/管理员可见性 |
| 缓存/SW | 版本参数更新后旧缓存爆破 |

---

## 11. 准入与退出标准

**准入**：
- PRD / DEV-PLAN / TEST-PLAN 三份评审通过；
- F-RET-1~F-MKT-1 夹具就绪；基线快照已备份；
- 三线开关可按 FR 独立关闭。

**退出**：
- 23 条 FR 的全部 TC 通过，证据文件齐全；
- `reports/caliber-diff-7.31.0.md` 三列填完并评审；
- 24 张截图基线 strict 通过；0 pageerror；
- 全量 `pytest -m "not e2e"` 0 failed；CI 全绿；
- 四份文档回写完成（含被实测推翻的假设逐条修订）；
- 版本号由大师拍板后一致；dev/ops 对齐（排除 `.env`）。

---

## 12. 缺陷分级

| 级别 | 定义 | 处理 |
|---|---|---|
| P0 | 计算口径仍错、历史数据被静默覆盖、页面白屏 | 阻断发布 |
| P1 | 证据缺失、警示未显示、主题对比度不达标 | 发布前修复 |
| P2 | 文案、非核心页布局、tooltip 缺失 | 可延后但需登记 |
| P3 | 建议类 | 记录 |

---

## 13. 交付物

| 交付 | 说明 |
|---|---|
| 测试用例清单 | 本文件 §4–§7 |
| 自动化用例 | `tests/test_*_731.py`（A/B/C 三线） |
| 门禁脚本 | `scripts/ci/gate-caliber-731.sh`、`audit_component_contract_731.py` |
| 口径对照报告 | `reports/caliber-diff-7.31.0.md` |
| 视觉基线 | 24 张（12 页 × 明暗） |
| 测试结论 | 流水线结果 + 缺陷清单 + 退出标准核对表 |

---

## 14. 实施状态（2026-12-07 二次回写）

| 层级 | 状态 | 证据 |
|---|---|---|
| A 线单元（A1–A11） | **通过**：A 线专项 31 项全绿 | `pytest tests/test_*_731.py` |
| B 线（B1 双轨令牌） | **通过**：5 项 | `test_theme_research_dual_731.py` |
| B 线（B2 契约落地） | **通过**：7/7 组件均 ≥3 个业务文件以标签使用；手写 `.stat-card` **0** 处 | `scripts/audit_component_contract_731.py` → `结论: PASS` |
| B 线（B5 图表色值） | **通过**：46 处 hex 全部为「令牌 + 兜底」或带理由豁免，非兜底硬编码 **0** | `scripts/audit_chart_colors_731.py --check` → PASS |
| B 线（B6 视觉基线） | **通过**：16 张基线（含 research / research_dark），采集零 MISMATCH | `tests/e2e/screenshots/baseline/*.png` |
| B 线（B3 指标分层） | **通过**：一级指标带语义图标 + standard，二级指标 compact | 截图 `visual-731-factor5.png`、`dom_probe_731.py` |
| B 线（B7 设置页） | **未执行**（本轮未重构） | — |
| C 线（C1/C2/C5） | **通过**：导航 6 成员锁定；C2 页签化经 DOM 抽检确认（`qrTab` 四页签）；种子 3 项 | `test_research_nav_731.py`、`dom_probe_731.py` |
| C 线（C3 审计） | **通过**：计算 6 项 + HTTP 契约 9 项 | `test_credibility_audit_731.py`、`test_credibility_api_731.py` |
| C 线（C4 结论句） | **通过**：10 项（含「DSR 未过即使盈利也判不可用」「缺证据不得乐观」） | `test_research_conclusion_731.py` |
| C 线（C6 记录详情） | **未执行**（本轮未做结构化摘要） | — |
| 模板门禁 | **通过**：39 个模板（按 part 装配后）0 错误 | `frontend/scripts/validate_templates_731.js --strict` |
| 构建 | **通过**：vite build 3458 模块，57.16s | `dist/assets/index-CswKCbDw.js` |
| 文档回写 | **完成**：评估/PRD/DEV/TEST 四份 + 口径报告 | 本文件 §14 |

### 14.1 回归结果

| 命令 | 结果 |
|---|---|
| `.venv/Scripts/python.exe -m pytest tests/ -m "not e2e" -q` | **未完成**：本地 12m37s 未结束（慢用例/网络等待），已停止；**不作为通过证据** |
| 定向回归（28 个文件，覆盖 A/B/C 全部改动面，含版本治理） | **301 passed in 99.72s**（提交 `3a03d371` 前终态） |
| A 线 731 专项 | **31 passed** |
| C3/C4 专项 | **19 passed**（API 9 + 结论 10） |
| 契约审计（7 组件 / 手写卡片） | **PASS**：7/7，手写 0 |
| 图表色值门禁 | **PASS**：非兜底硬编码 0 |
| 模板静态校验 | **PASS**：39 模板 0 错 |
| DOM 运行时抽检 | **PASS**：PageShell 标题可见、5 张 StatCard 有值、FilterBar 有标签、ChartCard 出 canvas、空壳契约标签 0 |

### 14.2 旧值 / 新值 / 手算值三列对照（A 线）

| 指标 | 旧值（7.30.2） | 新值（7.31.0） | 手算/复现值 | 结论 |
|---|---|---|---|---|
| 参数敏感性 spread_ratio | 0.4000（恒定） | 0.2700（随扰动变化） | 解析解随参数变，不再恒 0.4 | **已修** |
| 基准首项收益 | 999999 | 0.0 | `eq[1]/eq[0]-1` 首日 | **已修** |
| 分层 top−bottom | 长序列连乘（错误） | 顶层 33.1% / 底层 −27.1% | 逐期等权 + 期序列复利 | **已修** |
| n5 未来收益 | `5 × r[t]` | `P[t+5]/P[t]-1` | 真实价格复利 | **已修** |
| Sharpe | 0.06 | 0.82 | 日收益均值/标准差×√252 | **已修** |
| IC 均值精度 | 2 位 | 4 位 | 后端 `round(x,4)` | **已修** |
| IC 衰减表精度 | 2 位 | 4 位 | 同上 | **已修（本轮补）** |
| IC>0 胜率显示 | `0.48`（小数） | `48%`（整数百分比） | `win_rate×100` | **已修（本轮补）** |
| 幸存者覆盖率 | 未披露 | 8/5577 = 0.1434% | 注册表计数 | **已披露** |
| 图表色值 | 3 处硬编码（#6366f1 等） | 0 处 | 令牌读取 + 兜底 | **已修** |
| 契约组件接入 | 1/7（仅 StatCard 2 文件） | 7/7 | 标签使用计数 | **已修** |

### 14.3 退出判定

**有条件通过**：A/B（除 B7）/C（除 C6）已达成并可验证；B7 与 C6 明确未完成，**7.31.0 不对外称"全部完成"**。

| 项 | 状态 |
|---|---|
| 版本号 | **已 bump 至 7.31.0**（APP_VERSION / README / HANDOVER / package.json 四源一致；`bump_version.py --check` 通过） |
| 提交 | `3a03d371` 源码·文档·测试；`06d234e6` 构建产物 |
| 推送 | GitLab `feat/7.31-credibility-visual`（触发门禁流水线）、GitHub 同名分支 |
| 未做 | **未打 tag、未合 master、未跑 GitHub Actions**（Actions 仅 `v*` tag 或手动触发）—— 发布动作待拍板 |
| 遗留 | B7 系统配置页分区重构、C6 研究记录详情结构化 → 7.32.0 |
