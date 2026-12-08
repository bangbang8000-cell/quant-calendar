# 开发计划 — 量化日历 v7.32.0「择时口径统一 · 回测单一引擎 · 结论诚实化」

> **阶段**：七道流程第 4 道（需求 → 评估 → PRD → **开发计划** → 测试计划 → 测试执行 → 文档回写）
> **对应 PRD**：`docs/PRD-7.32.0-择时口径统一与回测可信.md`
> **上游评估**：`docs/EVAL-7.32-8择时策略-现状与改进报告.md`
> **基线**：`APP_VERSION = 7.31.5`（`d6323b2b`），全量测试基线需在 T0 现场取证
> **纪律**：每个任务必须有验收命令；无验收命令的任务不进入本计划。工作量用 S/M/L 标注（S≈半天内，M≈1~2 天，L≈3 天以上），不承诺日历工期。

---

## 0. 执行原则与阶段门

| 原则 | 落地方式 |
|---|---|
| 先拆分再修改 | `backtest.py`（798 行）已登记 `v7.32-T1` 待拆，批次 C 要改它 → **M0 先拆，拆分只做物理移动不改逻辑** |
| 口径单一来源 | §3 口径只在 `cost_model.py` + `backtest_execution.py` 实现一次，其它模块 import，禁止各自写费率 |
| 不静默降级 | 任何"做了但没生效"必须 `warnings` + 布尔标记；`constraint_source` 缺失记 `unknown` 不记 `None` |
| 对拍优先于断言 | 四路径一致性用"同一输入比输出"，不靠各写一套期望值 |
| 破坏性变更单开批次 | 批次 A 可独立上线/回滚；批次 B/C 必须整体发布 |

| 阶段门 | 条件 |
|---|---|
| G0 | T0 基线取证完成（全量测试日志 + 现有回测记录快照） |
| G1 | M0 拆分完成且 `test_module_size_630` 通过、拆分前后对拍一致 |
| G2 | 批次 A（M1）测试全过 + 四路径对拍一致 |
| G3 | 批次 B（M2）测试全过 |
| G4 | 批次 C（M3~M5）测试全过 + 回归无新增失败 |
| G5 | M6 前端与门禁全过 + dist 同步 |
| G6 | M7 文档回写完成 → 版本完成 |

---

## 1. T0 前置准备（编码前必须完成）

| ID | 任务 | 产物 / 验收命令 |
|---|---|---|
| T-732-0-1 | 固化基线：全量测试跑一次并保存日志 | `bash scripts/ci/gate-unit.sh > tmp_732_baseline.log 2>&1`，0 failed |
| T-732-0-2 | 备份运行期数据 | `cp -r data/research_jobs data/backups/v7.32.0-pre/` |
| T-732-0-3 | 快照现有择时/回测记录（用于 `legacy` 标记与对比） | `sqlite3 data/app.db "select type,count(*) from research_experiments group by type"` 存档 |
| T-732-0-4 | 记录"改动前"关键数字作为对照 | 跑 `scripts/diag_7_32/_diag_timing24.py`，保存 `_baseline_732.csv` |
| T-732-0-5 | 建 7 个新测试文件骨架（空用例占位，可被 pytest 收集） | `test_cost_profile_732.py` / `test_execution_constraints_732.py` / `test_timing_reachability_732.py` / `test_timing_engine_732.py` / `test_backtest_caliber_parity_732.py` / `test_universe_wiring_732.py` / `test_backtest_window_732.py` |
| T-732-0-6 | 确认 DWH PIT 字段可得性（`amount` / `suspended` / `is_st`） | 探针脚本输出 3 个布尔值，写入 §5 假设 A1 的验证记录 |

**出口**：基线日志 0 failed；对照 CSV 已存；7 个测试文件可收集；PIT 字段可得性有结论。

---

## 2. M0（v7.32-T1）模块拆分 — 前置重构

> 先拆后改：批次 C 要往 `backtest.py` 里加指标补齐逻辑，若不先拆会二次返工。

### 2.1 任务分解

| ID | 任务 | 文件 |
|---|---|---|
| T-732-0-7 | 抽出 `backtest_metrics.py`：`compute_period_metrics` / `split_insample_outsample` / `sensitivity_analysis` / `overfitting_assessment` / `compute_profit_factor` / `kelly_fraction` / `_sample_months` | `backend/backtest.py` → 新文件 |
| T-732-0-8 | 抽出 `backtest_loader.py`：`parser` 取数、`_resolve_start_date` / `_resolve_end_date` / `_normalize_date` | 同上 |
| T-732-0-9 | `backtest.py` 保留 `BacktestEngine` + `BacktestResult`，改为 import 上面两个模块 | 同上 |
| T-732-0-10 | 拆 `factor_ic.py`：多窗口/衰减取数抽成 `factor_ic_windows.py` | `backend/factor_ic.py` |
| T-732-0-11 | 从 `scripts/module_size_allowlist.py` 移除两条登记 | 该文件 |
| T-732-0-12 | 全仓 import 修正（`from backtest import compute_period_metrics` 等） | `grep -rn "from backtest import"` 全部核对 |

### 2.2 验收命令

```bash
python - <<'PY'
from pathlib import Path
for f in ('backend/backtest.py','backend/factor_ic.py','backend/backtest_metrics.py','backend/backtest_loader.py','backend/factor_ic_windows.py'):
    print(f, len(Path(f).read_text(encoding='utf-8').splitlines()))
PY
# 期望：backtest.py / factor_ic.py ≤ 700；新文件亦 ≤ 700
pytest tests/test_module_size_630.py -q          # 通过
pytest tests/test_backtest*.py -q                # 全绿
```

### 2.3 出口标准

- 两个文件行数 ≤ 700 且已移出 allowlist（反向门禁生效）。
- 拆分前后对同一批回测输入，`total_return / max_drawdown / sharpe_ratio / total_days` 完全一致（物理移动，不改逻辑）。
- `grep -rn "from backtest import" backend/ tests/` 无残留断链。

---

## 3. M1（批次 A）成本与约束底座 — FR-1/2/3

### 3.1 任务分解

| ID | 任务 | 文件 | 工作量 |
|---|---|---|---|
| T-732-1-1 | `CostConfig` 增 `transfer_fee_rate=0.00001`；`TradeCost` 增 `transfer_fee` 字段；`round_trip_rate()` 计入 | `backend/cost_model.py` | S |
| T-732-1-2 | 新增 `CostProfile`（含 `DEFAULT_INITIAL_CAPITAL = 1_000_000`、`profile_version='v1'`、`to_dict()`、`round_trip_rate`） | 同上 | S |
| T-732-1-3 | `ExecutionConfig.cost_model()` 改由 `CostProfile` 构造；滑点默认 0.001→0.0005 | `backend/backtest_execution.py` | S |
| T-732-1-4 | `panel_to_returns_and_prices` 补齐 bar 字段：`prev_close / limit_up / limit_down / suspended / is_st / amount / constraint_source` | 同上 | M |
| T-732-1-5 | 抽 `_enrich_bars(bars)` 公共函数，`load_qfq_bars` 与 `panel_to_returns_and_prices` 共用（单一来源） | 同上 | M |
| T-732-1-6 | `constraint_coverage` 修正：缺 `constraint_source` 记 `'unknown'`；分母 0 返回 0.0；`<1.0` 时 append warning | 同上 | S |
| T-732-1-7 | `credibility_guard` 增硬条件：`constraint_coverage` 缺省或 <1 时不可 `credible=true` | `backend/credibility_guard.py` | S |
| T-732-1-8 | `backtest_holdings` 结果增加 `cost_profile` / `constraint_coverage` / `timing_applied` 字段 | `backend/strategy_sdk/backtest.py` | S |
| T-732-1-9 | `backtest.run_backtest` 默认 `initial_capital` 改用常量 | `backend/backtest.py`（拆分后） | S |
| T-732-1-10 | API 默认 `slippage` 0.001→0.0005，并把 `cost_profile` 透传进响应 | `backend/api/v1/strategy_research_support.py` | S |
| T-732-1-11 | 遗留引擎路径核对：`load_qfq_bars` 走新 `_enrich_bars` 后行为不变 | `backend/backtest.py::run_backtest` | S |
| T-732-1-12 | `CostProfile` 支持 `standard` / `conservative` 两档；API 接受 `cost_profile` 参数 | `backend/cost_model.py`、`api/v1/strategy_research_support.py` | S |

### 3.2 验收命令

```bash
pytest tests/test_cost_profile_732.py -q
pytest tests/test_execution_constraints_732.py -q
pytest tests/test_v724_backtest_execution.py tests/test_backtest_cost_model.py -q

# 关键 AC：一字涨停不可买
python - <<'PY'
import sys; sys.path.insert(0,'backend')
import pandas as pd
from backtest_execution import panel_to_returns_and_prices, run_execution, ExecutionConfig
idx = pd.MultiIndex.from_product([['20260105','20260106'],['600519.SH']], names=['date','symbol'])
panel = pd.DataFrame({'open':[100,110],'high':[101,110],'low':[99,110],'close':[100,110]}, index=idx)
_, prices = panel_to_returns_and_prices(panel)
res = run_execution({'20260105':{'600519.SH':1.0}}, prices, ExecutionConfig())
assert not [t for t in res.trades if t['side']=='buy'], '一字涨停竟成交'
assert res.rejected, '未记录 rejected'
assert res.constraint_coverage <= 1.0
print('OK', res.constraint_coverage, res.warnings)
PY
```

### 3.3 出口标准

- 往返成本 = 0.272%±0.001%，且出现在 `cost_profile` 与页面。
- 一字涨停买入 0 笔且 `rejected` 有记录；一字跌停卖出 0 笔。
- 缺 PIT 字段时 `constraint_coverage < 1.0` 且有 warning；齐全时 == 1.0 且无该 warning。
- 四路径对拍（`test_backtest_caliber_parity_732.py`）逐笔成本差 ≤ 0.01 元。

---

## 4. M2（批次 B）信号与策略 — FR-4/5/6

### 4.1 任务分解

| ID | 任务 | 文件 | 工作量 |
|---|---|---|---|
| T-732-2-1 | `timing_api` 回测路径统一 `use_prev_day_signal=False`；参数默认值改 `False` | `backend/api/v1/timing_api.py` | S |
| T-732-2-2 | `timing/base.py` 明确 `_signal_bar` 双模式语义注释 + 加 `signal_index()` 帮助函数，返回信号 bar 与窗口右界（**为防未来回退埋契约**） | `backend/timing/base.py` | S |
| T-732-2-3 | 海龟族 `_turtle_core` 改用 `signal_index()` 取窗口右界，去掉 `idx` 与 `bar` 双索引 | `backend/timing/strategies.py` | M |
| T-732-2-4 | 支撑位重做：支撑取 `[T-N+1, T-1]` 最低价快照；破位判定用固定快照基准 | 同上 | M |
| T-732-2-5 | 前端"当前信号"文案改"截至今日收盘，次日开盘执行" | `frontend/js/components/overlay-radar.js` | S |
| T-732-2-6 | 8 策略可达性用例（构造必然触发序列） | `tests/test_timing_reachability_732.py` | M |
| T-732-2-7 | 改写 `test_timing_uses_prev_day_signal`：断言"模式"而非"回测口径" | `tests/test_timing_v75.py` | S |

### 4.2 验收命令

```bash
pytest tests/test_timing_reachability_732.py -q
pytest tests/test_timing_v75.py tests/test_timing_api_v75.py -q

# 关键 AC：切口径后海龟族必须有信号 (真实数据)
python scripts/diag_7_32/_verify_caliber.py
# 期望：turtle / low_turtle / turtle_plus 在 T收盘判列 > 0
```

### 4.3 出口标准

- 8 策略各有可达性用例，且把任一策略临时改回恒 `hold` 时对应用例必失败。
- 海龟族在 24 只 × 462 日上信号数 > 0；支撑位卖出 > 10 次、平均仓位 ∈ (0.2, 0.9)。
- 布林带 / RSI 信号数与改动前差异 ≤ 1 个/标的（信号 bar 位移的边界差；超过 1 个说明误伤）。

---

## 5. M3（批次 C-1）引擎统一 — FR-7/8

### 5.1 任务分解

| ID | 任务 | 文件 | 工作量 |
|---|---|---|---|
| T-732-3-1 | 新增 `timing/api_bridge.py::build_holdings_from_points()`：买卖点 → 逐日目标仓位矩阵 → 持仓矩阵 | 新文件 | M |
| T-732-3-2 | `timing_evaluate` 改走 `backtest_holdings(prices=...)`，删除 `_simple_performance` | `backend/api/v1/timing_api.py` | M |
| T-732-3-3 | `/timing/matrix` 同步改走引擎（每标的单策略，持仓 = 单一权重序列） | 同上 | M |
| T-732-3-4 | `backtest_holdings` 的 `if prices:` 分支把 `timing_exposure` 乘进 `signal_weights`；无法应用时置 `timing_applied=false` + warning | `backend/strategy_sdk/backtest.py` | M |
| T-732-3-5 | 择时域搬进 `research_worker` 子进程（避免 18 个月回测阻塞事件循环） | `backend/research_worker.py`、`api/v1/timing_api.py` | M |
| T-732-3-6 | 择时引擎一致性用例：择时接口结果 vs 直接调 `backtest_holdings` 逐字段一致 | `tests/test_timing_engine_732.py` | M |

### 5.2 验收命令

```bash
grep -rn "_simple_performance" backend/ | wc -l    # 期望 0
pytest tests/test_timing_engine_732.py -q
pytest tests/test_timing_v75.py tests/test_timing_matrix_v713.py -q
```

### 5.3 出口标准

- `_simple_performance` 全仓无引用。
- 择时结果 `execution_mode == "T+1_open"`，含 `cost_profile` / `credibility` / `timing_applied`。
- 顺势宝 24 只样本净收益落在 −2.0% ~ −4.0%（不再是 +0.73%）。
- 传/不传 exposure 结果不同；被忽略时 `timing_applied=false` 且 warning 非空。

---

## 6. M4（批次 C-2）窗口与池 — FR-9/10

### 6.1 任务分解

| ID | 任务 | 文件 | 工作量 |
|---|---|---|---|
| T-732-4-1 | `StrategyContext` 增 `universe` 字段；`panel()` 缺省取 `ctx.universe` | `backend/strategy_sdk/base.py` | S |
| T-732-4-2 | `run_backtest_impl` 解析 `universe_source/universe_codes/index_code` 为代码列表并注入 ctx；回显 `universe_source_used` | `backend/api/v1/strategy_research_support.py` | M |
| T-732-4-3 | 16 个 builtin 策略：`ctx.panel(...)` 补 `universe=` 或统一走 ctx 缺省 | `strategy_sdk/builtin/*.py` | M |
| T-732-4-4 | 取数窗口改由请求区间驱动：新增 `warmup_days` 声明，`start = max(请求起始, as_of - warmup)` | `base.py` + 16 个 builtin | L |
| T-732-4-5 | 样本门槛前置：<18 个月或 <360 日 → 422 + 差额；`directional_only` 降级开关 | `strategy_research*.py` | M |
| T-732-4-6 | 窗口一致性用例 + universe 接线用例 | `test_backtest_window_732.py` / `test_universe_wiring_732.py` | M |

### 6.2 验收命令

```bash
pytest tests/test_universe_wiring_732.py tests/test_backtest_window_732.py -q

# 关键 AC：选股范围参数生效
python - <<'PY'
import sys; sys.path.insert(0,'backend')
from strategy_sdk.registry import registry
from strategy_sdk.base import StrategyContext
from strategy_sdk.data_portal import RealDataPortal
st = registry.get('multi_factor')
p = st.validate_params({'universe_source':'universe','universe_codes':'600519.SH,000001.SZ','top_n':5})
ctx = StrategyContext(portal=RealDataPortal(), params=p, as_of='2026-11-28',
                      universe=['600519.SH','000001.SZ'])
h = st.generate_signals(ctx)
assert set(h.columns) == {'600519.SH','000001.SZ'}, h.columns
print('OK', list(h.columns), len(h))
PY
```

### 6.3 出口标准

- `universe_codes` 传入即生效；16 个策略在真实数据下均返回非空持仓。
- 请求 18 个月 → `sample_months ≥ 18`、`total_days ≥ 360`；请求 6 个月 → 422 且说明差额。
- 结果 JSON 含 `universe_source_used` / `universe_codes_used` / `warmup_days`。

---

## 7. M5（批次 C-3）结论诚实化 — FR-11/12

### 7.1 任务分解

| ID | 任务 | 文件 | 工作量 |
|---|---|---|---|
| T-732-5-1 | 参数敏感性改真实重跑：注入 `evaluate(pct)` 回调；算不出则 `available=false` | `backend/backtest_metrics.py`（拆分后） | M |
| T-732-5-2 | T+1 路径补齐 `insample/outsample`、`profit_factor`、`kelly_suggestion`、`monthly_returns` | `backend/strategy_sdk/backtest.py` | M |
| T-732-5-3 | 默认挂 000300 基准（`benchmark.attach_benchmark`），失败不阻塞但记 warning | 同上 | S |
| T-732-5-4 | `/timing/matrix` 增加 `bullish_exposure`（hold 不计入）与 `no_signal_count`；保留 `avg_exposure` 但改为标注含义 | `backend/api/v1/timing_api.py` | M |
| T-732-5-5 | 前端矩阵增"看多仓位 / 无信号数"两列；图例说明 | `frontend/js/components/overlay-radar.js` | M |
| T-732-5-6 | 样本不足改输入校验 + `directional_only` 前端横幅 | `strategy_research*.py` + `research/view-part2.js` | M |
| T-732-5-7 | 回测结果区展示 `cost_profile` 7 项 + `constraint_coverage` | `research/view-part2.js` | M |

### 7.2 验收命令

```bash
pytest tests/test_backtest_caliber_732.py -q
pytest tests/test_v724_backtest_metrics.py tests/test_v724_credibility_guard.py -q
python scripts/check_research_style.py     # 研究域样式门禁
```

### 7.3 出口标准

- 敏感性 `variants` 中 ≥2 个值与 base 不同，或 `available=false` + 原因。
- T+1 路径 5 个字段非 `null`。
- 3 个海龟策略矩阵"看多仓位"≠100%、"无信号数"= 标的数。
- 不足样本请求返回 422，不写 `research_experiments`。

---

## 8. M6 前端与门禁

| ID | 任务 | 文件 | 验收 |
|---|---|---|---|
| T-732-6-1 | 矩阵两列 + 口径展示 + 文案 | `overlay-radar.js`、`view-part2.js` | 静态测试 + 浏览器核对 |
| T-732-6-2 | 前端构建（**用 `npm run build:direct`**，本机 `npm run build` 会报 vite 不是内部命令） | `frontend` | `bash scripts/ci/build-frontend.sh` |
| T-732-6-3 | dist 同步提交 | `frontend/dist` | `bash scripts/ci/gate-dist-sync.sh` |
| T-732-6-4 | 新增测试文件接入 CI | `.github/workflows/ci.yml`（若需显式列名） | CI 收集到 7 个新文件 |
| T-732-6-5 | 五维审计与结构门禁 | — | `python scripts/five_dim_audit.py`、`gate-lint`、`gate-pit`、`gate-rbac` 全过 |

---

## 9. M7 文档回写

| ID | 任务 | 文件 |
|---|---|---|
| T-732-7-1 | `ACCEPTANCE-v7.5.0.md`：FR-7.5-1 的 ✅ 改实际状态 + 修订记录 | `docs/ACCEPTANCE-v7.5.0.md` |
| T-732-7-2 | wiki §指标定义纳入 §3 全部口径 | `docs/wiki/07-回测与审计.md` |
| T-732-7-3 | 版本表新增 7.32.0 | `README.md` |
| T-732-7-4 | 本计划回写"实际完成 / 偏差原因" | 本文件 |
| T-732-7-5 | 测试计划回写实测结果与遗留缺陷 | `docs/TEST-PLAN-7.32.0.md` |
| T-732-7-6 | 评估报告回写被实测推翻的假设（如"只需改窗口算术"→ 已被口径切换取代） | `docs/EVAL-7.32-...md` |

---

## 10. 任务依赖图与关键路径

```
T0 基线
 └─ M0 拆分 (T1) ──────────────┐
                                ├─ M3 引擎统一 ─ M5 诚实化 ─ M6 前端 ─ M7 回写
 M1 成本与约束 ─┬─ M2 信号策略 ─┘
                └──────────────┘（M2 的测量依赖 M1 的成本档案）
```

**关键路径**：T0 → M0 → M1 → M2 → M3 → M5 → M6 → M7。
**可并行**：M1 与 M2 的任务 2-1/2-2/2-3 可并行；M4 可在 M3 收尾时并行开工（仅依赖 M0）。

---

## 11. 风险与应对（开发侧）

| 风险 | 触发信号 | 应对 |
|---|---|---|
| 拆分引入回归 | 拆分后 `test_backtest*` 有失败 | 拆分只允许移动，不改逻辑；失败即回退单文件 |
| 窗口拉长导致回测超时 | 单次回测 > 120s | M3-3-5 先搬子进程；仍超则加"分批取数" |
| `universe` 接通后暴露新缺陷 | 冒烟出现异常策略 | 冒烟结果先落"基线不达标清单"，不在本版修全部 |
| 约束生效后大量 `rejected` | 成交数骤降 | 用 `rejected` 明细解释，不调宽约束来"让它好看" |
| 数字普遍变差被当成 bug | 验收时有人报"回归" | 发布说明首条声明（PRD §2） |

---

## 附录 B：执行结果与偏差（2026-12-08 实际完成，非计划）

### B.1 任务完成情况

| 任务 | 状态 | 证据 |
|---|---|---|
| M0 拆分（v7.32-T1） | ✅ | `backend/backtest.py` 798 → **516** 行；`factor_ic.py` 707 → **464** 行；新增 `backtest_metrics.py`(294) / `backtest_loader.py`(101) / `factor_ic_windows.py`(293)；`scripts/module_size_allowlist.py` 两条例目已移除 |
| M1 成本与约束（FR-1/2/3） | ✅ | `cost_model.py` 增 `transfer_fee_rate` + `CostProfile`(standard/conservative)；`panel_to_returns_and_prices` 补齐 `prev_close/limit_up/limit_down/constraint_source`；一字涨停日买入由「1 笔 / 9000 股」变为 **0 笔**（`_verify_constraints.py` 复跑） |
| M2 信号口径与策略修复（FR-4/5/6） | ✅ | `timing/base.py::signal_pos` 成为唯一信号位置来源；支撑位重做为闭合窗口快照 + 固定破位阈值；8 策略默认 `use_prev_day_signal=False` |
| M3 引擎统一（FR-7/8） | ✅ | `timing/api_bridge.py` 新增；`_simple_performance` 已删除；`timing_exposure` 上移到 `backtest_holdings` 入口并回显 `timing_applied` |
| M4 窗口与池（FR-9/10/12） | ✅ | `StrategyContext` 增 `universe/start`；`panel()` 取 `min(策略窗口, 请求起点)`；`resolve_universe` 解析 `universe_codes`；`sample_gate` 前置门禁 |
| M5 结论诚实化（FR-11） | ✅ | T+1 路径补齐 sortino/盈亏比/Kelly/月度/样本内外/真实敏感性；降级路径去掉 `base*(1+pct)` 线性伪造；矩阵增 `bullish_count/no_signal_count/bullish_pct` |
| M6 门禁 | ⚠️ 部分 | 模块体积门禁 ✅、bundle 体积 ✅、dist 已重建 ✅；`gate-lint.sh` **未执行**（本机缺 `ruff`）；全量 `gate-unit.sh`（509 文件 + 覆盖率）**未跑完**，见 B.3 |
| M7 文档回写 | ✅ | 本附录 + TEST-PLAN §执行结果 + `ACCEPTANCE-v7.5.0.md` FR-7.5-1 改判 |

### B.2 验收命令与结果

```bash
# 范围回归（v7.32 影响面 53 文件 + 6 个新文件）
.venv/Scripts/python.exe -m pytest <53 files + 6 new> -q -m "not e2e and not network"
# → 683 passed, 73 warnings in 120.26s      （基线 601 passed / 285.21s）

# 模块体积门禁（反向：拆分后不得再超 700 行）
.venv/Scripts/python.exe -m pytest tests/test_module_size_630.py -q
# → 3 passed

# 前端包体门禁
bash scripts/ci/gate-bundle.sh
# → ✓ 全部体积阈值通过（entry raw=833.5KB / gzip=227.9KB）
```

### B.3 偏差（与计划的差异，全部为有意决策）

| # | 计划 | 实际 | 原因 |
|---|---|---|---|
| 1 | T0 建 7 个空测试骨架 | **未建空文件**，各里程碑直接写真实用例（6 个文件 / 81 条） | 空骨架会让人误以为"已覆盖"，而实际什么都没断言 —— 与 FR-11 的诚实化目标相反 |
| 2 | 全量 `gate-unit.sh` 做 T0 基线 | 改用**影响面 53 文件 / 601 用例**做基线 | 全量 509 文件 + `--cov` 本机 13 分钟只跑到 5%（推算 4 小时以上），无法支撑迭代；全量留给 CI。**这条必须记明：本版未跑全量覆盖率门禁** |
| 3 | M3「择时评估搬子进程」 | 改为**端点同步化**（`async def` → `def`，交 FastAPI 线程池） | 子进程要序列化 DataFrame + registry，且请求照样挂 4 秒；线程池解决"阻塞事件循环"这一直接问题时成本低一个数量级 |
| 4 | FR-12「窗口不足则 422」 | **起点不足 422，末端不足只披露** `data_lag_days` | 行情源天然滞后 T+1~两周，若末端也 422，则每一次默认区间回测都会被拒 → 自造假红灯 |
| 5 | D2 信号状态机 | 未做（按 PRD 非目标推 7.33），只补显示口径 `is_no_signal/is_bullish` | `hold` 与 `buy` 仓位同值 1.0 的问题，用两列披露即可消除误读；改状态机会牵动 overlay 契约与前端全部单元格 |

### B.4 未完成项（明确不宣称已完成）

1. **全量单测与覆盖率门禁**未在本机执行（见 B.3-2）。
2. **`gate-lint.sh`** 未执行：本机 `ruff` 未安装。已用 AST 扫描替代（未发现未使用导入；re-export 项均带 `# noqa: F401`）。
3. **页面肉眼验证**：前端口径行（费用逐项 + 往返成本）与矩阵"看多/无信号"两列已改并重建 dist，但**未做真实浏览器截图**；现有断言为源码级 + 接口字段级。
4. **D3 全市场 PIT 池**未做（按 PRD 推 7.34），`universe_source=index` 当前明确 422。
