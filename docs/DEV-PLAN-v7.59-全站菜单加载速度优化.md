# DEV-PLAN-v7.59 全站菜单加载速度优化（待评审）

| 项 | 值 |
|---|---|
| 文档版本 | v7.59（规划标号，正式发版号由大师拍板） |
| 日期 | 2026-12-31（GMT+8） |
| 状态 | 待评审 → 实施中 → 已完成 |
| 对应文档 | `EVAL-v7.59-全站菜单加载速度优化评估.md` / `PRD-v7.59-全站菜单加载速度优化.md` / `TEST-PLAN-v7.59-…md` |
| 基线 | `APP_VERSION=7.58.2`，commit `5818d6d8`；本地/ops/三端 master 一致，生产双端 health=7.58.2 |

---

## 1. 基线同步记录

| 项 | 核实结果 |
|---|---|
| 本地 `quant-calendar-dev` | 干净，`5818d6d8`；`git fetch gitlab/origin/synology master` 后均 `Already up to date` |
| 本地 `quant-calendar-ops` | 干净，`5818d6d8`（只读副本，ff-only） |
| 三端 master | gitlab / origin / synology = `5818d6d8`；最近 tag `v7.58.2` |
| 生产基线 | `ssh ubuntu` 双端 `/api/health` = `7.58.2` |
| 首屏预算 | 1,388,849 / 1,400,000 B（余 11,151 B） |
| 评估证据 | `reports/v7.59/`（gitignored）：生产日志慢路径、39 页逐页实测、事件循环阻塞堆栈 |

---

## 2. 里程碑与门禁

| 里程碑 | 完成判据（对应 PRD） | 验收命令 |
|---|---|---|
| **M1 止血** | AC-1/AC-2/AC-3；静态未登记同步路由=0；重活期间 health P95<200ms；市场概览冷≤2s/warm≤100ms；5 重计算+dashboard 缓存命中≤100ms | `PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_event_loop_responsiveness_v759.py tests/test_perf_request_slo.py tests/test_perf_hot_apis_611.py -q` |
| **M2 前端** | AC-4/AC-5；重点跟踪 ≤10 API & ≤3s；短线概览 ≤3s；system/慢页 ≤3s；首屏预算只降不升 | `PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_bundle_budget_v534.py tests/test_frontend_consistency.py tests/test_degraded_copy_754.py -q` + `node frontend/scripts/check-templates.js` |
| **M3 门禁与全量** | AC-6；39 页 P95≤2s/单页≤3s/timeout=0；全量 0 failed；构建与版本真值绿 | `PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/ -q -m "not e2e and not network"` + `cd frontend && npm run build` + `scripts/report_bundle_size.py --gate` + `scripts/bump_version.py --check` |

---

## 3. WBS 表（T0–T3）

| 编号 | 任务 | 改动文件 | 验收命令 | 估算 | 依赖 |
|---|---|---|---|---|---|
| **T0.1** | 固定修前证据：39 页基线 JSON、生产日志慢路径摘要、事件循环阻塞堆栈；归档本地评估产生的 `logs/app.json.log`（避免 SLO 假红） | `reports/v7.59/`（gitignored）、`logs/app.json.log.*` | `ls -la reports/v7.59/`；`git status --short` 为空 | 0.5h | — |
| **T0.2** | 先红用例：编写事件循环响应性用例与 39 页耗时门禁脚本，确认在 7.58.2 基线上变红 | `tests/test_event_loop_responsiveness_v759.py`、`tests/e2e/menu_perf_gate.py` | 两条用例在基线上失败并输出证据到 `reports/v7.59/` | 2h | T0.1 |
| **T1.1** | 静态盘点 54 个同步重路由，按优先级分批 `asyncio.to_thread`（先 `research.py`/`dashboard.py`/`shortterm.py`/`market.py`/`analytics.py`，再其余）；纯本地毫秒读逐条登记白名单理由 | `backend/api/v1/*.py` | AST 扫描未登记数=0；`pytest tests/test_event_loop_responsiveness_v759.py -q` | 4h | T0.2 |
| **T1.2** | `/api/market/overview` 指数取数并发化（ThreadPoolExecutor），保持 `OVERVIEW_CACHE_TTL_SEC=10` 与 `cached_singleflight` 语义；受控 transport 计时用例 | `backend/market_data.py`、`backend/api/v1/market.py`、`tests/test_market_overview_perf_v759.py` | `pytest tests/test_market_overview_perf_v759.py tests/test_perf_request_slo.py -q` | 3h | T1.1 |
| **T1.3** | 5 个 research 重计算 + `/api/dashboard` 补 TTL/单飞缓存（key 含日期/参数/数据版本，TTL 不超现同类）；`industry_strength` 路由层 `to_thread` + 复用后台刷新单飞 | `backend/api/v1/research.py`、`backend/api/v1/dashboard.py`、`backend/industry_strength.py`、`backend/ttl_cache.py`（如需单飞） | `pytest tests/test_event_loop_responsiveness_v759.py tests/test_perf_hot_apis_611.py -q` + 缺缓存复现脚本 health<500ms | 4h | T1.1 |
| **T1.4** | 热点并发线程安全：8 并发同 key 单飞仅 1 次上游；超时不超既有 `_constants.py` 上限 | `backend/cache.py`、`backend/market_data.py`（如需）、`tests/test_hot_concurrency_v759.py` | `pytest tests/test_hot_concurrency_v759.py tests/test_cache.py -q` | 2h | T1.2/T1.3 |
| **T2.1** | 重点跟踪 N+1 收敛：批量端点（与旧端点并存兼容）或前端并发受限预取（≤6）+ 缓存 | `backend/api/v1/focus.py`（如需）、`frontend/js/components/focus-view.js`、对应测试 | Playwright 实测重点跟踪 ≤10 API & ≤3s；`pytest tests/test_focus*.py -q` | 3h | T1.1 |
| **T2.2** | `shortterm/logic-sentiment.js` 五个 research 重端点并发受控（防 5 路同时冷触发） | `frontend/js/components/shortterm/logic-sentiment.js` | Playwright 实测短线复盘/概览 ≤3s；无 10s 级同毫秒齐慢 | 2h | T1.3 |
| **T2.3** | `runtime.js` system 页 4 views + 6 配置串行改 `Promise.all` 并发，单项失败不阻断 | `frontend/js/app-logic/runtime.js` | Playwright 实测 `平台设置/*` ≤2s；`pytest tests/test_frontend_consistency.py -q` | 1.5h | T1.1 |
| **T2.4** | `shortterm/hot-list`、`quote-summary`、`pattern/cases` 前端缓存/并发/受控降级（文案走 `degraded-copy.js`） | `frontend/js/components/shortterm/logic-sentiment.js`、`frontend/js/app-logic/market.js`、`frontend/js/components/pattern-lab.js` | Playwright 实测三页 ≤3s；`pytest tests/test_degraded_copy_754.py -q` | 2.5h | T2.2 |
| **T2.5** | 前端构建与模板/预算门禁；dist 重建入库 | `frontend/dist/**` | `node frontend/scripts/check-templates.js`（checked=9 failed=0）；`cd frontend && npm run build`；`scripts/report_bundle_size.py --gate` | 1h | T2.1–T2.4 |
| **T3.1** | 39 页逐页门禁化（7 一级 / 39 二级，P95≤2s、单页≤3s、timeout=0），归档修后 JSON | `tests/e2e/menu_perf_gate.py`、`reports/v7.59/` | `PYTHONPATH= ./.venv/Scripts/python.exe tests/e2e/menu_perf_gate.py --base-url http://127.0.0.1:8000 --out reports/v7.59/after.json` | 2h | T2.5 |
| **T3.2** | 全量回归 + 门禁汇总，证据归档 | `reports/v7.59/` | `pytest tests/ -q -m "not e2e and not network"` 0 failed；`bump_version.py --check` 绿；`test_ui_layout_guard_v7581.py` 绿 | 2h | T3.1 |

---

## 4. 实施纪律

1. **先红后绿**：T0.2 的先红输出必须归档 `reports/v7.59/`；禁止无证据声称先红。
2. **提交拆分**：功能提交按「A 后端事件循环 / D 缓存与热点 / U 前端扇出 / T 门禁」分笔；A04 指纹类门禁对 `HEAD^..HEAD` 检查，**不得**把白名单/登记与模板改动塞进同一笔。
3. **不得改的门禁**：首屏 1,400,000 B 只降不升；`qcState` 590 键、watchlist_surface、frontend_components 指纹、4px 间距、degraded-copy、版本真值。若确需登记黄金/计数变更，必须写明 FR 与理由并在 PRD 偏差登记。
4. **模板接线**：改模板必须同步 `qcState` 解构与返回（Vue 静默丢子树风险）；改模板必跑 `check-templates.js`。
5. **口径约束（D2）**：不改缓存 TTL、新鲜度、降级文案；不改业务计算口径；不改 `.env`、`data_tier.py`、workers。
6. **私有区约束**：`.workbuddy/` 永不 `git add`，不写进 `docs/` 与发版制品；脚本与证据放在 `reports/v7.59/`（gitignored）。

---

## 5. 版本 / 发布 / 部署约束

- **本轮不 bump、不打 tag、不发镜像、不部署**（D4：测试通过后暂停，发版号由大师拍板）。
- 构建产物 `frontend/dist` 必须与源码一致并入库（CI dist-sync 门禁）；element-plus 与 lock 一致，必要时 `npm ci` 后重建。
- 后续若获授权发版/部署：只在 `quant-calendar-dev` 执行；打包用 `git -c core.autocrlf=false archive` 且禁入 `.env`/`data`/`logs`/`node_modules`/`.venv`；生产 ubuntu 目录 `.git` 不可信，**禁止 `git reset/checkout`**；线上版本以 `DEPLOY_MANIFEST.json` + `/api/health` 为准。

---

## 6. 实际完成回写表

> 按大师 2026-12-31 拍板，已在 `quant-calendar-dev` 按 A/D/U/T 分笔提交（A `bca6451f` / D `a2cbc3f9` / U `b368fd19` / T `dbd741dc`）；**未 bump、未打 tag、未发镜像、未部署**。

| WBS | 状态 | 完成日期 | 提交号 | 偏差与原因 |
|---|---|---|---|---|
| T0.1 | 完成 | 2026-12-31 | 随 T `dbd741dc`（证据 gitignored） | `reports/v7.59/` 固化修前 39 页 JSON/log、生产日志慢路径、事件循环阻塞堆栈；评估期日志归档为 `logs/app.log.20261231-perf-*`、`logs/app.json.log.20261231-perf-*` 避免 SLO 假红 |
| T0.2 | 完成 | 2026-12-31 | T `dbd741dc` | `tests/test_event_loop_responsiveness_v759.py` 先红成立（注入 600ms 同步耗时后 `/api/health` 545ms ≥ 200ms），`tests/e2e/menu_perf_gate.py` 修前 39 页 P95=11,894ms / max=15,042ms / timeout=1；证据 `reports/v7.59/red_event_loop.log`、`red_summary.md` |
| T1.1 | 完成（偏差） | 2026-12-31 | A `bca6451f` | 19 个文件 57+ 路由挂 `@run_in_thread`（`backend/api/v1/threading_bridge.py`），而非原计划 `asyncio.to_thread`：既保留 `asyncio.run(route(...))` 既有测试契约，又用共享 32 线程池消除默认 12 线程排队；静态扫描未登记数=0，动态门禁 3 passed |
| T1.2 | 完成（偏差） | 2026-12-31 | D `a2cbc3f9` | `market_data.py` 6 指数并发（8 线程上限）、缓存锁内原子替换、`get_index_daily` 同 key 单飞、`_get_mock_data` 改局部 `RandomState`；`market.py` TTL 10s 不变 + 大师拍板新增 SWR（FR-759-D05）；`test_market_overview_perf_v759.py` 4 passed、`test_market_overview_swr_v759.py` 通过 |
| T1.3 | 完成（扩范围） | 2026-12-31 | D `a2cbc3f9` | `research.py` 五重计算 TTL/单飞 + `attention_resonance` N+1 批量查询 + `lhb_topology` 逐日并发、`dashboard.py` 复用 `analyzer._cache_ttl`、`industry_strength` 冷刷新后台单飞；扩及 `shortterm/overview`、`market/reviews`、`quote-summary`、`hot-list`、`anomaly`、`events/flash`、`auction_bundle` 4 路并发、`shortterm/store` 60s 内存缓存；均不改 `data_tier.py` |
| T1.4 | 完成 | 2026-12-31 | D `a2cbc3f9` + T `dbd741dc` | 8 并发同 key 仅 1 次上游；24 线程并发写指数缓存 JSON 无损坏；`test_market_overview_perf_v759.py` 与 `test_event_loop_responsiveness_v759.py` 全绿；`_save_cache` 静默 `pass` 改 `logger.warning` 过 `test_silent_except_630.py` |
| T2.1 | 完成（偏差） | 2026-12-31 | U `b368fd19` | 新增批量端点 `/api/focus/pool-statuses`（上限 200，公共数据只加载一次，字段与单股一致），`focus-view.js` 单请求替代 N+1；`ai/focus` 切页 11,894ms/90 API → 1,811ms/5 API；`test_focus_pool_statuses_v759.py` 2 passed |
| T2.2 | 完成 | 2026-12-31 | D `a2cbc3f9` + U `b368fd19` | `logic-sentiment.js` 三个 `cachedGet` 从串行改 `Promise.all` + `.catch(() => null)`；`logic-cache.js` 加 2,500ms `AbortController` 受控超时；`短线复盘/overview` 15,042ms → 2,181ms |
| T2.3 | 完成 | 2026-12-31 | U `b368fd19` | `runtime.js` system 4 views 与 admin 6 配置串行 `await` 改 `Promise.all` |
| T2.4 | 完成（扩范围） | 2026-12-31 | D `a2cbc3f9` + U `b368fd19` | `market.js`、`detail.js`、`pattern-lab.js` 加 2,500ms 受控超时与 `degraded-copy.js` 降级提示；修复 `state-panel-core.js` / `realtime-lifecycle-core.js` 打包后 `require is not defined`；`策略概览/market` 5,456ms → 1,430ms、`短线复盘/market-review` 6,998ms → 1,029ms |
| T2.5 | 完成 | 2026-12-31 | U `b368fd19` | `frontend/dist` 重建入库；`node frontend/scripts/check-templates.js` checked=9 failed=0；体积/预算门禁详见 TEST-PLAN §6.1 |
| T3.1 | 完成 | 2026-12-31 | D `a2cbc3f9` + T `dbd741dc` | `tests/e2e/menu_perf_gate.py` 修正 `--rounds 2` 记录数判据；`backend/warmup.py` 预热端点 16→19 并经 ASGI 路由消除反向 import；最终代码 `SUMMARY records=78 p95=1741ms max=2181ms timeouts=0` / `GATE=PASS`，证据 `reports/v7.59/after_menu_perf_final.json`、`comparison.md`、`after_menu_perf_final.log` |
| T3.2 | 完成 | 2026-12-31 | T `dbd741dc` | 全量 pytest 与构建门禁结果见 `docs/TEST-PLAN-v7.59-…md` §6 与 `reports/v7.59/pytest_full_final.log` |
| T3.3（发版） | 完成 | 2027-01-01 | bump `db7db354` + CI 修复 `8ba55a90`/`5bc7fc3d`/`2bacf04c`/`6c58384c` | 大师拍板 `v7.59.0`；CI 三轮真红修复后 GitLab #626(master)/#629(tag) 全绿、GitHub CI 53071574481 + Docker 53071574563 success（GHCR {7.59.0,…,latest}）；三端 master=6c58384c tag=0fda855d 一致；#627/#628 因 GitLab 网关瞬时 502 作废重推 |
| T3.4（部署） | 完成 | 2027-01-01 | `6c58384c` | 双端 7.58.2→7.59.0：备份 `pre-20270101-103136-ops`/`pre-20270101-103212-dev`；`verify_deploy.py` PASS（1922/1922 diff=0）；冒烟全绿（ERROR=0、`.env` 未覆盖、首页 v=7.59.0、新路由在 openapi、预热完成）；详见 EVAL §9 |

## 7. 遗留事项与负责人/授权

| 事项 | 状态 / 处置 | 责任人 / 授权 |
|---|---|---|
| 发版号、拆笔提交、GitLab pipeline、镜像、生产部署 | **未执行**，按 D4 测试通过后暂停 | 大师拍板 |
| 生产浏览器修后同口径采样 | 未执行（D3 后续改为以生产 `[req]` 日志为准） | 大师拍板后续窗口 |
| `localhost:8001` 被 `robot-autotest` 占用导致的 3 个环境性失败 | 需 8001 恢复指向 QuantCalendar 后复验 | 环境隔离，学徒跟踪 |
| 外部 AI 接口 401/400 与本地测试数据污染导致的既有测试失败 | 归因见 TEST-PLAN §7 | 环境/数据，学徒跟踪 |

## 8. 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v7.59-dev | 2026-12-31 | 初版：基线同步、M1/M2/M3 门禁、T0–T3 WBS 与验收命令 |
| v7.59-implemented | 2026-12-31 | 第 7 步回写：T0–T3 逐条完成状态、实现偏差与原因、遗留事项与授权边界 |
| v7.59-commits | 2026-12-31 | 回填大师拍板后的 A/D/U/T 拆笔提交号（bca6451f / a2cbc3f9 / b368fd19 / dbd741dc） |
