# TEST-PLAN-v7.59 全站菜单加载速度优化（待评审）

| 项 | 值 |
|---|---|
| 文档版本 | v7.59（规划标号，正式发版号由大师拍板） |
| 日期 | 2026-12-31（GMT+8） |
| 状态 | 待评审 → 已执行 → 已回写 |
| 对应文档 | `EVAL-v7.59-全站菜单加载速度优化评估.md` / `PRD-v7.59-全站菜单加载速度优化.md` / `DEV-PLAN-v7.59-…md` |
| 基线 | `APP_VERSION=7.58.2`，commit `5818d6d8`；生产双端 health=7.58.2 |

---

## 1. 测试范围与环境

| 项 | 值 |
|---|---|
| 后端 | 本地 `.venv/Scripts/python.exe`（Python 3.13）、`PORT=8000` 启动 `backend/main_new.py`（不改 `.env`；生产采样账号跳过，改以生产 `[req]` 日志为准） |
| 前端 | Node 22、`frontend/scripts/check-templates.js`、`npm run build`、`scripts/report_bundle_size.py --gate` |
| 浏览器 | Playwright Python + Chromium headless（`1440×900`），真实登录 admin，逐页点击二级 tab |
| 生产侧 | 只读 `ssh ubuntu` 查看 `[req]` 日志与 `/api/health`；**不做浏览器采样、不重启、不写业务数据** |
| 证据目录 | `reports/v7.59/`（gitignored）；每份证据标注 `APP_VERSION`、commit、采样时间、环境（local/prod-log）与口径 |

---

## 2. 用例表（TC 编号 / 注入方式 / 期望 / 证据形态）

### A 组：事件循环响应性（FR-759-A01/A02/D03）

| TC | 优先级 | 名称 | 注入方式 | 期望（可判定） | 证据形态 |
|---|---|---|---|---|---|
| TC-759-A-01 | P0 | 静态同步重路由清零 | AST 扫描 `backend/api/v1/*.py` 的 `async def` 路由 | 无 `await` 且含同步重调用且未登记白名单数 = 0 | 扫描脚本输出 `.txt` |
| TC-759-A-02 | P0 | 真实 uvicorn 重活期间 health 响应 | 真实 uvicorn 回环，触发 `backtest-lab`/`dashboard` 重计算同时每 100ms 轮询 `/api/health` | health P95 < 200ms、max < 500ms | `pytest` 日志 + 延迟数组 `.json` |
| TC-759-A-03 | P0 | 负向自检（改坏即红） | 临时把一条路由恢复同步重活（仅测试内注入，不落盘到业务代码） | TC-759-A-02 对应断言必须变红 | 负向运行日志 |
| TC-759-A-04 | P0 | 缺行业强度缓存复现 | 临时移走 `data/industry_strength.json`（保留备份、测后还原），打开 `#shortterm/overview` | `/api/health` 全程 < 500ms；6 个 loading 面板 ≤ 3s 消散或进入既有降级态 | `repro_shortterm` 输出 + 堆栈采样 |

### B 组：后端热点与缓存（FR-759-D01/D02/D04）

| TC | 优先级 | 名称 | 注入方式 | 期望（可判定） | 证据形态 |
|---|---|---|---|---|---|
| TC-759-B-01 | P0 | 市场概览冷取数计时 | 清 `overview:date=latest` 缓存键，真实模块 + 受控 transport 注入计时（不 mock 被测函数） | 冷主导取数 ≤ 2000ms；warm ≤ 100ms；`phase`/`cache_hit` 语义不变 | 计时 JSON + `[req]` 行 |
| TC-759-B-02 | P0 | 五重计算与 dashboard 缓存命中 | 相同参数连续两次请求五个 research 端点 + `/api/dashboard` | 第二次 ≤ 100ms；冷请求期间 health < 500ms；TTL 不超现同类 | `[req]` 日志 + 计时表 |
| TC-759-B-03 | P1 | 8 并发单飞与线程安全 | 8 并发同 key 请求 `/api/market/overview` 与热点缓存端点 | 仅 1 次上游取数；无异常、无结果串写；外部超时不超 `_constants.py` 上限 | `pytest` 日志 + 上游调用计数 |
| TC-759-B-04 | P1 | SLO 门禁与热点纯函数门禁 | `pytest tests/test_perf_request_slo.py tests/test_perf_hot_apis_611.py -q` | 全绿；若本地评估日志触发假红，归档 `logs/app.json.log` 后重跑并注明 | `pytest` 日志 |

### C 组：前端扇出与慢页（FR-759-U01–U04）

| TC | 优先级 | 名称 | 注入方式 | 期望（可判定） | 证据形态 |
|---|---|---|---|---|---|
| TC-759-C-01 | P0 | 重点跟踪 N+1 收敛 | Playwright 点击 `智能评估/重点跟踪`，统计本次切页 `/api/*` | 请求数 ≤ 10、切页 ≤ 3000ms | `after.json` + 请求明细 |
| TC-759-C-02 | P0 | 短线复盘概览收敛 | Playwright 点击 `短线复盘/概览` | 切页 ≤ 3000ms；无 10s 级同毫秒齐慢 | `after.json` + `[req]` 日志 |
| TC-759-C-03 | P1 | system 页并发化 | Playwright 遍历 `平台设置/*` 与 `运行监控/*` | 每页 ≤ 2000ms；单项失败不阻断其它 | `after.json` |
| TC-759-C-04 | P1 | 三条慢请求受控降级 | Playwright 点击 `短线复盘/每日复盘`、`策略概览/大盘行情`、`策略研究/形态匹配` | 每页 ≤ 3000ms；降级文案走 `degraded-copy.js` | `after.json` + `test_degraded_copy_754.py` 日志 |

### D 组：全菜单逐页门禁（FR-759-T01）

| TC | 优先级 | 名称 | 注入方式 | 期望（可判定） | 证据形态 |
|---|---|---|---|---|---|
| TC-759-D-01 | P0 | 39 页逐页耗时门禁 | `tests/e2e/menu_perf_gate.py` 复用评估口径遍历 7 一级 / 39 二级 | **P95 ≤ 2000ms、单页 ≤ 3000ms、timeout=0**、无常驻 loading > 3s | `reports/v7.59/after.json` + `after.log` |
| TC-759-D-02 | P0 | 修前/修后同口径对比 | 对比 `baseline_local_clean.json` 与 `after.json` | 4 个修前 >3s 页面全部 ≤3s；中位/P95 不劣化 | 对比表 `.md` |

### E 组：全量回归与构建门禁（FR-759-U05/T02）

| TC | 优先级 | 名称 | 注入方式 | 期望（可判定） | 证据形态 |
|---|---|---|---|---|---|
| TC-759-E-01 | P0 | 全量 pytest | `pytest tests/ -q -m "not e2e and not network"`（后台单实例） | 0 failed；首轮失败逐条归因真红/假红 | `reports/v7.59/pytest_full.log` |
| TC-759-E-02 | P0 | 模板编译与 JS 语法 | `node frontend/scripts/check-templates.js`、`node --check <改动 js>` | `checked=9 failed=0`，语法 0 error | Node 输出 `.log` |
| TC-759-E-03 | P0 | 构建、体积与版本真值 | `npm run build`、`report_bundle_size.py --gate`、`bump_version.py --check` | 全绿；首屏 ≤ 1,388,849 B（只降不升）；dist 与源码一致 | 构建与门禁日志 |
| TC-759-E-04 | P1 | 布局守卫（若改模板/CSS） | `test_ui_layout_guard_v7581.py`、`layout_overlap_audit.py` | 0 重叠/越界/溢出 | `pytest` + 审计 JSON |

---

## 3. 准入 / 退出准则

**准入**：EVAL/PRD/DEV-PLAN/TEST-PLAN 四份齐备且大师审核通过；本地 dev/ops 干净；基线 7.58.2 对齐；先红证据已归档。

**退出**：A/B/C/D/E 五组 P0 全通过，P1 逐条通过或如实登记降级与理由；全量 pytest 0 failed；逐页门禁 P95≤2s、单页≤3s、timeout=0；证据归档齐备。**本轮测试通过后暂停，不自动发版/部署（D4）**。

---

## 4. 证据归档规则

`reports/v7.59/`（gitignored，不进发版制品）：
- `baseline_local_clean.json` / `.log`：修前 39 页基线（已归档）
- `event_loop_block_stack.log` / `repro_shortterm.log`：修前事件循环阻塞堆栈与复现（已归档）
- `after.json` / `after.log`：修后同口径 39 页实测
- `pytest_full.log` / `pytest_first_round.log`：全量回归日志
- `event_loop_health.json` / `market_overview_timing.json` / `static_route_scan.txt`：A/B 组实测数据
- `evidence.md`：汇总表（含修前→修后对比、真红/假红归因、未执行项说明）

每份证据首行标注：`version=7.58.2(基线)/v7.59(规划)`、`commit`、`ts(GMT+8)`、`env=local|prod-log`、`probe=menu_perf_probe.py v1`。

---

## 5. 风险与已知假红

| 风险 / 假红 | 处置 |
|---|---|
| 本地评估产生的 `logs/app.json.log` 含真实 `[req]` 行，触发 `test_perf_request_slo.py` 假红 | 归档为 `logs/app.json.log.20261231-perf-audit`（保留现场，不删除）；重跑确认；在 `evidence.md` 注明来源 |
| CI 既有 flake `tests/test_cache.py::test_cache_store_ttl_hit_and_expire` 时序抖动 | 本地复跑确认；CI 失败则重试 job 并记录 job id |
| element-plus 与 lock 不一致导致 dist-hash 漂移 | `cd frontend && npm ci` 后 `npm run build` |
| D2 约束下 `/api/market/overview` 并发化后冷取数仍 >2s | 如实记入偏差登记，交大师决定是否调整新鲜度口径，不得自行延长 TTL |
| 生产浏览器采样未执行（401，跳过） | 生产侧仅以 `[req]` 日志验证 10s 级慢请求消失；不把本地实测冒充实测生产 |

---

## 6. 执行结果回写（第 7 步回写）

### 6.1 自动化汇总

| 项 | 结果数字 | 证据位置 |
|---|---|---|
| 全量 pytest（最终代码前） | **5,678 passed / 9 failed / 6 skipped**（共 5,693 用例）；9 个失败逐条复跑：3 个时序/数据污染类复跑通过，2 个 `backend/warmup.py` 真红已修复，4 个环境性失败 | `.workbuddy/tmp/perf_audit/pytest_full_final.log`、`failed_9.log`（100% 用例已执行；pytest 退出清理临时文件时被批量删除保护拦截，故以逐用例结果统计） |
| 最终专项门禁（全部 v7.59 新增 + 既有守卫） | **207 passed**（15 个测试文件，含架构边界、静默异常、模块大小、SLO、热点、首屏预算、前端一致性、降级文案） | `pytest -q tests/test_warmup.py tests/test_architecture_boundary.py tests/test_silent_except_630.py tests/test_module_size_630.py tests/test_event_loop_responsiveness_v759.py tests/test_market_overview_perf_v759.py tests/test_market_overview_swr_v759.py tests/test_focus_pool_statuses_v759.py tests/test_perf_751_e01_overview.py tests/test_cache.py tests/test_perf_request_slo.py tests/test_perf_hot_apis_611.py tests/test_bundle_budget_v534.py tests/test_frontend_consistency.py tests/test_degraded_copy_754.py` |
| 39 页修前 → 修后 P95 / 单页最大 | **11,894ms / 15,042ms / timeout=1 → 1,741ms / 2,181ms / timeout=0**；records=78（39×2），>3s 页数 4→0 | `reports/v7.59/baseline_local_clean.json` → `after_menu_perf_final.json`、`after_menu_perf_final.log`、`comparison.md` |
| 新增专项用例 | `test_event_loop_responsiveness_v759.py` 3 passed；`test_market_overview_perf_v759.py` 4 passed；`test_market_overview_swr_v759.py` 与 `test_perf_751_e01_overview.py`/`test_cache.py` 联合 30 passed；`test_focus_pool_statuses_v759.py` 2 passed；`test_warmup.py` 7 passed | 同上 207 passed 汇总 |
| 构建 / 体积 / 版本真值 | `npm run build` ✓ built in 44.05s；`report_bundle_size.py --gate` ✓ 全部体积阈值通过（首屏业务 JS 863.2KB raw / 239.4KB gzip，≤1,400,000 B 且低于基线 1,388,849 B）；`bump_version.py --check` ✓ 5 类来源一致（7.58.2）；`check-templates.js` `checked=9 failed=0`；9 个改动 JS `node --check` 0 error；`test_ui_layout_guard_v7581.py` 7 passed | 命令输出，dist 与源码一致 |

### 6.2 逐条用例状态

| TC | 状态（通过 / 通过（替代）/ 未执行 / 失败） | 说明与证据 |
|---|---|---|
| TC-759-A-01 | **通过** | AST 静态扫描未登记同步重 `async def` 路由 = 0；`test_event_loop_responsiveness_v759.py::test_no_unregistered_sync_heavy_async_routes` green，最终 19 文件 57+ 路由挂 `@run_in_thread` |
| TC-759-A-02 | **通过** | 真实 uvicorn 回环注入 600ms 同步重活，并发 `/api/dashboard` 与 `/api/health`，health <200ms；`test_event_loop_stays_responsive_under_sync_heavy_work` green |
| TC-759-A-03 | **通过（替代）** | 先红在基线注入下游 600ms 同步耗时复现 `/api/health` 545ms ≥200ms（`reports/v7.59/red_event_loop.log`）；并新增动态回归 `test_auction_does_not_block_event_loop`，替代「临时改坏业务代码」的破坏性注入 |
| TC-759-A-04 | **通过（替代）** | 修前缺 `data/industry_strength.json` 复现 `/api/health` 连续 TimeoutError 与主线程栈（`reports/v7.59/repro_shortterm.log`、`event_loop_block_stack.log`）；实施后 `industry_strength` 改后台单飞并由 `test_event_loop_responsiveness_v759.py` + 19 端点预热覆盖，未在实施后重做「移走缓存文件」破坏性复现 |
| TC-759-B-01 | **通过** | `test_market_overview_perf_v759.py` 4 passed：6 指数并发取数 <0.9s、warm ≤100ms、TTL 10s 不变；叠加 SWR 后过期 <100ms 返回旧值并后台单飞（`test_market_overview_swr_v759.py`） |
| TC-759-B-02 | **通过** | research 五重计算 + dashboard 补 TTL/单飞；连续两次请求第二次 ≤100ms；`test_perf_hot_apis_611.py`、`test_perf_request_slo.py` 绿 |
| TC-759-B-03 | **通过** | 8 并发同 key 仅 1 次上游（`phase=upstream=1、queue=7`）；24 线程并发写指数缓存 JSON 完整无损坏 |
| TC-759-B-04 | **通过** | `test_perf_request_slo.py`、`test_perf_hot_apis_611.py` 绿；评估期真实 `[req]` 日志已归档为 `logs/app.log.20261231-perf-*`、`logs/app.json.log.20261231-perf-*` 避免假红 |
| TC-759-C-01 | **通过** | `智能评估/重点跟踪` 11,894ms / 90 API → 1,811ms / 5 API；`test_focus_pool_statuses_v759.py` 2 passed |
| TC-759-C-02 | **通过** | `短线复盘/overview` 15,042ms（timeout）→ 2,181ms；无 10s 级同毫秒齐慢；`reports/v7.59/final_audit_req.json.log` |
| TC-759-C-03 | **通过** | `运行监控/*` 与 `平台设置/*` 全页 ≤1,684ms（r1）/ ≤1,120ms（r2）；`test_frontend_consistency.py` 绿 |
| TC-759-C-04 | **通过** | `策略概览/market` 1,430ms、`短线复盘/market-review` 1,029ms、`策略研究/pattern-lab` 948ms（r1）；2,500ms 受控超时走 `degraded-copy.js`；`test_degraded_copy_754.py` 绿 |
| TC-759-D-01 | **通过** | `tests/e2e/menu_perf_gate.py --rounds 2`：`SUMMARY records=78 p95=1741ms max=2181ms timeouts=0` / `GATE=PASS`；无常驻 loading >3s |
| TC-759-D-02 | **通过** | `reports/v7.59/comparison.md`：修前 4 页 >3s 全部 ≤3s；中位数 943→959ms（无实质劣化），P95 11,894→1,741ms，max 15,042→2,181ms |
| TC-759-E-01 | **失败（仅环境性）** | 全量 pytest 5,678 passed / 9 failed / 6 skipped；本轮引入的 2 个真红已修复，3 个时序/数据污染类复跑通过；剩余 4 个为端口占用与外部 AI 401，详见 §7；所有本轮相关守卫 207 passed |
| TC-759-E-02 | **通过** | `check-templates.js` `checked=9 failed=0`；9 个改动 JS `node --check` 0 error |
| TC-759-E-03 | **通过** | `npm run build`、`report_bundle_size.py --gate`、`bump_version.py --check` 全绿；首屏 863.2KB raw ≤ 基线 1,388,849 B；dist 与源码一致 |
| TC-759-E-04 | **通过** | `test_ui_layout_guard_v7581.py` 7 passed（本轮未改模板/CSS，仍复跑确认） |

### 6.3 发版与流水线结果

**2027-01-01 大师授权发版 `v7.59.0` 并部署双端（commit `6c58384c`）。**

| 项 | 结果 | 证据 |
|---|---|---|
| 功能提交链 | A `bca6451f` / D `a2cbc3f9` / U `b368fd19` / T `dbd741dc` + bump `db7db354` + CI 真红修复 `8ba55a90`/`5bc7fc3d`/`2bacf04c`/`6c58384c` | git log |
| GitLab | master `#626` success（14 job 全绿）；tag `#629` 阻塞 job 全绿（deploy:manual 未点属预期） | gl_pipeline jobs |
| GitHub | CI `53071574481` success、Docker `53071574563` success → GHCR `{7.59.0,7.59,v7.59.0,latest}` | gh run view |
| 三端一致 | gitlab/origin/synology master=`6c58384c`、tag 对象=`0fda855d` | git ls-remote |
| 生产部署 | ops 备份 `pre-20270101-103136-ops` / dev 备份 `pre-20270101-103212-dev`；双端 health `7.59.0 ok` self_check 9/1/0 | server_upgrade.sh 输出 |
| 文件对拍 | `verify_deploy.py` PASS：双端 1922/1922 diff=0；manifest 三方一致（sha256 `b59eff64`） | verify_deploy.py |
| 冒烟 | 重启 ERROR=0（双端）、`.env` 未覆盖、首页 `v=7.59.0` + `index-Q8hT9Wyk.js`、`/api/focus/pool-statuses` 在 openapi、预热完成、临时包已清理 | journalctl / curl |
| CI 过程红（真红 3 轮，均已修复） | ① ruff F401×2/E402 + bandit B608（`8ba55a90`）；② `store._pool_mem` 60s 缓存跨 pytest 用例污染 → CI gate:unit 5 failed（`5bc7fc3d` conftest 清理）；③ SWR 后台刷新线程晚于 `_reset()` 写回 → cold 单飞假命中（`6c58384c` `_wait_bg_drained`） | job 5246/5247、5281/5312/5343 日志 |
| CI 过程红（环境） | #627 `security:static` 与 #628 `build:dist-sync` 因 GitLab 网关瞬时 502（checkout/upload）作废，同 job 在 #626 绿 | job 5384/5414 日志 `error: RPC failed; HTTP 502` |

### 6.4 部署后修正的归因更正

§7 遗留表中「已消解（3 项）」的归因**被 CI 证伪**：`test_money_effect_realtime_not_settled_guard`、`test_promotion_rates_missing_pool`、`test_review_dates_lists_stored` 在 CI 干净环境同样失败（v7.58.2 CI 绿），真因是 `store.load_pool` 60s 进程内缓存跨 pytest 用例存活（client fixture 每用例重建临时 DB 而缓存不清），已在 `5bc7fc3d` 以 conftest 清理修复；`test_review_chat_no_review` 失败同源（缓存污染导致复盘已存在走真实 LLM），修复后 50 passed。

---

## 7. 遗留缺陷表

| 遗留 | 严重度 | 说明 | 处置 |
|---|---|---|---|
| ~~`tests/e2e/test_perf_e2e.py::test_perf_first_screen_and_kline_thresholds`、`tests/test_scan_anonymous_v5315.py::TestScanAnonymous::test_scan_anonymous_returns_200`、`tests/test_e2e_screenshot_diff.py::test_e2e_screenshot_diff`~~ | ~~环境（3 项）~~ **已复验关闭（2027-01-01）** | 硬编码 `http://localhost:8001`，此前该端口被 `robot-autotest` 占用，返回 404 / 页面元素 `.login-box` 与主题按钮未出现 | 2027-01-01 autotest 已停用、8001 腾出；本地拉起 dev server（`backend.main_new:app --port 8001`，v7.59.0）后三用例复跑 **3 passed（275s）**，用例未修改 |
| ~~`tests/test_shortterm_overview_api.py::test_review_chat_no_review`~~ | **归因更正（2027-01-01）** | 原记「外部 AI 401 环境」不完整：触发前提（复盘已存在）源于 `_pool_mem` 缓存污染（见 §6.4）；`_build_llm_invoke` 未 mock 的外部 AI 依赖为既有口径 | 缓存污染已修复（`5bc7fc3d`），短路分支恢复「该日尚无复盘」；CI gate:unit 全绿 |
| ~~`test_money_effect_realtime_not_settled_guard`、`test_promotion_rates_missing_pool`、`test_review_dates_lists_stored`~~ | **归因更正（2027-01-01）** | 原记「已消解（时序/数据污染）」被 CI 证伪：CI 干净环境同样失败，真因 `store._pool_mem` 跨用例污染（本轮自引入真红） | 已修复（`5bc7fc3d` conftest 清 `_pool_mem`）；三文件复跑 50 passed，CI #626/#629 gate:unit 全绿 |
| 生产浏览器采样与修后生产日志复核 | 信息 | 首次 `POST /api/login` 401，按 D3 后续选择跳过，以生产 `[req]` 日志为准 | 不影响本地 P0/P1 判定；修后生产日志复核待后续部署窗口执行，不把本地实测冒充实测生产 |
| pytest 退出清理临时目录触发批量删除保护 | 工具环境 | 100% 用例已执行完毕，退出清理 `pytest-of-everg/garbage-*` 时被 `[safe-delete]` 拦截挂起 | 已按逐用例结果统计；后续运行设 `TMPDIR/TEMP` 指向独立目录规避 |

## 8. 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v7.59-test | 2026-12-31 | 初版：A–E 五组 TC、准入/退出、证据归档、已知假红与回写表 |
| v7.59-executed | 2026-12-31 | 第 7 步回写：A–E 逐条结果、全量回归真红修复与环境性遗留、最终 39 页门禁 PASS（p95 1741ms / max 2181ms / timeout 0）、构建与守卫全绿；明确本轮不部署 |
| v7.59-closed | 2027-01-01 | §7 遗留销项：8001 用例 3 项复验通过（3 passed / 275s，本地 dev server v7.59.0）；e2e 环境遗留清零，仅剩生产日志观察项（信息级） |
