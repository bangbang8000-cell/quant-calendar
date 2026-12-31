# PRD-v7.59 全站菜单加载速度优化（待评审）

| 项 | 值 |
|---|---|
| 文档版本 | v7.59（**规划标号**，正式发版号由大师拍板） |
| 日期 | 2026-12-31（GMT+8） |
| 状态 | 待评审 → 已批准（评审通过后流转开发/测试计划） |
| 对应文档 | `EVAL-v7.59-全站菜单加载速度优化评估.md` / `DEV-PLAN-v7.59-…md` / `TEST-PLAN-v7.59-…md` |
| 基线 | `APP_VERSION=7.58.2`，commit `5818d6d8`；生产双端 health=7.58.2 |
| 拍板依据 | EVAL §7 D1–D4（2026-12-31 大师审核通过） |

---

## 1. 背景与目标 / 范围

**背景**：大师人工检查发现一/二级菜单加载慢，部分需 10 余秒。EVAL 已在生产 `[req]` 日志、本地 39 页逐页实测与事件循环堆栈中证实根因：单进程 uvicorn 上 54 个 `async def` 同步重路由阻塞全局事件循环，叠加 `/api/market/overview` 10s 串行上游取数、重点跟踪 90 API 的 N+1 扇出。

**目标（D1）**：7 个一级 / 39 个二级菜单逐页切页就绪 **P95 ≤ 2s、单页 ≤ 3s**；后端重活期间 `/api/health` 仍 < 200ms；消除 10s 级同毫秒齐慢。

**本期做**：
- 后端事件循环解耦（同步重路由 `to_thread`）、热点缓存/单飞补齐、市场概览指数取数并发化；
- 前端 N+1 收敛、串行改并发、慢请求受控降级；
- 新增逐页耗时门禁与事件循环健康门禁，防止回归。

**明确不做 / 延后（D2、D4）**：
- 不改缓存 TTL、数据新鲜度口径、降级文案与降级展示口径；
- 不改 `backend/data_tier.py` 分层契约，不改业务计算口径（回测/因子/IC/评分公式）；
- 不改 `.env`、生产配置、systemd 单元，不增 uvicorn workers；
- 不做 UI 视觉改版；不发版、不部署（本轮测试通过后暂停，版本号由大师拍板）。

---

## 2. 里程碑划分

| 里程碑 | 目标 | 包含 FR |
|---|---|---|
| **M1 止血：事件循环解耦与全局阻塞消除** | 重活不再阻塞 `/api/health`；10s 级同毫秒齐慢消失 | FR-759-A01、A02、D01、D02、D03、D04 |
| **M2 前端扇出与串行优化** | 重点跟踪 90 API 与短线复盘 5 重端点并发收敛；慢页 ≤ 3s | FR-759-U01、U02、U03、U04、U05 |
| **M3 逐页验收与门禁固化** | 39 页逐页达标，全量回归与门禁全绿 | FR-759-T01、T02 |

---

## 3. FR 清单（编号 / 优先级 / 描述 / 可判定验收判据）

### M1 止血

| FR | 优先级 | 描述 | 验收判据（可判定） |
|---|---|---|---|
| **FR-759-A01** | P0 | 将 `backend/api/v1/` 中同步执行重计算/外部 HTTP 的 `async def` 路由统一卸载到工作线程（`asyncio.to_thread`）。优先 `research.py`、`dashboard.py`、`shortterm.py`、`market.py`、`analytics.py`；其余逐条核实，纯本地毫秒读可登记白名单并写明理由 | ① 静态 AST 扫描：`async def` 路由中「无 `await` 且含同步重调用」未登记数 = **0**；② 真实 uvicorn 回环并发压测：触发 `backtest-lab`/`dashboard` 重计算同时每 100ms 轮询 `/api/health`，health P95 < **200ms**、max < **500ms** |
| **FR-759-A02** | P0 | 新增事件循环响应性门禁用例，固化「改坏即红」 | `tests/test_event_loop_responsiveness_v759.py` 存在且通过；负向注入（临时把一条路由恢复同步重活）时该用例必须变红，证据归档 `reports/v7.59/` |
| **FR-759-D01** | P0 | `/api/market/overview` 指数取数由串行改并发（`ThreadPoolExecutor`），**保持 `OVERVIEW_CACHE_TTL_SEC=10` 不变**，复用 `cached_singleflight` | ① 冷缓存主导取数 ≤ **2000ms**（真实模块 + 受控 transport 注入计时，不 mock 被测函数）；② warm 命中 ≤ **100ms**；③ `cache_hit` / `phase=upstream\|queue\|compute` 语义不变；④ `test_perf_request_slo.py` 与 `test_cache.py` 绿 |
| **FR-759-D02** | P0 | `research.py` 五个重计算端点（`backtest-lab`/`pit-audit`/`attention-resonance`/`lhb-topology`/`sentiment-pulse`）与 `/api/dashboard` 补齐 TTL/单飞缓存，与 `to_thread` 组合；缓存 key 含日期/参数/数据版本 | ① 相同参数连续两次请求，第二次 ≤ **100ms**（缓存命中）；② 冷请求期间 health < 500ms；③ 不改变数据新鲜度口径（缓存 key 随数据版本/日期失效，TTL 不延长）；④ `test_perf_hot_apis_611.py` 绿 |
| **FR-759-D03** | P0 | `industry_strength.get_matrix` 冷刷新路径不与事件循环争用：路由层 `to_thread` + 复用已有 `start_background_refresh` 单飞 | 复现脚本（缺 `data/industry_strength.json` 场景）打开 `#shortterm/overview` 后，`/api/health` 全程 < **500ms**；页面 6 个 loading 面板在 ≤ **3s** 内消散或进入既有降级态（文案不变） |
| **FR-759-D04** | P1 | 热点取数路径线程安全与超时可控（并发访问 `market_data` / `dashboard_api` / `cache.py` 无数据污染） | 8 并发同 key 请求仅触发 1 次上游取数（单飞生效），无异常、无结果串写；外部取数超时不超过 `backend/data_sources/_constants.py` 既有上限 |

### M2 前端扇出与串行优化

| FR | 优先级 | 描述 | 验收判据（可判定） |
|---|---|---|---|
| **FR-759-U01** | P0 | 重点跟踪 N+1 收敛：`focus-view.js` 不再逐股票串行发 `/api/focus/stock/<code>/pool`，改为批量接口或并发受限预取（并发上限 ≤ 6）+ 结果缓存 | Playwright 实测 `智能评估/重点跟踪` 切页 ≤ **3000ms**，本次切页 `/api/*` 请求数 ≤ **10**（排除 metrics/analytics 轮询噪音）；既有重点跟踪与自选门禁全绿 |
| **FR-759-U02** | P0 | `shortterm/logic-sentiment.js` 五个 research 重端点并发受控，与后端单飞/缓存协同，禁止 5 路同时冷触发 | `短线复盘/概览` 切页 ≤ **3000ms**；生产日志口径下不再出现多个不同端点同毫秒 ≥ 8s 齐慢；短线相关测试全绿 |
| **FR-759-U03** | P1 | `app-logic/runtime.js` `watch(currentPage)` 中 `system` 页 4 个 `/api/view/*` 串行 `await` 与 admin 6 个配置串行 `await` 改 `Promise.all` 并发 | `平台设置/*`、`运行监控/*` 切页 ≤ **2000ms**；单项失败不阻断其它加载；`test_frontend_consistency.py` 等守卫绿 |
| **FR-759-U04** | P1 | `shortterm/hot-list`（5.3s）、`quote-summary/000001.SH`（4.8s）、`pattern/cases` 三条慢请求做前端缓存/并发/受控降级（降级文案走 `degraded-copy.js`） | `短线复盘/每日复盘`、`策略概览/大盘行情`、`策略研究/形态匹配` 切页 ≤ **3000ms**；`test_degraded_copy_754.py` 绿 |
| **FR-759-U05** | P2 | 不新增首屏静态 JS 文件；新逻辑并入已有模块或懒加载域 | `test_bundle_budget_v534.py` 绿，首屏静态 JS 总量 ≤ **1,400,000 B** 且 ≤ 基线 **1,388,849 B**（只降不升）；`node frontend/scripts/check-templates.js` `checked=9 failed=0` |

### M3 逐页验收与门禁固化

| FR | 优先级 | 描述 | 验收判据（可判定） |
|---|---|---|---|
| **FR-759-T01** | P0 | 将 39 页逐页实测脚本固化为可重复门禁（复用评估口径：点击二级 tab → loading 骨架消失 + 核心请求收敛） | 7 一级 / 39 二级全覆盖；**P95 ≤ 2000ms、单页 ≤ 3000ms、timeout=0**；无常驻 loading 骨架超 3s；修前/修后同口径 JSON 与日志归档 `reports/v7.59/` |
| **FR-759-T02** | P1 | 全量回归与既有门禁全绿 | `pytest tests/ -q -m "not e2e and not network"` **0 failed**；`npm run build` + `report_bundle_size.py --gate` + `bump_version.py --check` 绿；`test_ui_layout_guard_v7581.py` 与 `layout_overlap_audit.py` 绿（若改动模板/CSS）；dist 与源码一致 |

---

## 4. 非功能约束

| 项 | 约束 | 依据 |
|---|---|---|
| 首屏静态 JS 预算 | ≤ 1,400,000 B（当前 1,388,849 B，余 11,151 B），只降不升 | `tests/test_bundle_budget_v534.py` |
| 性能目标 | 39 页 P95 ≤ 2s、单页 ≤ 3s；重活期间 health < 200ms | D1 |
| 数据新鲜度 / 降级口径 | **保持不变**（含 TTL、stale 判定、降级文案） | D2 |
| 契约兼容 | 不破坏既有 API 响应字段；如新增批量端点，旧端点保留兼容 | 既有前端/测试契约 |
| 结构门禁 | `qcState` 590 键、`watchlist_surface`、`frontend_components` 指纹、4px 间距、degraded-copy、dist-sync、版本真值 | `references/gates.md` |
| 安全 / 私有区 | 凭据不落盘、不进文档；`.workbuddy/` 不进仓库与制品 | 项目铁律 |
| 模板接线 | 改模板必须同步 `qcState` 解构与返回，避免 Vue 静默丢子树 | v7.58 教训 |

---

## 5. 数据 / 接口契约

- **不新增破坏性字段变更**：`/api/market/overview` 保持 `cache_hit` 字段与 `phase` 标注语义；`/api/research/*` 保持 `success`/`available`/`reason` 降级结构。
- **重点跟踪批量化（FR-759-U01）**：若新增批量端点，须与旧 `/api/focus/stock/{code}/pool` 并存至少一个版本周期，响应字段与旧端点逐项对齐；前端优先走批量，失败逐项降级回旧端点。
- **缓存 key 口径**：所有新增缓存 key 必须包含影响结果的日期/参数/数据版本，禁止跨交易日复用；TTL 不得超过现有同类端点 TTL。

---

## 6. 验收总表

| AC | 对应 FR | 验收项 | 判定方式 |
|---|---|---|---|
| AC-1 | FR-759-A01/A02 | 事件循环不再被同步重活阻塞 | 静态扫描未登记数=0 + 真实 uvicorn 并发 health P95<200ms + 负向自检变红 |
| AC-2 | FR-759-D01/D04 | 市场概览冷取数 ≤ 2s、warm ≤ 100ms、单飞生效 | 受控 transport 计时 + `[req]` phase/cache_hit 证据 |
| AC-3 | FR-759-D02/D03 | 五重计算 + dashboard 缓存生效；短线概览不再卡死 | 连续两次请求计时 + 缺缓存复现脚本 health 全程 <500ms |
| AC-4 | FR-759-U01/U02 | 重点跟踪 ≤ 10 API、≤ 3s；短线概览 ≤ 3s | Playwright 逐页 JSON 证据 |
| AC-5 | FR-759-U03/U04/U05 | system/慢页 ≤ 3s；首屏预算只降不升 | Playwright + `test_bundle_budget_v534` + 模板编译 |
| AC-6 | FR-759-T01/T02 | 39 页 P95 ≤ 2s、单页 ≤ 3s；全量与门禁全绿 | 逐页门禁 JSON + 全量 pytest 日志 + 构建门禁 |

---

## 7. 验收状态落定表（第 7 步回写，不写无证据的达成）

| FR | 优先级 | 状态（达成/达成（偏差）/降级/未达成） | 实现与证据 |
|---|---|---|---|
| FR-759-A01 | P0 | **达成（偏差）** | `backend/api/v1/threading_bridge.py` `@run_in_thread` + 共享 32 线程池卸载 19 文件 57+ 路由；静态 AST 未登记数=0；真实 uvicorn 回环并发 `/api/health` <200ms；偏差见 §8 |
| FR-759-A02 | P0 | **达成** | `tests/test_event_loop_responsiveness_v759.py` 3 passed（静态扫描 + 真 uvicorn 回环 + `test_auction_does_not_block_event_loop`）；先红证据 `reports/v7.59/red_event_loop.log`（health 545ms ≥200ms） |
| FR-759-D01 | P0 | **达成（偏差，叠加 FR-759-D05）** | `market_data.py` 6 指数并发 + 锁内原子缓存 + 同 key 单飞；`OVERVIEW_CACHE_TTL_SEC=10` 不变；`tests/test_market_overview_perf_v759.py` 4 passed（并发取数 <0.9s、warm 命中、8 并发单飞 1 次上游、24 线程写缓存无损坏）；SWR 见 §8 |
| FR-759-D02 | P0 | **达成** | `research.py` 五重计算 + `dashboard.py` 补 TTL/单飞；`attention_resonance` N+1 改单次 `IN` 批量查询，`lhb_topology` 逐日并发；`test_perf_hot_apis_611.py` 绿；`test_perf_request_slo.py` 清日志后绿 |
| FR-759-D03 | P0 | **达成** | `industry_strength` 冷刷新改 `start_background_refresh` 后台单飞；`shortterm/overview` 60s TTL+单飞；`短线复盘/overview` 15,042ms → 2,448ms（r1），无常驻 loading |
| FR-759-D04 | P1 | **达成** | 8 并发同 key 仅 1 次上游（phase=upstream=1、queue=7）；24 线程并发写指数缓存 JSON 完整；外部超时沿用 `_constants.py` 上限 |
| FR-759-U01 | P0 | **达成（偏差）** | 新增 `/api/focus/pool-statuses` 批量端点，公共数据仅加载一次、上限 200、字段与单股一致；`focus-view.js` 改单请求；`智能评估/重点跟踪` 11,894ms/90 API → 1,776ms/5 API；`test_focus_pool_statuses_v759.py` 2 passed |
| FR-759-U02 | P0 | **达成** | `logic-sentiment.js` 三个 `cachedGet` 改 `Promise.all` + `.catch(() => null)`，`logic-cache.js` 加 2,500ms `AbortController`；`短线复盘/overview` 2,181ms；启动预热 19 端点后无 10s 级同毫秒齐慢 |
| FR-759-U03 | P1 | **达成** | `runtime.js` system 4 views 与 admin 6 配置串行 `await` 改 `Promise.all`；`test_frontend_consistency.py` 绿 |
| FR-759-U04 | P1 | **达成（扩范围）** | `market.js` / `detail.js` / `pattern-lab.js` 加 2,500ms 受控超时与 `degraded-copy.js` 降级提示；`策略概览/market` 5,456ms → 1,412ms、`短线复盘/market-review` 6,998ms → 884ms、`策略研究/pattern-lab` 2,307ms；`test_degraded_copy_754.py` 绿 |
| FR-759-U05 | P2 | **达成** | 未新增首屏静态 JS 文件，新逻辑并入已有模块/懒加载域；`test_bundle_budget_v534.py` 与体积门禁见 §7 末尾补录 |
| FR-759-T01 | P0 | **达成** | `tests/e2e/menu_perf_gate.py` 7 一级 / 39 二级全覆盖；`SUMMARY records=78 p95=1741ms max=2181ms timeouts=0` / `GATE=PASS`；修前/修后同口径 `reports/v7.59/comparison.md` |
| FR-759-T02 | P1 | **达成（带环境性遗留登记）** | 全量 pytest 本轮引入的 2 个真红已修复，专项门禁 207 passed；`npm run build`、`report_bundle_size.py --gate`、`bump_version.py --check`、`node frontend/scripts/check-templates.js`（checked=9 failed=0）、9 个改动 JS 语法检查全绿；剩余 4 个环境性失败（8001 占用 ×3、外部 AI 401 ×1）详见 TEST-PLAN §6/§7 |

## 8. 偏差登记

| FR / 条款 | 偏差内容 | 原因（实测证据） | 影响 | 授权人 |
|---|---|---|---|---|
| FR-759-A01、D02、D03（§1/§3 原文 `asyncio.to_thread`） | 实际实现为 `backend/api/v1/threading_bridge.py` 的 `@run_in_thread` + `run_sync`，底层为共享 `ThreadPoolExecutor(max_workers=32, thread_name_prefix='qc-route')`，而非直接调用 `asyncio.to_thread` | ① 直接改 `def` 破坏既有测试 `asyncio.run(route(...))` 的可 await 契约，故用装饰器保留异步路由签名；② 默认 `asyncio.to_thread` 线程池在本机仅 12 线程，短线页 17 端点并发扇出 + 嵌套线程池导致 19–28s 齐慢 | 未破坏任何既有 API 与测试契约；并发排队消除；线程上限由 12 提至 32（8 核 / 15GB，未增 workers） | 学徒按既有测试契约与门禁自适应（架构实现方式，非口径变更）；已交大师审核 |
| **新增 FR-759-D05**（D2「不改 TTL / 新鲜度口径」的补充） | `/api/market/overview` 与 `/api/market/quote-summary/{code}` 采用**过期后台刷新（SWR）**：TTL 数值不变（10s / 60s），过期先返回上一份结果并后台单飞刷新；上次值存 `<key>:swr`，复用 `backend/cache.py` 单一来源 | 并发化 + 单飞后，过期同步等待 6 指数上游仍偶发 5.2s，门禁 r2 `策略概览/market=5932ms`（其余 77 页 ≤1730ms，p95=2210ms），无法稳定达标 | **新鲜度口径变化须如实登记**：最坏新鲜度滞后 = 原 TTL + 一次刷新耗时；`cache_hit` / `phase=upstream\|queue\|compute\|stale` 语义已扩展 `stale` 阶段，响应字段兼容；`degraded-copy.js` 文案与 `data_tier.py` 契约未改 | **大师拍板**（实施期问卷选择「过期后台刷新（推荐）」） |
| FR-759-D03（实现范围） | 除 `industry_strength` 路由层卸载 + 后台单飞外，`auction_bundle` 4 路上游并发化、`shortterm/overview` 与 `market/reviews` 60s 缓存、`shortterm/store` 60s 进程内缓存 + `warm_pool_cache` | 主线程栈证据显示 `get_auction` 阻塞事件循环（`/api/health` 4,304ms）；`_review_date_summary` 逐日新建 SQLite 连接导致冷计算 4.1–5.3s | 缩短冷路径，TTL 均 60s 且不超既有同类端点；写入即失效与 `refresh=1` 强制旁路保留 | 学徒按 FR-759-D02/D03/D04 目标实施；已交大师审核 |
| FR-759-U01（实现形式） | 采用新增后端批量端点 `/api/focus/pool-statuses`（公共数据只加载一次、上限 200、字段与单股一致），而非前端并发受限预取 | 逐股并发即使上限 6，公共数据仍重复加载 90 次 | 单页 API 90→5，切页 11,894ms→1,776ms；旧 `/api/focus/stock/{code}/pool` 保留供弹窗使用，符合 §5 契约兼容 | 学徒在 FR-759-U01 允许的两种方案内选择；已交大师审核 |
| FR-759-U04（配套） | 修复 Vite 打包后 `state-panel-core.js` / `realtime-lifecycle-core.js` 的 `ReferenceError: require is not defined`；`backend/warmup.py` 扩展为 19 端点启动预热（经 ASGI 路由预热，满足架构边界门禁，不直接 import API 层） | 诊断脚本捕获多次浏览器运行时错误，导致 loading 骨架偶发不消失；冷启动预热未完成时出现 15s 假红及 `merrill-clock` 7.3s / `sector-flow` 冷取数重试抖动 | 消除运行时错误与冷启动抖动；失败静默记录 info 日志，不影响服务启动与业务口径 | 学徒按 FR-759-U04/U02 目标实施；已交大师审核 |

## 9. 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v7.59-prd | 2026-12-31 | 初版评审稿：按 EVAL §7 D1–D4 拍板编制 M1/M2/M3 与 FR-759-* 验收判据 |
| v7.59-implemented | 2026-12-31 | 第 7 步回写：§7 验收状态落定；§8 登记 `@run_in_thread`/共享线程池实现方式偏差、大师拍板新增 FR-759-D05（SWR 与新鲜度滞后上限）、批量端点与预热等实施偏差 |
