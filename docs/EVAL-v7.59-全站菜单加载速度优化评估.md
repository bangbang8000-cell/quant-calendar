# EVAL-v7.59 全站菜单加载速度优化评估（评估稿 · 待大师拍板）

| 项 | 值 |
|---|---|
| 文档版本 | v7.59（**规划标号**，正式发版号由大师拍板） |
| 日期 | 2026-12-31（GMT+8） |
| 状态 | 评估稿 → 待拍板（未进入 PRD / 编码） |
| 对应文档 | PRD-v7.59-全站菜单加载速度优化.md / DEV-PLAN-v7.59-…md / TEST-PLAN-v7.59-…md（待产出） |
| 基线 | `APP_VERSION=7.58.2`，commit `5818d6d8`，生产双端 health=7.58.2 |
| 同步核验 | 本地 dev/ops 与 gitlab/origin/synology 三端 master 均为 `5818d6d8`；`git fetch` 后 `Already up to date`；dev/ops 工作区干净 |
| 证据目录 | `reports/v7.59/`（gitignored；含 39 页逐页实测 JSON/log、事件循环阻塞堆栈、复现脚本） |

---

## 1. 结论摘要

**现象**：大师人工检查发现一/二级菜单页面加载很慢，部分需 10 余秒。

**一句话根因**：后端为单进程 uvicorn，54 个 `async def` 路由在事件循环中同步执行重计算/外部 HTTP 取数（无 `await`/`to_thread`），任一慢端点（如 `/api/research/*` 的 9–13s、`/api/market/overview` 的 10s 上游取数）会**整体阻塞事件循环**，使同窗口所有并发请求一起等待 10 秒级；前端叠加 N+1 请求扇出（重点跟踪 90 个 API）与串行等待，放大感知延迟。

**修法（按大师 D1/D2 拍板收敛）**：P0 后端事件循环解耦（`asyncio.to_thread`）+ 保持现有新鲜度口径下的热点缓存/并发取数；P1 前端 N+1 收敛、串行改并发与预取；P2 逐页耗时与事件循环健康门禁。

**验收目标（D1）**：39 个二级菜单切页就绪 P95 ≤ 2s、单页 ≤ 3s；后端重活期间 `/api/health` 仍 < 200ms。

---

## 2. 问题复现与证据

### 2.1 生产真实请求日志（已核实，2026-12-31 `ops/logs/app.json.log`，937 条 `[req]`）

按 path 聚合的慢路径（count ≥ 3，按 P95 降序，节选）：

| path | P95 | max | 次数 | phase | 对应菜单（源码核实） |
|---|---|---|---|---|---|
| `/api/market/factor-ic` | 1,064,979ms | 1,064,979ms | 3 | compute | 个股详情弹窗（多页共用） |
| `/api/ai/track` | 18,563ms | 18,563ms | 6 | compute | 智能评估/评估分析、重点跟踪 |
| `/api/research/backtest-lab` | 13,191ms | 13,191ms | 4 | compute | 短线复盘/概览（`shortterm/logic-sentiment.js`） |
| `/api/research/pit-audit` | 10,684ms | 10,684ms | 3 | compute | 同上 |
| `/api/research/attention-resonance` | 10,684ms | 10,684ms | 4 | compute | 同上 |
| `/api/market/overview` | 10,100ms | 10,576ms | 33 | upstream/queue | 首屏/全局行情刷新（`app-logic/market.js`） |
| `/api/dashboard` | 10,006ms | 10,006ms | 11 | compute | 首屏/策略概览/量化日历共识榜 |
| `/api/research/lhb-topology` | 9,977ms | 9,977ms | 3 | compute | 短线复盘/概览 |
| `/api/research/sentiment-pulse` | 9,977ms | 9,977ms | 3 | compute | 短线复盘/概览 |
| `/api/portfolio` | 9,657ms | 9,657ms | 8 | compute | 智能评估/组合持仓、形态匹配 |
| `/api/portfolio/equity_curve` | 7,501ms | 7,501ms | 3 | compute | 智能评估/组合持仓 |
| `/api/shortterm/pools` | 3,718ms | 3,718ms | 6 | compute | 短线复盘/涨停复盘 |

**决定性证据（同毫秒齐慢）**：多个互不相关的端点在同一毫秒完成且耗时几乎完全一致——
`14:31` 窗口 `research/attention-resonance=9978ms`、`sentiment-pulse=9977ms`、`lhb-topology=9977ms`、`pit-audit=9977ms`；
`16:47` 窗口 `pit-audit=10684ms`、`attention-resonance=10684ms`、`backtest-lab=10684ms`；
`18:06`（大师人工检查时段）`backtest-lab=9183ms`、`pit-audit=9183ms`。
这不是各端点各自慢，而是**它们被同一个阻塞的事件循环一起卡住**。

### 2.2 事件循环阻塞现场堆栈（已核实，本地 v7.58.2 复现）

`reports/v7.59/repro_shortterm.log`：打开 `#shortterm/overview` 后 8s、20s、23s 三次 `/api/health` 均 `TimeoutError`，服务完全失去响应。
`reports/v7.59/event_loop_block_stack.log`（faulthandler 18s 周期采样）主线程栈：

```
backend/api/v1/research.py:40 in industry_strength        (async def, 无 await)
backend/industry_strength.py:276 in get_matrix
backend/industry_strength.py:186 in refresh               (串行 for item in codes)
backend/industry_strength.py:151 in fetch_history
backend/data_sources/_fuyao.py:269 in get                 (retries=2)
backend/data_sources/_fuyao.py:132 in _default_transport  (requests.get, timeout=(5,15))
urllib3/util/ssl_.py:415 in ssl_wrap_socket
```

注：本地缺 `data/industry_strength.json` 触发冷刷新；生产有缓存文件（已 stale 但 `load_cache` 直接返回），故生产未触发该同步刷新路径，但**同类同步路径仍存在**（见 §3）。本地评估环境镜像了生产缓存文件后完成 39 页全量测量（`data/` 已 gitignore，未入库）。

### 2.3 全菜单 39 页逐页实测（已核实，本地 v7.58.2，Playwright 真实浏览器）

脚本：`reports/v7.59/menu_perf_probe.py`；口径：点击二级 tab 到 loading 骨架消失 + 核心请求收敛（排除 metrics/analytics 轮询噪音）；数据：`reports/v7.59/baseline_local_clean.json`。
**39 页中位数 943ms，P95 11,894ms，4 页 > 3s**：

| 一级页 | 二级键 | 就绪(ms) | API数 | 网络(ms) | 最慢请求 |
|---|---|---:|---:|---:|---|
| 策略概览 | overview | 875 | 0 | 0 | — |
| 策略概览 | merrill | 994 | 2 | 165 | /api/market/merrill-clock 9ms |
| 策略概览 | market | **5456** | 4 | 4869 | /api/market/quote-summary/000001.SH 4755ms |
| 策略概览 | timing | 1076 | 2 | 256 | /api/timing/matrix 64ms |
| 量化日历 | calendar | 897 | 0 | 0 | — |
| 量化日历 | pool | 1025 | 3 | 338 | /api/view/day/2026-12-31 171ms |
| 量化日历 | consensus | 1172 | 5 | 390 | /api/dashboard 262ms |
| 短线复盘 | overview | **15042** | 0 | 0 | 6 个常驻 loading 面板，15s 超时 |
| 短线复盘 | market-review | **6998** | 4 | 6207 | /api/shortterm/hot-list 5255ms |
| 短线复盘 | ztpool | 1709 | 0 | 0 | — |
| 短线复盘 | lhb | 1300 | 1 | 128 | /api/shortterm/lhb 8ms |
| 短线复盘 | sector | 1076 | 1 | 126 | /api/shortterm/sector-flow 20ms |
| 短线复盘 | intraday | 981 | 1 | 355 | /api/shortterm/intraday 275ms |
| 智能评估 | overview | 871 | 0 | 0 | — |
| 智能评估 | focus | **11894** | **90** | 11200 | /api/focus/stock/601998.SH/pool 10388ms |
| 智能评估 | watchlist | 1331 | 3 | 673 | /api/ai/history 135ms |
| 智能评估 | history | 1169 | 4 | 413 | /api/focus/stock/000088.SZ/pool 86ms |
| 智能评估 | evaluation-analysis | 943 | 1 | 73 | /api/ai/track 11ms |
| 智能评估 | portfolio | 948 | 3 | 373 | /api/portfolio/equity_curve 239ms |
| 智能评估 | chat_history | 1562 | 4 | 871 | /api/focus/stock/000001.SZ/pool 660ms |
| 策略研究 | research-overview | 872 | 0 | 0 | — |
| 策略研究 | quant-research | 1146 | 2 | 103 | /api/strategies 23ms |
| 策略研究 | strategy-workbench | 1004 | 4 | 386 | /api/strategies/multi_factor/lock 111ms |
| 策略研究 | research-history | 912 | 1 | 171 | /api/strategies/research-history 99ms |
| 策略研究 | pattern-lab | 937 | 1 | 81 | /api/pattern/cases 25ms |
| 策略研究 | marketplace | 943 | 2 | 94 | /api/marketplace/items 28ms |
| 运行监控 | status | 801 | 0 | 0 | — |
| 运行监控 | health | 787 | 6 | 44 | /api/reliability/source-health 21ms |
| 运行监控 | schedule | 909 | 1 | 35 | /api/system/health-detail 1ms |
| 运行监控 | usage | 789 | 6 | 44 | /api/ai/fact-check/latest 16ms |
| 运行监控 | guard | 953 | 1 | 40 | /api/ai/fact-check/latest 8ms |
| 运行监控 | datadict | 855 | 1 | 45 | /api/data-dict 4ms |
| 运行监控 | execution | 842 | 6 | 267 | /api/execution/plans 203ms |
| 平台设置 | config | 901 | 0 | 0 | — |
| 平台设置 | autoeval | 830 | 3 | 58 | /api/ai/auto-config 20ms |
| 平台设置 | datasource | 930 | 3 | 61 | /api/market/datasource/status 23ms |
| 平台设置 | user | 835 | 2 | 63 | /api/groups 4ms |
| 平台设置 | notification | 801 | 4 | 92 | /api/alerts/channels 29ms |
| 平台设置 | about | 927 | 0 | 0 | — |

**口径说明**：本地数据量与网络条件优于生产，因此本地 35 页 < 1.5s；生产慢端点（§2.1）在相同代码路径上表现为 10s 级。本地实测的价值是**定位页面→API 扇出与前端真慢页**，生产日志的价值是**证实 10 秒级真实体验**；两者互为补充，不互相替代。

**生产浏览器采样状态（如实记录）**：D3 已授权只读采样，但首次尝试 `POST /api/login` 返回 401（生产管理员口令与本地默认不同；凭据不落盘、不进文档），故**生产侧 39 页浏览器采样暂未执行**，生产侧基线暂以 `[req]` 日志为准。待大师提供生产采样账号口令（运行时环境变量传入、不落盘）后补采修前基线，用于修后同口径对比。

---

## 3. 根因清单

### 主因（已核实）
1. **事件循环同步阻塞**：静态 AST 扫描 `backend/api/v1/*.py` 得 **54 个 `async def` 路由无 `await` 且含同步重调用**（无 `to_thread`），包括 `dashboard.py:32 get_dashboard_overview`、`research.py:85/106/128/193` 五个重计算、`shortterm.py:405 get_overview` 等。生产单进程 uvicorn（`backend/main_new.py:441 uvicorn.run`，无 workers；8 核 / 15GB），任一同步重活阻塞全部请求。
2. **外部数据源串行 + 无有效超时/缓存策略**：`backend/market_data.py:321 get_market_overview` 串行遍历 `INDEX_CONFIG` 逐个调用 `get_index_daily`；`/api/market/overview` 缓存 TTL 仅 10s（`backend/api/v1/market.py:19`），用户切页几乎每次撞冷缓存 → 10s 上游取数（phase=upstream）。`_fuyao.py:139` 默认 `timeout=(5,15)`、`retries=2`，单请求最坏 45s。
3. **前端 N+1 请求扇出**：智能评估/重点跟踪单页触发 **90 个 API**（`focus-view.js` 为每只股票逐个请求 `/api/focus/stock/<code>/pool`），本地单请求 10.4s。

### 放大因子（已核实）
- `backend/api/v1/research.py:193 backtest_lab` 注释自述单次 walkforward 9.6–10.4s（110 万行 DuckDB 面板），且运行在事件循环。
- `backend/api/v1/research.py` 五个端点同时被 `shortterm/logic-sentiment.js` 并发请求 → 一次进入短线复盘/概览即把全站卡住 10s。
- `frontend/js/app-logic/runtime.js` `watch(currentPage)` 中 `system` 页 4 个 `/api/view/*` 用 `for` 循环串行 `await`；admin 再串行 `await` 6 个配置加载。
- 首屏静态 JS 预算 1,400,000 B，当前 1,388,849 B，**余量仅 11,151 B**，新逻辑不能简单加静态模块。

### 架构问题
- 单进程 + `async def` 同步重活：缺少「路由级 CPU/IO 卸载」统一约束。
- 缓存策略碎片化：`cache.py`（L1+L2+单飞）、`ttl_cache.py`、`market_cache.py`、`industry_strength.py` 文件缓存各自为政，同 key 并发合并与陈旧兜底不统一。
- 前端缺少「同源请求批量化」与「页面切换取消在途请求」的统一机制。

### 测试为何没拦住（已核实）
- `tests/test_perf_request_slo.py` 在无真实 `[req]` 行时使用 `SYNTHETIC` 样本集（明确标注 NOT-real-measurement），只验证门禁逻辑；且 `SLOW_PATHS` 仅登记 3 条路径，没有事件循环阻塞检测。
- `tests/test_perf_hot_apis_611.py` 仅覆盖 7 个纯函数 800ms 门禁，不测真实 HTTP 并发与事件循环响应性。
- 现有 E2E（`ui_layout_audit.py`、`layout_overlap_audit.py`）测视觉几何，不测逐页加载耗时。

---

## 4. 改进方案（候选，待拍板后定稿 PRD）

| 优先级 | 方案 | 目标 | 工作量（估） | 风险 |
|---|---|---|---|---|
| P0 | 54 个 `async def` 同步重路由统一 `asyncio.to_thread`（按热路径分批，先 research/dashboard/shortterm/market/analytics） | 消除事件循环整体阻塞，health 在重活期间仍 < 100ms | 中（1–2 天） | 低；需确保线程安全与既有单测 |
| P0 | `/api/market/overview` 指数取数并发化（`ThreadPoolExecutor`），**保持 TTL=10s 不变**，复用现有同 key 单飞避免重复取数 | 冷取数 10s → ≤ 2s（warm ≤ 50ms） | 中 | 不改新鲜度口径；若并发化后仍 >2s，需另行向大师申请调整口径 |
| P0 | `research.py` 五个重计算端点 + `dashboard` 补 TTL/单飞缓存，与 `to_thread` 组合 | 消除 9–13s 同毫秒齐慢 | 中 | 缓存失效语义须与数据版本联动 |
| P1 | 重点跟踪 `/api/focus/stock/<code>/pool` N+1 收敛为批量端点或前端并发受限预取 + 缓存 | 90 API → ≤ 5，5.5–11.9s → ≤ 2s | 中 | 契约变动需兼容旧调用 |
| P1 | `shortterm/hot-list`（5.3s）、`quote-summary`（4.8s）、`pattern/cases` 加超时/缓存/降级 | 单页 ≤ 3s | 中 | 降级文案走 `degraded-copy.js` |
| P1 | `runtime.js` system 页串行 4 views + 6 配置改为 `Promise.all` 并发 | system 域切页再降 0.5–1s | 小 | 无 |
| P2 | 新增 E2E 菜单逐页耗时门禁 + 事件循环健康探针（重活并发 `/api/health` < 200ms） | 防止回归 | 中 | 需 CI 环境稳定 |
| P2 | 首屏预算减负（迁出仅懒加载域消费模块）+ 热门二级页预取 | 首屏可交互提速 | 中 | 预算余量 11KB，需谨慎 |

**明确不做 / 延后（D2 约束）**：不改 `backend/data_tier.py` 分层契约；不调整业务计算口径（回测/因子/IC/评分公式）；**不改缓存 TTL / 数据新鲜度口径，不改降级文案与降级展示口径**；不改 `.env`、不增 uvicorn workers（除非大师拍板，牵涉部署单元变更）。

---

## 5. 影响面与风险

- 前端：`focus-view.js`、`app-logic/runtime.js`、`app-logic/market.js`、`shortterm/logic-sentiment.js` 等；模板改动须同步 `qcState` 接线（静默白屏风险）。
- 后端：`backend/api/v1/{research,dashboard,shortterm,market,analytics}.py`、`backend/cache.py`、`backend/market_data.py`；不得改 `data_tier.py` 契约。
- 门禁：`test_bundle_budget_v534`（首屏 1,400,000 B 只降不升）、`test_frontend_consistency`（qcState 590 键）、`watchlist_surface` / `frontend_components` 指纹、4px 间距、degraded-copy、dist-sync、版本真值。
- 风险：缓存 TTL 延长可能使数据新鲜度下降 → 由大师拍板口径；`to_thread` 后并发线程数上升 → 需观察生产 CPU/内存（8 核 15GB，当前余量 5.7GB）。

---

## 6. 待拍板

已于 2026-12-31 一次问卷问全（D1–D4），答复见 §7。

## 7. 拍板结论

| 编号 | 议题 | 大师选择 | 核实备注 |
|---|---|---|---|
| D1 | 性能验收目标 | **P95 ≤ 2s / 单页 ≤ 3s** | 后端重活期间 `/api/health` < 200ms；39 页逐页同口径实测判定 |
| D2 | 优化范围与数据口径 | **后端解耦 + 缓存并发化，保持现有新鲜度与降级口径不变** | 已据此删除原「TTL 延长 / 后台刷新」方案；`/api/market/overview` 只做并发化 + 单飞复用，TTL 保持 10s |
| D3 | 生产只读采样 | **允许** | 仅 GET 与切页自带 `analytics/page` 埋点；不改业务数据、不重启服务 |
| D4 | 流程边界 | **每节点审核，发版前停** | 评估 → PRD → 开发/测试计划 → 实施 → 全量测试，逐节点交审；测试通过后暂停，版本号由大师拍板 |

## 8. 实施与验收回写

### 8.1 交付范围与最终结论

**结论：D1 目标达成（39 页逐页门禁 PASS）；按 D4 暂停，不发版、不打 tag、不部署。**

| 项 | 修前（基线 7.58.2） | 修后（v7.59 规划，工作区） | 判据 |
|---|---:|---:|---|
| 逐页记录数 | 39 | 78（39 页 × 2 轮） | 39 × rounds |
| 中位数 | 943 ms | 959 ms | — |
| P95 | **11,894 ms** | **1,741 ms** | ≤ 2,000 ms ✅ |
| 单页最大 | **15,042 ms** | **2,181 ms** | ≤ 3,000 ms ✅ |
| > 3s 页数 | 4 | **0** | 0 ✅ |
| timeout | 1 | **0** | 0 ✅ |

证据：`reports/v7.59/baseline_local_clean.json` → `reports/v7.59/after_menu_perf_final.json`、`reports/v7.59/comparison.md`、`reports/v7.59/final_audit_req.json.log`。门禁命令与输出：

```text
./.venv/Scripts/python.exe tests/e2e/menu_perf_gate.py \
  --base-url http://127.0.0.1:8000 \
  --out reports/v7.59/after_menu_perf_final.json --rounds 2
SUMMARY records=78 p95=1741ms max=2181ms timeouts=0
GATE=PASS
```

重点慢页修前→修后（r1）：

| 页面 | 修前 | 修后 r1 | 关键处置 |
|---|---:|---:|---|
| 短线复盘/overview | 15,042 ms（timeout） | 2,181 ms | 60s TTL + 单飞；启动预热 19 端点；`industry-strength` 冷刷新后台单飞 |
| 智能评估/focus | 11,894 ms / 90 API | 1,811 ms / 5 API | 新增 `/api/focus/pool-statuses` 批量端点，N+1 收敛 |
| 短线复盘/market-review | 6,998 ms | 1,029 ms | `market/reviews` 60s 缓存 + 并发汇总；`shortterm/store` 60s 进程内缓存 + `warm_pool_cache` |
| 策略概览/market | 5,456 ms | 1,430 ms | `quote-summary` SWR(60s) + 启动预热；`market/overview` 6 指数并发 + SWR |
| 策略概览/merrill | 994 ms | 1,003 ms | 美林时钟日级缓存纳入启动预热（消除冷取数 7.3s 抖动） |
| 短线复盘/sector | 1,076 ms | 983 ms | 板块资金流 store 缓存纳入启动预热（消除冷取数叠加前端重试） |

### 8.2 被实测推翻 / 修正的假设（逐条留痕）

| # | 原评估假设 | 实测推翻证据 | 修正后口径 |
|---|---|---|---|
| H1 | P0 用 `asyncio.to_thread` 卸载同步重路由即可消除阻塞（§4、§7 D2） | 实施后出现 19–28s 同毫秒齐慢：`/api/shortterm/auction=28860ms`、`hot-list=23797ms`、`sentiment-pulse=23923ms`、`events/flash=18781ms`；本机默认线程池仅 `min(32, cpu+4)=12` 线程，短线概览页并发 17 端点且内部嵌套 `ThreadPoolExecutor`，发生工作线程排队 | 新增 `backend/api/v1/threading_bridge.py`：共享 `ThreadPoolExecutor(max_workers=32, thread_name_prefix='qc-route')`，`@run_in_thread` + `run_sync`；`market.py` / `market_extras.py` 的 `asyncio.to_thread` 全部替换为 `run_sync` |
| H2 | 保持 TTL 数值不变、仅并发化 + 同 key 单飞即可让 `/api/market/overview` 达标（§4、§7 D2） | 并发化后过期同步等待 6 指数上游仍偶发 5.2s，门禁 r2 `策略概览/market=5932ms`（其余 77 页 ≤1730ms，p95=2210ms） | 大师拍板新增 **FR-759-D05 过期后台刷新（SWR）**：TTL 数值不变（10s / 60s），过期先返回上一份结果并后台单飞刷新；**最坏新鲜度滞后 = 原 TTL + 一次刷新耗时**。复用 `backend/cache.py` 单一来源，上次值存 `<key>:swr` |
| H3 | 静态 AST 扫描 54 个同步重 `async def` 路由（§3、§4） | 实施期补扫发现 `shortterm_extras.get_auction`（主线程栈证据指向它阻塞事件循环）、`shortterm.py` 7 个、`pattern.py::list_pattern_cases` 亦为同步重活；`get_auction` 初期遗漏导致 `/api/health` 最高 4,304ms | 扩展 `HEAVY_MARKERS` 后最终 19 个文件 57+ 路由挂 `@run_in_thread`；新增动态回归 `test_auction_does_not_block_event_loop`；`auction_bundle` 4 路上游并发 |
| H4 | 重点跟踪可用前端并发受限预取（≤6）+ 缓存收敛（§4 P1） | 逐股请求即使并发上限 6，公共数据（自选/新池/持仓）仍重复加载 90 次，无法稳定 ≤3s | 改为后端批量端点 `/api/focus/pool-statuses`（公共数据仅加载一次、上限 200、字段与单股端点逐项一致），单页 API 90→5；旧端点保留供弹窗 |
| H5 | 本地环境数据量小，35 页 < 1.5s（§2.3 口径说明） | 本地修前实测 4 页 >3s、P95=11,894ms、1 页 timeout（15,042ms），主因本地缺 `data/industry_strength.json` 触发同步冷刷新及重点跟踪 N+1；并暴露 Vite 打包后 `ReferenceError: require is not defined` | 本地缺缓存场景纳入 `FR-759-D03` 门禁；修复 `state-panel-core.js` / `realtime-lifecycle-core.js` 浏览器优先加载，重建 dist 后 `require is not defined` 计数归零 |
| H6 | 冷启动预热仅覆盖原 3 项 | 服务刚启动、预热未完成时 `短线复盘/market-review=15035ms`、`p95=4126ms` 假红；`quote-summary/000001.SH` 冷取数导致单页 3135ms；最终复核又暴露 `merrill-clock=7335ms`、`sector-flow` 冷取数叠加前端重试 | `backend/warmup.py` 扩展为预热 `quote-summary`、`backtest-lab`、行业矩阵及 19 个端点（原短线概览 16 个 + `merrill-clock` / `sector-flow` / `pattern/cases`），并发上限 6，失败静默；预热通过 ASGI 路由而非直接 import API 层（满足架构边界门禁） |

### 8.3 验收证据与遗留

- **新增专项门禁全绿**：`test_event_loop_responsiveness_v759.py`（3 passed，含静态扫描 + 真 uvicorn 回环 health <200ms + auction 回归）、`test_market_overview_perf_v759.py`（4 passed）、`test_market_overview_swr_v759.py`、`test_focus_pool_statuses_v759.py`（2 passed）、`test_warmup.py`（7 passed）；与 `test_perf_751_e01_overview.py`、`test_cache.py` 联合 30 passed。
- **生产侧**：按 D3 后续选择跳过浏览器采样（401，口令不落盘）；生产侧仅以 `[req]` 日志作基线，修后生产日志复核待后续部署窗口执行，不把本地实测冒充实测生产。
- **全量回归与真红修复**：最终代码前全量 pytest `5678 passed / 9 failed / 6 skipped`（`.workbuddy/tmp/perf_audit/pytest_full_final.log`）。逐条复跑 9 个失败：3 个时序/数据污染类复跑通过；2 个由 `backend/warmup.py` 引入的真红（`test_no_unexempted_reverse_imports`、`test_no_unlisted_silent_except`）已通过 `_asgi_prewarm` 与 `logger.info` 修复；修复后专项门禁 207 passed 全绿。剩余 4 个为环境性失败（8001 端口被 `robot-autotest` 占用 ×3；外部 AI 401 ×1）。详见 `TEST-PLAN-v7.59` §6/§7。
- **SLO 假红处置**：评估期真实 `[req]` 日志触发 `test_perf_request_slo.py` 切换为 real 样本导致假红，已归档为 `logs/app.log.20261231-perf-*`、`logs/app.json.log.20261231-perf-*`（保留现场、并复制到 `reports/v7.59/final_audit_req.*`），重跑前清空当前日志。
- **私有区自检**：`.workbuddy/` 未 `git add`、未写入 docs 与发版制品。

## 9. 生产部署记录

**2027-01-01 10:32 大师授权发版部署，生产双端 7.58.2 → 7.59.0 完成。**

| 项 | 记录 |
|---|---|
| 发版号 | `v7.59.0`（大师拍板；tag 对象 `0fda855d` → commit `6c58384c`） |
| 提交链 | `bca6451f`(A 后端解耦) → `a2cbc3f9`(D 缓存/SWR) → `b368fd19`(U 前端) → `dbd741dc`(T 门禁/文档) → `833a5862`(回填) → `db7db354`(bump) → `8ba55a90`(ruff+B608) → `5bc7fc3d`(store 测试隔离) → `2bacf04c`(sector_flow 隔离) → `6c58384c`(SWR 测试竞态) |
| GitLab | master `#626` success（14 job 全绿）；tag `#629` 阻塞 job 全绿（deploy:manual 未点属预期）；#627/#628 因 GitLab 网关瞬时 502（checkout/upload 阶段）作废重推，取证见 job 5384/5414 日志 |
| GitHub | CI run `53071574481` success；Docker Build & Publish `53071574563` success → GHCR `{7.59.0,7.59,v7.59.0,latest}` |
| 三端一致 | gitlab/origin/synology master=`6c58384c`、tag=`0fda855d` 完全一致；私有区 `git ls-files` 自检 CLEAN |
| 制品 | `git -c core.autocrlf=false archive` LF 规范化，49.72MB / 2022 文件，sha256 `b59eff64b8a4…`，上传后远端 sha256 一致 |
| 部署 | ops(:8000) 备份 `pre-20270101-103136-ops`（747M）；dev(:8001) 备份 `pre-20270101-103212-dev`；`server_upgrade.sh` 自动备份→解包→重启→健康检查→版本校验→写清单 |
| 校验 | `verify_deploy.py` PASS：双端 tracked 1922/1922 diff=0 missing=0；双端 health `7.59.0 ok`、self_check ok=9 warn=1 fail=0；manifest version=7.59.0 tag=v7.59.0 commit=6c58384c sha256=b59eff64 |
| 冒烟 | 重启后 journalctl ERROR/Traceback/CRITICAL 双端=0；`.env` mtime 未变（ops 2026-11-03 / dev 2026-12-02）；首页注入 `v=7.59.0` + `index-Q8hT9Wyk.js`；新路由 `/api/focus/pool-statuses` 在 openapi.json；启动预热完成（`/tmp` 临时包已清理） |

## 10. 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v7.59-draft | 2026-12-31 | 初版：基线同步核验、生产日志慢路径、39 页逐页实测、事件循环阻塞堆栈、候选方案 |
| v7.59-eval | 2026-12-31 | 回填 D1–D4 拍板结论并按 D2 收紧方案；如实记录生产浏览器采样 401 未执行 |
| v7.59-implemented | 2026-12-31 | 第 7 步回写：最终代码门禁 PASS（p95 1741ms / max 2181ms / timeout 0）；逐条登记 H1–H6 被实测推翻的假设与口径修正（共享线程池、SWR、批量端点、19 端点预热、require 修复）；登记全量回归真红修复与环境性遗留；明确本轮不部署 |
| v7.59-deployed | 2027-01-01 | 大师授权发版 v7.59.0 并部署双端：CI 三轮真红修复（ruff/B608、store._pool_mem 测试隔离、SWR 后台线程竞态）后 GitLab #626/#629 全绿、GitHub CI+Docker success；双端 7.59.0 verify PASS（1922/1922 diff=0）；冒烟全绿（详见 §9） |
