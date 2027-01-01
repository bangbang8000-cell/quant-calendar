# 量化选股日历 — 交接文档 (HANDOVER)

> **要继续开发新功能，请先读 [DEV-HANDOVER.md](DEV-HANDOVER.md)** —— 那份讲「怎么做」（环境/分层/新增功能域 13 步/门禁/坑），本文讲「做过什么」（历史变更流水）。
> **v7.49.0 部署收官 (2026-12-18)**: 发版与双机部署全部完成。**本地 dev/ops 两仓**均 `1e910116` / tag `v7.49.0` / APP_VERSION 7.49.0；**GitLab CI** #466/#467 全绿（gate:unit 5466 passed / 1 skipped / 4 deselected / 2 xfailed，覆盖率 78.33%），首条 #465 因 runner 饿死已取消；**tag + 镜像**：annotated tag `v7.49.0`，GitHub Actions `Docker Build & Publish`（run 50048627723，success）发布 GHCR 镜像 `ghcr.io/bangbang8000-cell/quant-calendar:{7.49.0,7.49,v7.49.0,latest}`，`CI`（run 50048627716，success）；`Docker prune` 保留集 `v7.49.0, v7.39.0`。三远端（GitHub / GitLab / 群晖）master=`1e910116`、tag=`6de1186` 全一致。**ubuntu 生产部署**：`~/dsh-workspace/quant-calendar-{ops,dev}` 经 git bundle 增量（57K，sha256 `4de826ca…`）升级到 `1e910116` / v7.49.0，备份锚点 `pre-20261218-103322-{dev,ops}`（ops 801M / dev 348M），qc-service.sh 重启后 ops(8000)/dev(8001) 双端 health `version=7.49.0 status=ok`、自检 `ok=9 warn=1 fail=0`、首启 ERROR=0、ops 首页注入 `v=7.49.0`、openapi 376 路由；沿用手动进程方式，systemd 双单元现 active（失败循环停止）。本地 ops(8000) 用 WSL setsid 启动稳定常驻（Windows 工具会话直接起的进程会被宿主清理）。**遗留（如实）**：dev 日志有 `auto_evaluate_config.json` 的 FileNotFoundError（`_history.py:250` `get_auto_config`，非 7.42 修的三处、不影响服务），纳入后续打磨待定；弱口令按大师决定不动；灌数 / e2e / 回滚演练 / 改密仍待授权。
> 最后更新: 2027-01-01 10:40 (v7.59.0 已发版并部署：大师拍板版本号 v7.59.0，tag→6c58384c；发版过程 CI 暴露三轮本轮自引入真红并逐一修复——① ruff F401×2/E402 + bandit B608（8ba55a90，nosec 注释说明占位符无注入面）② store._pool_mem 60s 进程内缓存跨 pytest 用例污染致 gate:unit 5 failed（5bc7fc3d，conftest autouse 清 _pool_mem，与 v7.3.2 ttl_cache 隔离同模式；此前本地将同批失败误归因为环境性/数据污染，已在 TEST-PLAN §6.4/§7 更正）③ SWR 后台刷新线程晚于 _reset() 写回致 cold 单飞假命中（6c58384c，_wait_bg_drained）+ test_sector_flow 对 shortterm_sector_flow 落盘残留免疫（2bacf04c）；GitLab #626(master)/#629(tag) 全绿（#627/#628 因 GitLab 网关瞬时 502 作废重推，非代码）、GitHub CI 53071574481 + Docker 53071574563 success（GHCR {7.59.0,7.59,v7.59.0,latest}）；三端 master=6c58384c tag 对象=0fda855d 一致；ubuntu 双端 7.58.2→7.59.0，备份 pre-20270101-103136-ops / pre-20270101-103212-dev，verify_deploy PASS（1922/1922 diff=0）、health 7.59.0 ok self_check 9/1/0、首页 v=7.59.0 + index-Q8hT9Wyk.js、/api/focus/pool-statuses 在 openapi、重启 ERROR=0、.env 未覆盖、临时包已清理；39 页门禁 p95 1741ms max 2181ms timeout 0)
> 最后更新: 2027-01-01 (v7.59.0 全站菜单加载速度优化实施完成并进入发版：39 页逐页门禁修前 p95=11894ms/max=15042ms/timeout=1 → 修后 p95=1741ms/max=2181ms/timeouts=0 GATE=PASS（reports/v7.59/after_menu_perf_final.json）；提交链 bca6451f(A)/a2cbc3f9(D)/b368fd19(U)/dbd741dc(T)/833a5862(回填)；全量 pytest 5678 passed / 9 failed（2 项自引入真红已修，4 项环境性遗留如实登记）；专项门禁 207 passed；README/AGENTS/CHANGELOG/HANDOVER 回写 v7.59.0；发版三端推送与 ubuntu 部署执行中)
> 最后更新: 2026-12-29 21:40 (v7.58.2 已发版并部署：GitLab master 583 success（gate:unit 首跑 job 4953 为既有 test_cache TTL flake，重试 job 4962 success）/ tag 582 阻塞 job 全绿（deploy:manual 未点）；GitHub CI 52526948066 success、Docker 52526948068 success（patch 按策略跳过 build-and-push）；三端 master=a4076989 + tag v7.58.2（c904cfa6）；ubuntu 双端 7.58.2，备份 pre-20261229-213459-ops / pre-20261229-213527-dev，verify_deploy PASS（1911/1911 diff=0）、health 7.58.2 ok self_check 9/1/0、首页 v=7.58.2 + index-Bd9P9Llq.js、重启 ERROR=0、.env 未覆盖；线上 WS 无 token 握手 101 → Close 4401（88 02 11 31）实测通过；本地全量 5672 passed / 0 failed（summary 后进程因既有 test_holdings_concurrency 线程泄露未退出，已记录）；定向 191 passed；新增握手用例 6 passed（负例变异 4 failed）)
> 最后更新: 2026-12-29 21:15 (v7.58.2 修复与本地验证完成：market_ws.py 鉴权失败改为 accept 后 close(4401)；新增 tests/test_market_ws_handshake_v7582.py 6 条；修前复现 InvalidStatus 403 → 修后 Close 4401；定向 191 passed；全量 5672 passed / 0 failed；发版与部署待执行)
> 最后更新: 2026-12-29 19:43 (v7.58.1 已发版并部署：GitLab master pipeline 579 success / tag pipeline 580 阻塞 job 全绿（deploy:manual 待人工）；GitHub Actions CI run 52510944771 success、Docker run 52510944883 success（patch 版 build-and-push 按设计跳过，仅 prune-versions）；三端 master=78739567 + tag v7.58.1；ubuntu 双端 7.58.0→7.58.1，备份 pre-20261229-194236-ops / pre-20261229-194300-dev，verify_deploy PASS（1906/1906 diff=0）、health 7.58.1 ok、self_check 9/1/0、首页 v=7.58.1 + index-Bd9P9Llq.js、重启后 ERROR=0；本地全量 5664 passed / 1 环境性假红（test_data_lineage Windows 文件锁，单文件复跑 16 passed）；定向 255 passed；静态守卫 7 passed（mutation 负例 2 failed）；几何审计 8/8 PASS（修复前 score×price 20.2×16 重叠）)
> 最后更新: 2026-12-29 16:45 (ubuntu 生产部署 v7.58.0 完成：`server_upgrade.sh` 双端 ops(:8000)/dev(:8001) 7.57.5→7.58.0；备份锚点 `pre-20261229-163909-ops` / `pre-20261229-163931-dev`；`DEPLOY_MANIFEST.json` version=7.58.0 / git_tag=v7.58.0 / git_commit=c17bb990 / package_sha256=b2b0e092…；`/api/health` 双端 `version=7.58.0 status=ok`、self_check ok=9 warn=1 fail=0；首页注入 `v=7.58.0`、bundle `index-BJ9eZcmT.js`；28 个关键运行文件与 git blob 逐字节一致（diff=0）；重启后 ERROR/Traceback=0；上线包为 `git -c core.autocrlf=false archive` 的 LF 规范化产物)
> 最后更新: 2026-12-29 (v7.58.0 已发版：GitLab master pipeline 567 success / tag pipeline 568 阻塞 job 全绿（deploy:manual 待人工）；GitHub Actions CI run 52475329357 success、Docker Build & Publish run 52475329196 success → GHCR {7.58.0,7.58,v7.58.0,latest}；tag v7.58.0 → d0429b71；三端 git 同步；ubuntu 生产已于 2026-12-29 16:39 部署 v7.58.0)
> 最后更新: 2026-12-21 (v7.57.5 已发版上线：CI run 50766791463 success，ops/dev 双端 7.57.5 ok、self_check fail=0，备份锚点 pre-20261221-172515-ops / pre-20261221-172547-dev)
> 当前状态: **v7.59.0 (APP_VERSION 7.59.0)** — **v7.59.0 全站菜单加载速度优化**：① 后端事件循环解耦（`threading_bridge.py` `@run_in_thread` + 共享 32 线程池 `run_sync`，12 个路由模块 57+ 同步重路由卸载，保留 `asyncio.run(route(...))` 契约）；② 热点缓存并发化 + 大师拍板 SWR 过期后台刷新（FR-759-D05，`OverviewSWRCache` 复用 `cache.py` 单一来源，TTL 数值不变）；③ 前端 N+1 收敛（新增 `GET /api/focus/pool-statuses`，重点跟踪 90→5 API）+ 串行改并发 + 2500ms 受控超时；④ `warmup.py` 19 端点 ASGI 启动预热。39 页门禁 p95 11894→1741ms、max 15042→2181ms、timeout 1→0。详见 `docs/EVAL-v7.59-全站菜单加载速度优化评估.md`。**上一版 v7.58.2 (APP_VERSION 7.58.2)** — **v7.58.2 WS 4401 握手鉴权修复**：鉴权失败分支由「`accept()` 前 `close(4401)`」改为「`accept()` 后立即 `close(4401)`」（uvicorn 对握手前 close 降级为 HTTP 403，浏览器只得 1006，前端 4401 分支永不命中；TestClient 则伪绿）；新增真实 uvicorn+websockets 握手用例 6 条 + 顺序单测；本地定向 191 passed、全量 5672 passed / 0 failed。详见 `docs/EVAL-v7.58.2-WS4401握手鉴权修复评估.md`。**上一版 v7.58.1 重点跟踪行文字重叠修复与布局守卫**：`.focus-row-score` + `.rt-row-quote` 收进 `.focus-row-metrics`（双栏/≤768px 显式 `grid-row:2;grid-column:2`，内部 `flex-wrap` + `min-width:0`），修复 v7.58.0 中 `.rt-row-quote` 作为 grid 隐式子项落入 28px 状态列压住评分的问题；同步补 `.rt-signal-bar`/`.watchlist-quote` 换行兜底；新增静态守卫 + 几何审计 + `docs/UI-LAYOUT-GUARD.md` 规范。**上一版 v7.58.0 实时报价持久显示与全站行情接入**：帧契约 v3 全量帧 + last-good 降级；QuoteHub 共享行情层 5s 节拍 + 服务端 1 分钟涨速；前端无限重连/存活看门狗/降级保留；全局行情 store + 信号引擎 + 自选聚合条/排序；个股详情右栏、组合持仓（与后端公式对拍）、重点跟踪、评估历史接入实时价与信号。测试：全量首轮 5655 passed、修复后定向 323 passed、消费端 Node 27 passed、后端新增 19 passed、组合对拍 2 passed；模板编译 9/0、dist 重建、体积门禁通过。详见 `docs/PRD-v7.58-行情持久显示与全站实时接入.md` v1.0 与 `docs/TEST-PLAN-v7.58-行情持久显示与全站实时接入.md` v1.0。**上一版 v7.57.5**：**存量打磨与体验深化 v7.57.0 + 全量 CI 清理 + 白屏修复版**：v7.57.0/1/2/3/4 五个 tag 已发布，CI 逐层暴露锁漂移、E702、SAST B113、layer2 全量 17 failed、dist-sync 漂移；大师裁定停打地鼠、集中清理后一次发。v7.57.4 修完 17 项后 layer2 全绿；v7.57.5 修掉 `app-logic.js` 漏接 `degradedNotice` 导致的整页白屏，并按锁重装 EP 2.14.5 重建 dist（index-Ccz98XJY.js，两次构建哈希一致）。M-01 移动布局 5 项全绿、零 pageerror；移动冒烟剩余 8 项数据/手势失败属 `continue-on-error`。**v7.57.5 已发版上线**：CI run `50766791463` success（11 个硬 job 全绿，`mobile-smoke` 为 continue-on-error 非阻塞），ops(8000)/dev(8001) 双端 7.57.5 ok / self_check fail=0，manifest git_commit=`3aab567f`、首页注入 `v=7.57.5`，备份锚点 `pre-20261221-172515-ops` / `pre-20261221-172547-dev`。原 v7.57.0 摘要：33 条 FR 全部落定（9 条带降级/待授权标注，0 条未达成），终局 28 文件回归 289 passed、模板编译 checked=9 failed=0、首屏 1,399,973 B / 107 文件（余量 27 B）。八份验收见 `docs/ACCEPTANCE-v7.50.md`…`v7.57.md`，逐条状态见 `docs/PRD-7.50-7.57-存量打磨与体验深化.md` §12，实测偏差见 `docs/DEV&TEST-PLAN-7.50-7.57-存量打磨与体验深化.md` §14。**本地已 bump；未打 tag / 未触发 CI / 未发镜像 / 未部署 / 未改密 / 未补数**（均待大师授权；发版时序见 `docs/RELEASE-PLAN-v7.57.md`）。**上一版 v7.49.0 — 存量功能打磨收官**（提交 `19d79f15` + bump 提交）。**口径归零**：README/AGENTS 版本统一到 7.49.0、测试数矛盾统一为「CI gate:unit 实测为准」、首屏预算真值 1,400,000B（删过时 1.70MB）；**首启零 ERROR**：AI 配置 / 评估历史 / 指数缓存三处「文件不存在」不再打 ERROR（JSON 损坏仍报，三处中两处为 PRD 已知、一处为实测新增）；**安全**：GitLab 口令外置到 gitignore 专用文件 `scripts/gitlab/.pipeline.env`，源码无明文（不改密、不动历史），且发现并修正「写进项目 .env 会触发 Settings extra_forbidden ValidationError」的坑；**质量门禁**：新增顶层导入越界门禁（`from ..` 防 v7.40 frames 事故）、反 self-mock 守卫、门禁有效性审计（`GATE-AUDIT.md`）；**离线可判定测试**：VCP 样本内外一致性、季/年线聚合口径，连同首启/口径/口令/导入/视觉/体验/AI/运维共 47 条新用例全绿、150 条静态门禁全过；**运维文档**：`PERF-BASELINE.md` / `GATE-AUDIT.md` / `SLO.md` / `DORA.md` / `RUNBOOK.md`。**书面降级（大师授权）**：全市场灌数 / 全量预计算 / SMC 人工一致性 / 九转逐根对拍 / 分包 / e2e 实跑 / 回滚演练 —— 依赖真实数据或浏览器，不造假数据；弱口令沿用既有告警（大师决定不动）。核清 4 处过时判据（backtest.py 516 / factor_ic.py 464 行、五维 C1 已结构化比对、模块白名单单源）。详见 `docs/PRD-7.42-7.49-存量打磨与体验演进.md` 与 `docs/DEV&TEST-PLAN-7.42-7.49-存量打磨与体验演进.md` §15。**上一版 v7.40.0 K 线形态与信号框架**（阶段 R1-R5，长期迭代首轮）：① **形态引擎** —— TA-Lib 61 形态目录为单一事实源，稀疏事件输出 + 五周期聚合（周/月/季/年由日线聚合）+ `backend/cache.py` 缓存（数据版本失效，失败必带 degraded+reason）；**三级上下文过滤**把裸形态升级为带上下文的形态：位置（MA60±1.5×ATR）、趋势（MA20>MA120 且斜率>0）、量能（≥1.5×前 10 均量），`ctx_level` 0/1/2 实数输出，实心标记=三级全过。② **前端标注层**独立模块 `frontend/js/pattern-marks.js`：▲/▼ + 2 字缩写（吞没/晨星/锤子/三白…）、跟随极值外扩 0.3×ATR、同根 K 线多形态合并为 1 个标记（tooltip 列全部）、右上角胶囊面板切换核心 8 / 全部 61、分组互斥叠加规则。③ **信号框架一期** —— 道氏 HH/HL 状态机（枢轴去重）、ATR 通道 / Keltner / Donchian / ADX（默认关，且关闭时与 R1 逐字节一致）、神奇九转 Setup9/Countdown13/TDST、Ichimoku（先行带位移 +26，越界处不渲染 —— 不把“前移”做成“偷看未来”）、缺口四分类 + 回补统计、MTF 多周期共振。④ **强度与拐点** —— RS 双口径（价格比 + 横截面百分位）、自研趋势拐点信号（EMA3-EMA(SLOPE*20+C,M) 零轴穿越，明确标注自研、不冒认同花顺 GS）含参数敏感性接口。⑤ **结构进阶** —— 自研缠论（包含合并→分型→笔→中枢）、谐波四类、SMC（OB/FVG/BOS-CHoCH，术语表在文件头待人工一致性复核）、VCP 收缩筛选。⑥ **研究模式** —— 波浪候选（≤3 解 + 铁律过滤）、威科夫阶段、筹码分布、VSA 观察点，独立接口 `/api/market/research/*`、默认关、不进选股。**质量**：新增 76 条测试（含 Node 断言）+ 4 个门禁（未来函数截断重算 diff=0 / 与 pandas-ta-classic 核心 8 形态方向一致率 100% / 文案禁词 / 视觉规则）；实测 TA-Lib 61 形态 × 3000 根 = 5ms；600519×250 根 → 38 事件（ctx 0:10/1:24/2:4）、首次 9.63s、缓存命中 0.004s。**部署冒烟修一个真缺陷**：`frames/service` 越界相对导入致 `/api/market/frames/*` 全量降级，改顶层导入并补 4 条只 mock 取数边界的测试（此前 API 测试 mock 掉被测对象本身，等于该路径零覆盖）。**未完成（如实标注）**：全市场日线灌入 DWH 与预计算脚本（当前由接口级缓存承担）、VCP 样本外回测、SMC 人工一致性与九转/云图券商对拍。**上一版 v7.39.0**：①①**修一个会让所有结论失真的引擎缺陷**：`api_bridge.exposure_from_points` 只给"有买卖点的日期"，而 `apply_exposure_series` 对没有点的日期保持满仓 ⇒ **卖出只在当天有效、次日自动满仓**。三个症状：改了策略逻辑回测数字一位不差（买入点对满仓无影响）/ 成交笔数虚高（海龟 2 年算出 69~74 笔，实际 22 笔）/ "禁止买入"等价于"当天空仓"，凭空多出躲跌收益 → 假 alpha。现改为 `build_exposure_series(shift=0)` 逐日保持，并短路"全程空仓"（0% 与平净值，而不是误报"行情收益数据不足"）。②**据此撤回两条被实测推翻的判断**：海龟 ATR 吊灯/宽通道设默认（12 标的中 10 只更差，均值 −6.2pp）、MA60 入场门槛默认开（七个策略样本内全正、样本外全负）——两者都降级为可选开关。③统一口径：成本档案 `CostProfile`（standard 往返 0.272% / conservative 0.652%）含过户费万0.1双边；面板字段补齐 `prev_close/limit_up/limit_down/constraint_source` 使涨停不可买真生效；覆盖率改「缺失即未知」；择时绩效删自建 `_simple_performance` 改走共用引擎；回测窗口由请求驱动（39 天→383 天）。④策略迭代（只降换手与回撤，不宣称提收益）：顺势宝金叉**事件**化（笔数 24.3→14.7、回撤 −6.1pp、收益持平）、支撑位破位冷静期（超额 −10.95→−7.28、笔数 37→19）、低位海龟（−2.13→−1.74）。出厂配置对旧版：全样本超额 −3.34→−2.83、笔数 −21%、回撤 −25.0→−23.2、**样本外 −0.36→−1.08（变差，如实记录）**。⑤**雷达联动**：新增 `POST /api/timing/efficacy`，每格 = 该策略该标的近 12 个月真实回测超额（走同一引擎、T+1 开盘价、五项成本、涨跌停约束），判定门槛服务端单点（≥+3pp 且 ≥4 笔为有效；<120 日或 0 笔记"未检验"≠无效），前端按策略逐列渐进加载（单格 1.4s / 命中缓存 0.02s）。⑥工程：`backtest.py` 798→516 行、`factor_ic.py` 707→464 行（新增 `backtest_metrics/backtest_loader/factor_ic_windows`，allowlist 条目按纪律移除）；删除仓库根目录一个入库的垃圾文件（文件名是一条 SQL）。测试：范围回归 310 passed；新增 39 例（`test_strategy_v733` 20 含暴露保持 4 例 / `test_efficacy_v733` 19）。**上一版 v7.31.5**：修「同一门禁两套实现」的双源漂移：GitHub 的 `layer1-lint-contract` 跑 `scripts/ci/gate-lock-drift.sh`（旧版，整文件逐行 diff 含版本号），GitLab 跑 `scripts/gitlab/gate-lock-drift.sh`（v7.31.1 已改为只比对包名集合 + 以锁文件为约束）。同一个 commit，GitLab 342/343 全绿、GitHub 红，且红的原因与产品改动无关——上游 akshare 刚发 `1.20.74→1.20.75`，旧版把上游发版当成漂移。现把 `scripts/ci` 版改为**转发**到 gitlab 版（单一来源，以后只改一处），本地 `bash scripts/ci/gate-lock-drift.sh` 输出「依赖锁无漂移」。教训与 v7.31.1 的 `module_size_allowlist.py` 同源：**同一判据两处实现，必然分叉**。上一版 v7.31.4 指标卡栅格「同行等高」补丁：用户报障「策略概览 → 概览」第 4 张卡（93 当前在池股票 ↑48）比同排高 25px。根因三层：① 趋势胶囊走 StatCard **默认插槽**，独占一行；② 组件内 `value → delta → label → slot` 全纵向堆叠，带角标=3 行；③ `.dashboard-grid` / `.qc-stat-row` 在 v7.29.1 被设成 `align-items: start`，行内不等高无人兜底。修法：StatCard 新增 `.qc-stat__main` 行（数值/涨跌/`#meta` 具名插槽同排），两个指标卡容器改 `align-items: stretch` + `.qc-stat{height:100%}` 并从 `start` 名单移出（混合内容栅格保持 `start`），4 处内联角标改 `#meta`（策略概览趋势胶囊 / 执行看板状态图标 / 研究页状态点），执行看板 2 处旧 `.stat-value/.stat-label` 归一为 `.qc-stat__value/__label`。顺带修周边缺陷：`.stat-trend.up` 原用 `--success-text`（绿），与同页「池变动」的「涨=红」相反 → 改 `--market-up/down-text` + `color-mix` 派生底色（深色自动跟 `#ff8080`）。新增闸门 `tests/e2e/stat_row_gate.py`（按 top 分行断言同行高度差 ≤1px，兼查标签截断与内容溢出），已接 GitHub Actions `e2e-visual`。实测：策略概览 `[79,79,79,104]→[80,80,80,80]`、执行看板 `[92×4]`、日历股票池 `[38×4]`、短线 `[90×5]/[90×3]`、智能评估 `[79×6]`；1440/1024/390 三视口溢出均为 0。回归：全量 5172 项，唯一失败为本地数据漂移（`data/groups.json` 残留「评股」，`data/` 已 gitignore，非代码）。上一版 v7.31.3 两项体验需求：①「7 天免登录」—— 新增 REMEMBER_TOKEN_EXPIRE_MINUTES=10080，login_user 按勾选签发 7 天/24 小时令牌，**只延长令牌不保存口令**（自动填充交给浏览器密码管理器）；登录页勾选默认开（五语）；存 quant_token_expires_at，启动时用 core.isSessionExpired 先判过期再渲染主界面，避免"先闪一下再被 401 踢出"。② 股票列表密度 —— 进出池徽标原先挤在名称行（4 字名称 56 + gap 4 + 徽标 44 = 104 > 92px 信息列，名称必然被省略），改为与「N 策略」在策略区左侧纵向两行（宽仍为 --qc-stock-badge-w，不占策略网格），名称独占信息列整宽；行高与三档密度令牌未动，虚拟滚动不受影响。实机 8 行抽样名称均未截断。回归：认证+结构门禁 239 passed。上一版 v7.31.2：v7.31.2 补齐 v7.31 被 CI layer2 打回的 **16 项结构门禁**，其中三项是真缺陷：① 研究页模板引用 `credibilityAudit*` 但 `app-logic.js` 的 `qcState` 未暴露 → 审计面板整块**静默不渲染**（本项目经典坑：模板引用未接线标识符时 Vue 丢弃子树且无报错）；② 类名 `qc-stat-textual` 迁为 `variant="textual"` 后**契约样式未实现** → 文本型指标字号降档丢失（视觉回退）；③ `.qc-audit` 只有子类无基类、模板用了不存在的 `mt-12`。其余为门禁口径过时（进度条改 `qc-task-progress`、表格改 `qc-data-table` 的 `:rows`、页头改 `qc-page-shell`）与登记项（`backtest.py` 798 行 / `factor_ic.py` 707 行登记 v7.32-T1 待拆、静默 except 写明原因、`qcState` 键数 578→582 登记、组件指纹基准重建）。另把超限白名单抽为 `scripts/module_size_allowlist.py` **单一来源**，消除「测试绿、五维红」的双源漂移。本地 405 项（定向回归 + 全部结构门禁文件）通过。上一版 v7.31.1 依赖锁刷新：v7.31.0 打 tag 后 CI 的「锁文件未漂移」门禁红，根因是 `requirements.in` 写 `fastapi>=0.100.0` 无上界、锁文件为 12-04 快照，上游 12-07 发布 patch 后重新解析即不一致（**非代码缺陷**）。刷新三处：`fastapi 0.165.1→0.165.2`、`opentelemetry-api 1.45.3→1.46.1`（fastapi 传递）、`filelock 4.3.2→4.3.3`（dev / cachecontrol 传递）。已装新版本本地回归 41 项通过，确认兼容。上一版 v7.31.0「可信度重建 · 视觉体系落地 · 研究工作台」：**A 线 11 条计算口径修复**（参数敏感性删除伪公式改真实重跑 / 分层回测改「每期等权→期序列复利」+ Spearman 与价差 t 检验 / 多窗口收益改真实 shift(-N) 且无价格数据时诚实降级 / 基准净值首项与复利年化按日期 join / 停牌 ST 与涨跌停读真实字段并输出约束覆盖率 / 成本模型贯穿主回测并落版本 / 日期解析改 bisect 且回显请求日与实际日 / Sharpe·Sortino·盈亏比·换手统一口径 / IC 四位小数 + Newey-West t + FDR 校正 / 幸存者覆盖率如实披露 0.1434%(8/5577) / 引擎与口径版本双轨落库）；**B 线视觉体系**（7 个契约组件 PageShell/StatCard/DataTable/ChartCard/FilterBar/TaskProgress/DialogShell 全部接入，手写 stat-card 69→0；双轨 research-dark|light 令牌与切换；图表色值零非兜底硬编码；新增运行时模板编译门禁 39 模板；16 张 Playwright 视觉基线含亮暗双轨；指标按决策/解释分层）；**C 线研究工作台**（DSR/PBO-CSCV/Bootstrap 审计 API + 前端审计面板；`research_conclusion.py` 输出「可用/观察/不可用/不足以判定」+ 逐条判据，DSR 未过 0.95 即使盈利也判不可用；研究域 6 成员锁定测试；策略市场官方种子幂等发布）。**未完成**：B7 系统配置页分区重构、C6 研究记录详情结构化（延至 7.32.0）。上一版 v7.30.2：股票列表状态徽标统一为「新入池/已出池」，移除重复原因标签并修复行高溢出；v7.30.1：旧格式持仓目录按生效日映射 + 冻结集合优先；v7.30 日历持仓口径与「新入池/已出池」修复（目标日单行落盘/空结果合法/冻结集合/日周四集合/周期全量差集/调度校验/日历降级）；上一版 v7.28.0 — v7.24~v7.26「可信度重建与体验迭代」：回测执行口径/样本披露/前视与可信度护栏、行情时效与模拟标识、持仓组网、收盘预计算与缓存角标、研究域统一骨架、迭代门禁与发布收敛、回测结果三入口删除（含批量/审计/legacy 只读）、股票列表策略区收窄与信号四档配色、形态自选/设置紧凑/配置表格化。上一版 v7.23.0 — v7.22 UI 细节修复（股票行字号/矩阵间距居中、问股历史归属迁移与管理员全量视图、回测对比卡片化、研究历史中文名、健康摘要垂直居中）； v7.21 择时矩阵单元格统一为「动作·强度档」单标签（强/中/弱不再外置），矩阵下发同源图例；上一版 v7.20 择时信号字典；v7.19 结构收口与体验优化 — v7.18 按域懒加载(system/ai/research/shortterm 四 chunk)/表格骨架屏/涨停池分页/个股行统一; v7.19 建仓模块(portfolio_plan)/美林时钟四象限与数据新鲜度/虚拟滚动行距/回测默认18个月·100万/短线错误分级/术语中文映射; 上一版 v7.15.0 — **v7.14 策略研究模块改进 (FR-1~FR-10) + v7.14.1 深度试用修复 (回测指标×100 错位 / 回测净值图时序竞态 / core.authHeaders 缺失致研究历史·回测记录·运维导出等 8 处 401 静默空 / 切换策略因子下拉重置 / 回测结果落 backtest_history)**; 上一版 7.12.0: 6.6 五项用户反馈修复 + 全面优化评估落地** (① P0-1a/1b 自选列表不渲染 —— 实测复现: 模板引用未接线的方法时 Vue 在 render 期抛错并**静默丢弃整个子树**, 标题与工具栏正常、列表区 DOM 全为 0、无红色报错, 与用户现场现象完全一致; 治理: 补齐 4 层接线 + 纯函数降级渲染 (`watchlist-render-core.js`, 超过阈值改普通流式列表) + 渲染守卫面板(「自选列表未能渲染」+ 导出诊断 JSON + 重新加载) + 实时报价四态文案(`realtime-lifecycle-core.js`); 门禁 20 例 node + 13 例 pytest ② 一级菜单「策略」→「策略概览」(五语 + 移动端 tab; 同词不同义的 exec.strategy/glossary 不动) ③ 美林时钟历史与现状重算 —— akshare 2026-10 版实测四类根因: 列名漂移(制造业→制造业-指数 / 全国→今值 / M2同比→货币和准货币(M2)-同比增长) / 降序帧取错(GDP 取到 2006 年) / **抓取失败写 0 再覆盖默认值**(PMI/CPI/PPI/GDP/M2 全变 0 → 全期误判衰退) / 函数名变更(industrial_production→_yoy, 直接属性访问会连累整批); 修复后 PMI 50.1 / CPI 0.1 / PPI -3.6 / GDP 5.0 / M2 7.2 / LPR 3.0·3.5, 阶段由「衰退」更正为「复苏」; 按 D4 **零删除**归档 64 条快照(100→100 条)+「数据订正于 2026-10-30」角标 ④ 市值与多周期涨跌幅 —— 修 **指数成交额 10 倍虚高**(tushare amount 单位千元, 千元→亿元须 /1e5, 旧代码 /1e4 → 71,562亿 vs 真实 7,156亿); 新增 total_mv/circ_mv(万元→亿元 /1e4) 与 日/周/月/季/年 涨跌幅(自然周期口径, ≤2 位小数), 指数显示「指数不适用」, K 线 tooltip 同步展示 ⑤ Element Plus el-radio/el-radio-button label→value 迁移 21 处/5 文件(2.6+ 弃用, 升级后值会恒为 undefined); 运行时验证 v-model="intersection" 精确选中第二项、零弃用警告) — **6.5.8 视觉原子层批次C（排版）** (① 字体栈固定中文回退序 —— `Inter` 已由 `@fontsource` 自托管随构建打包, 真实问题是 `SF Pro Display`/`Hiragino Sans GB` 只在部分 macOS 存在, Windows/Linux 静默落到下一档导致汉字字宽/换行跨机不一致; 两处字体栈 (`--qc-font-sans` / `--qc-font-display`) 统一为 `'Inter','PingFang SC','Microsoft YaHei','Noto Sans SC',sans-serif`, 设计稿以雅黑为准; 门禁 `tests/test_font_stack.py` 4 例 (F1 字族可加载 / F2 Inter @font-face+swap / F3 无外部字体 / F4 中文回退含双平台) ② 字号阶梯 10 档 → 6 档 12·14·16·18·22·28 —— 原 12↔13↔14 相邻不可辨、20 是补丁档 `lg2`、40 的 `icon` 混在字号阶梯里; 旧名保留为别名 (`sm`=14, `3xl`=28) 故 616 处业务引用无需批量改, 删 `lg2`、`icon` 改名 `--qc-icon-size`; 门禁 `tests/test_type_scale.py` 6 例 ③ 新增排版角色层 5 令牌 (`--font-role-page-title/card-title/data-value/label/caption`), 页面层新代码只引用角色层, 老代码渐进迁移 ④ 字重纪律 —— `.card-title` 600→500 (18px 保持), 用尺寸而非字重建层级; 双轨 `--font-*` 别名收敛留 6.5.9) — **6.5.7 视觉原子层批次B（按钮与玻璃）** (① 主按钮单一体系 —— `themes.css` 用 9 处 `!important` 把 `.el-button--primary` 覆盖成 soft 浅底彩字, 同时整套实心令牌 (`--btn-primary-bg/color/hover-*/active-*` 7 个) 无任何消费方; 删死令牌, 实心组收敛为单一 `--primary-solid` (承载 EP 主色桥 Switch/Slider/Progress 与页面级实底 CTA), 主按钮形态改由 `components.css` 的 `--el-button-*` 变量单点驱动 (双源消除); 门禁 `tests/test_button_tokens.py` B1/B2 ② 控件尺寸归一 —— `.el-button` 显式 `height: var(--qc-ctrl-h)`、字号统一 `--qc-font-size-base`、圆角 6px→`--qc-radius-medium` 8px (与输入框一致), 修掉"靠 padding 推导高度" ③ 暗色实底去高亮 —— `hsl(h,85,65)` 相对卡片 4.09~10.46:1 是全屏最亮元素 (过曝), 改 `hsl(h,45,39)` 落在 1.8~3.9:1, 数据本身成为最亮层 ④ 玻璃收敛 —— 暗色 `--glass-bg` `rgba(28,27,24,.82)` → `rgba(44,42,35,.90)`, 叠底后相对画布 1.28:1 (≥1.25 层级阈值); 单选按钮改实底 (`backdrop-filter` 仅留给浮层); 门禁 `test_button_tokens.py` B6/B7 + `test_glass_tokens_622.py::test_dark_glass_layer_separation`) — **6.5.6 视觉原子层批次A** (三处"层级在数学上不存在"的收敛: ① 面层级阶梯 —— 画布↔卡片 1.04:1 / 卡片↔凸起 1.10:1 低于肉眼阈值 (~1.25), 改画布下拉至 1.21、暗色凸起提至 1.20; 新增门禁 `tests/test_surface_ladder.py` 4 例 ② 容器描边 `--qc-border` 1.90(亮)/2.14(暗):1, 是唯一分层载体却低于 WCAG 1.4.11 的 3:1; 改为按色相求解 (`_borderL`, 与品牌色同套反解思路 —— 固定明度下滑色相只有 2.47:1), 现 2.87/3.0; 门禁 `test_dark_residue.py::test_container_border_contrast` ③ 暗色海军蓝残留 —— `--card-border`/`--surface`/`--bg-code`/`--text-disabled` 四项未被 `generateDarkTokens` 覆盖, 回落到 themes.css 的冷蓝硬编码 (#1a2a44 1.16:1 / #0f172a 1.07:1), 在暖褐卡面上等于不存在; 改由运行期提供并统一到色相联动暖中性族 (含 body 文字/导航文字/图表轴网格), 死值清理门禁 `test_dark_residue.py::test_dark_block_has_no_navy_literals`; Gate0-D1a 定稿: 原硬约束「暗色统一蓝底」运行期从未成立, 现明确为"色相联动极低饱和中性"; 连带重解 `--primary-text`/`--qc-ring`/`--border-control`/`--text-disabled`/`--text-tertiary` 于新画布; 详见 `docs/DEV-PLAN-VISUAL-6.5.6.md` + `docs/TEST-PLAN-VISUAL-6.5.6.md`) — **v6.4 可用性与信任收口** (八条 FR: ① 研究概览永久骨架屏 —— 13 个加载器共用单序号计数器, 后发请求顶掉前发序号、而 `finally` 复位被 `if (seq === _s.n)` 守卫拦住, 加载态永不归零; 改按加载器独立计数器池 + 无条件复位 + 15s AbortController; 门禁 `tests/test_research_loading.py` 12 例 ② WS 依赖缺失静默降级 —— `websockets`/`wsproto` 未装时行情 WS 起不来且无提示; 自检加 `ws_dependency` / `ws_route` 两项, 降级帧带 `reason` (`non_trading_hours` / `upstream_unreachable`), 前端细条按原因出文案 ③ 二级页签溢出控件形同虚设 —— 溢出检测只在 onMounted 与 window.resize 时算, 首屏落在无页签的一级页时不渲染标签条、之后切页永不重算; 改 `watch([tabs, currentSubPage], flush:'post')` + nextTick/rAF + 补挂 ResizeObserver + Home/End 键 ④ 详情头去实心金渐变, 改卡片底 + 1px 描边, 数值 `nowrap` 不折行 ⑤ 数据新鲜度「体系自我通过」 —— `expected_latest` 取自数据自身最大值, 基准与数据一起停更时恒判 fresh; 引入 `unknown` 状态 + 交易日历滞后判定 (`calendar_stale` / `_weekday_gap`) + 顶栏陈旧横幅 (`DataStaleBanner.vue`, 日期天数一律来自 API); 门禁 `tests/test_freshness_guard.py` 8 例 ⑥ 弱口令告警回传真实命中值 —— 原固定按 `admin/admin123` 校验所有账户, 访客弱口令永不触发; 改按 username 映射的候选表 ⑦ 依赖环境一致性门禁 —— `requirements.lock` vs 实际安装逐包断言, 不符即升级失败 ⑧ 视觉回归可信化 —— 旧脚本点 `.nav-item` (被 SFC 覆盖的死选择器) 导致导航从未生效, 11 张「基线」实为同一页面; 改期望状态驱动断言, 不达标不产图不写基线, 错误基线归档 `baseline-v6.3.6/`) — **6.3.6 密钥与离线缓存安全加固** (承接 6.3.5「眼睛点不动」修复后暴露的两处凭据暴露面: ① 后端 `GET /api/market/tushare/config` 原样回传 `settings.TUSHARE_TOKEN` 明文 —— V4.0 需求2 掩码口径的漏网之鱼, 且前端 `tushareConfig` 从未渲染该值属无谓暴露; 改 `mask_secret` 展示 + POST 对齐 `is_masked_form` 口径 (旧 `endswith('***')` 判断对 mask_secret 形式永不成立, 改掩码后会把掩码当真值写入) ② PWA Service Worker 原把全部 GET `/api/*` 写进单一缓存、断网无条件回放, 而 Cache API 的键只有 URL (不看 Authorization, 响应头仅 `Vary: Accept-Encoding`) → 实测「管理员点过编辑密钥 → 同浏览器切访客会话 → 断网点编辑密钥」即拿到管理员完整 API Key (无凭据/伪造凭据同样命中); 改为: 敏感端点 (密钥/凭据/配置/用户目录) 不缓存不回放 + 其余 API 按 JWT `sub` 分区缓存 (跨身份不可能命中, 同用户重新登录仍命中同一分区) + 无命中回 503 空态 + 回放打标 `X-QC-Cache` + 登出清理 API 分区缓存; 业务只读数据 (日历视图/仪表盘/K线/新鲜度/任务队列) 离线可读能力不变 ③ `/api/*` 统一 `Cache-Control: no-store`; 新增门禁 `tests/sw_api_cache_core.test.js` + `tests/test_sw_api_cache_guard_636.py` + `TestTushareConfigMasking` 5 例) — **6.3.5 密钥查看/编辑修复** (用户反馈「系统配置 → AI 服务 / 数据源 点击眼睛无法查看密钥、无法编辑密钥」; 根因: 前端 6.9.4 对齐 Element Plus 2.14.5 样式表后新增 `.el-input.is-disabled .el-input__suffix-inner{pointer-events:none}`, 而密钥输入框锁定态为 `:disabled="!xxx._editing"`, 写在 `#suffix` 内的「编辑密钥」el-button 与 `.key-reveal-toggle` 眼睛继承 `pointer-events:none` → 未解锁时两者都点不动, 形成死锁; 修复: 解锁/查看控件移出 `#suffix`, 落在同一行 `.key-field-row` 容器 (禁用控件不承载可交互后代), layout.css 补落位样式; 回归门禁 `tests/test_key_reveal_clickable_635.py` 三条: 控件在 key-field-row 内 / 禁用输入框 suffix 无交互控件 / key-field-row 样式已定义) — 6.3.X 三批次全部完成: **6.3.1 交互与体验一致性** (T-6.3.1.1 原生弹窗清零; T-6.3.1.2 长列表虚拟滚动覆盖; T-6.3.1.3 四态一致 + 模板编译门禁; T-6.3.1.4 无障碍收尾; T-6.3.1.5 i18n 五语收敛; T-6.3.1.6 便捷性补齐: 命令集/右键菜单/快捷键接线; T-6.3.1.7 拆分产物覆盖率门禁) → **6.3.2 效率与可靠性** (T-6.3.2.1 日志口径统一+三路径结构化字段; T-6.3.2.2 备份校验接入调度; T-6.3.2.3 健康与新鲜度联动告警; T-6.3.2.4 日志轮转复核; T-6.3.2.5 热点 P95 扩展+索引复核; T-6.3.2.6 体积守门) → **6.3.3 智能化收敛与收尾** (T-6.3.3.1 AI 降级口径统一; T-6.3.3.2 AI 观测: 调用次数/耗时/失败率进用量统计+比例偏高提示; T-6.3.3.3 文档交接; T-6.3.3.4 双端回归与发布演练); 承 6.3.0 结构分治基座 (前端 app-logic/系统页/研究页/策略页/自选/AI 页/短线页与后端大模块按职责拆分至 ≤700 行 + 按域片段化与装配契约对拍; 静默异常 31→7 分级治理); 规划见 docs/PRD-6.3.X.md + docs/DEV&TEST-PLAN-6.3.X.md
> **v7.40.1 (2026-12-14)**: 修一个「功能完全不可见」的真缺陷 —— **K 线形态标注从上到线起就没显示过**。根因：v7.40.0 的 `pattern-marks.js` 只提供了 `buildMarks` / `loadPatterns` / `ensurePanel` 等零件，而**全前端没有任何一处调用 `loadPatterns`**；`charts.js` 里那几个代理函数写完就没人用，于是 `events` 恒为空数组 → `if (_marks.length)` 恒假 → 不 push series → 图上永远没有标注；同时面板只在「有标注」分支里创建，用户连开关都看不到，形成死锁。为什么 CI 全绿：Node 断言只测了 `buildMarks` 的纯函数正确性（输入假 events 输出箭头），**没有一条断言检查「渲染时是否真的会取数」**——和 v7.40.0 的 `frames` 越界导入同源，都是「零件对、接线没测」。修法：收敛成 `mount(chart, tsCode, period, ctx)` 一个入口（建面板 → 取数 → 按 `series.id='qcPatternMarks'` 注入，按 id 合并避免叠加）；`charts.js` 在 `chart.setOption(option, true)` **之后**调用（notMerge 会清掉旧 series，必须每次重挂）；`detail.js` 传入 `tsCode`；顺带把面板改为按 `chart` 实例存（`WeakMap`，个股/指数互不覆盖）、事件加 `code:period:set:limit` 内存缓存、请求 `limit` 对齐 K 线根数（原先 K 线只取 60 根、形态按 250 根回，必然大量事件落区间外被丢弃）。补 2 条测试：`tests/pattern_mount_core.test.js`（假 DOM+假 fetch，断言取数、series 注入、面板创建、缓存命中、区间外丢弃）与 `tests/test_pattern_mount_core.py`（断言调用出现在 `renderKlineChart` 内且位于 `setOption` 之后、`detail.js` 确实传 `tsCode`）。**已验证有效性**：把调用注释掉，第二条断言立刻红（substring not found），恢复即绿。本地 142 passed；流水线待跑。
> **v7.40.0 收口 (2026-12-14)**: 长期迭代首轮落地，形态与信号框架从「评估 → PRD → 计划 → 编码 → CI → 双机部署」走完整条链。**交付**：形态引擎（TA-Lib 61 形态单一事实源、稀疏事件、五周期聚合、三级上下文过滤 `ctx_level` 0/1/2、`cache` 缓存与 degraded 降级）；前端标注层独立模块 `frontend/js/pattern-marks.js`（箭头+2 字缩写、极值外扩 0.3×ATR、同根合并、实心=三级全过、右上角胶囊面板、分组互斥）；信号框架八件（道氏 HH/HL、ATR/KC/Donchian/ADX、九转 Setup9/Countdown13/TDST、Ichimoku 位移 +26 越界不渲染、缺口四分类+回补、MTF 共振）；RS 双口径与自研趋势拐点（含敏感性接口）；缠论（分型→笔→中枢）、谐波、SMC、VCP；研究模式四框架（默认关、不进选股）。**质量**：新增 76 条测试 + 4 个门禁（未来函数截断 diff=0 / 与 pandas-ta-classic 核心 8 形态一致率 100% / 文案禁词 / 视觉规则）；TA-Lib 61 形态 × 3000 根 = 5ms；`600519` × 250 根 → 38 事件（ctx 0:10 / 1:24 / 2:4）。**部署冒烟修一个真缺陷**：`frames/service._load` 用 `from ..periods`，而服务以 `python backend/main_new.py` 启动、`backend` 非包 → `/api/market/frames/*` 全量降级；改顶层导入并补 4 条**只 mock 取数边界**的测试（此前 API 测试把被测对象自身 mock 掉，等于该路径零覆盖；已验证改回错误写法会立刻变红）。**流水线**：435（实施）与 436（bump）四阶段全绿；此前 5 轮红过的原因均为真问题（锁名大小写 / sha1 触发 B324 / charts.js 超 700 行 / 未定义 class）。**双机部署**：本机 ops 与 ubuntu（`~/dsh-workspace/quant-calendar-{dev,ops}`）均到 `5c5e623a` / 7.40.0；ubuntu 走 `git bundle` + SFTP（内网 GitLab 从 ubuntu 不可达、GitHub fetch 超时），Python 3.14.4 系统环境补装 `ta-lib 0.8.4`（cp314 manylinux wheel）；ops 重启后 `version=7.40.0`、自检 `ok=9 warn=1 fail=0`，服务层实测 patterns 38 事件 / frames 五框架无降级。**未完成（如实标注）**：全市场日线灌入 DWH 与预计算脚本（当前由接口级缓存承担）、VCP 样本外回测、SMC 人工一致性、九转与云图券商对拍。
> 需求轮 3 (2026-09-21): 视觉分量专项 — ① 美林阶段徽标（概览今日一屏 + 美林时钟页）由「后端实色作底」改浅色阶段底 + 去粗体；② 大盘行情删除「普涨行情」独立渐变横幅，判断文字+均值涨跌并入状态行；③ 新增 `--bar-*` 令牌族，21 处细长条填充改「实底 62% + 卡片底」柔和档（顺带移除死 token `--gradient`）；④ 9 处在线的重色块（toast/计数徽标/版本徽标/会话气泡/资产排名）改「浅底彩字」。详见 docs/EVAL-UI-ROUND3.md，门禁 tests/test_bar_fill_softness.py
> **v6.4.0 收口 (2026-10-19)**: 八条 FR 拆为 8 个 commit — `00e558ed` FR-6.4.6 / `9646a028` FR-6.4.2 / `c332f6d1` FR-6.4.7 / `50d6958b` FR-6.4.5 / `cf6df01a` FR-6.4.1 / `4ce7e4f0` FR-6.4.3+FR-6.4.4（共用 header.css，合并） / `9eea1bec` FR-6.4.8 / `572b06f0` 发布收口（版本号/文档/dist）。部署验收 9/9（证据见 `docs/TEST-PLAN-v6.4.md` §9.1；回滚演练 39.2s / 54.5s 内恢复，预算 300s，用 `scripts/rollback_drill.py` 可复跑）。`pytest tests/ -m "not e2e"` = **3739 passed / 18 failed**，18 项全部为环境类（CRLF ×2 / 本地 .env 与 groups.json ×3 / 缺 akshare ×1 / 联网数据源 ×11 / 需常驻服务 ×1），逐条归因见 TEST-PLAN §10。**已推送远端** — 2026-10-19 同步至 GitHub 与群晖（`master` 与 `release/v6.4` 均指向 `3d071930`），ops 运行目录 426 个代码文件与 `3d071930` 零差异，服务 `6.4.0` 重启后自检 `ok=9 warn=1 fail=0`。
> **v6.5.6 部署收口 (2026-10-27)**: 批次A 已上 ops(8000)。dev→ops 同步后 `themes.js`/`tokens.css`/`themes.css`/`main_new.py`/`frontend/dist/index.html` MD5 全一致；前端重建产物 `index-KFjtqtVL.js`(1.05MB) + `index-Buo7wCeI.css`，旧 chunk 已清理；ops 服务重启后 `/api/health` = `version=6.5.6 status=ok ok=9 warn=1 fail=0`，`/sw.js` 注入 `APP_VERSION='6.5.6'`（缓存自然爆破），静态资源 200。亮色无头截图确认画布暖灰(hsl 45,16%,91%)/卡片纯白/页脚 v6.5.6；暗色仍为令牌级+门禁验证（浏览器截图能力不可用，证据等级 B）。注：robocopy 会把 dev `.env` 覆盖到 ops，本次已还原为 `PORT=8000 / DEBUG=False / CORS=http://localhost:8000`，后续同步须加 `/XF .env`。回归 `pytest tests -m "not e2e"` = **3896 passed / 2 failed / 7 skipped**，两项失败均为"需常驻服务"(URLError 10061)，启动 dev(8001) 后复跑分别 3 passed / 1 passed → 实际 3898 passed / 0 真实失败。
> 近期修复 (2026-09-20): ① **登录页记住用户名** — 前端新增 localStorage `qc_login_username` 回填 + 输入框补 `name`/`autocomplete` (修复「输入用户名无法保存」) ② **美林时钟双栏回退** — 用户反馈中栏效果不好, 已恢复原样式 (2 列网格 + 弹窗详情)
> 同步状态: **本地已推 GitHub + 群晖至 `3d071930` (v6.4.0)**；`master` 与 `release/v6.4` 双分支一致；本地 8001(dev)/8000(ops) 双环境均已到 v6.4.0。**GitHub 走 SSH**（HTTPS 被本机代理返回 502，`origin` 已固化为 `git@github.com:...`）。
> 数据源架构: **sxsc-tushare 优先**(短线三池/龙虎榜/指数/资金流/业绩), 6 位代码自动规范化, 客户端缺失源不记失败
> **配色专项 (V6.10, 2026-09-21)**: 评估报告 `docs/EVAL-UI-COLOR-SYSTEM.md` + 冻结决策 §5.0; 已交付 A/B/C 三批 (`745ddec`/`f545805`/`9baa901`), D 批为门禁与文档。要点: ① 深色表面统一到「色相联动暖中性族」(删除海军蓝硬编码面) ② Element Plus 变量桥明暗全量接通 (修 `.el-range-separator` 1.28:1、ElMessage 2.04–2.80:1) ③ 语义收敛为唯一槽位 `--state-{k}-{text,tint,solid,on-solid}` ④ 焦点环/控件边界/文字链接走对比度求解 ⑤ 涨跌拆「填充/文字」档 ⑥ 图表改跨色相定性色板 ⑦ 新增「中性无色相」品牌档 ⑧ PWA `theme-color` 动态化 + 系统主题实时跟随 ⑨ token 治理: 悬空引用 0 / 死 token 4 / 门禁口径硬编码 0

---

## 1. 项目概况

面向 A 股的量化决策辅助工具：**美林时钟(宏观周期) × 多策略选股 × AI 评估 × 策略研究 × 短线复盘**,结果集中在日历界面。

- 技术栈: FastAPI + SQLite(WAL) + Python 3.13/3.14 / Vue 3 SPA(Vite 构建) / Element Plus / ECharts
- 数据源: sxsc-tushare → tushare → akshare 三源热备(短线东财→同花顺/tushare 兜底)
- 部署: 双环境(dev/ops) + GitHub + 群辉 NAS Git + Docker(ghcr.io 未推)

## 2. 版本里程碑 (V4.0 → V5.6.0 全部完成)

| 版本 | 主题 | 关键成果 | tag |
|---|---|---|---|
| v4.0.x | 完全体平台 | 策略平台/完全体闭环/开放平台/时间轴重设计 | v4.0.0 |
| v4.1.0 | 安全加固 | 敏感端点 deny-by-default / SSRF / JWT 会话 / 口令策略 / 限流实化 | v4.1.0 |
| v4.2.0 | 逻辑通畅 | ops 注入复活 / WS 依赖 / 竞态保护 / 登出双清 / 侧栏持久化 | v4.2.0 |
| v4.3.0 | 首屏分包 | Vite 构建层 / 页面懒加载 / dist 入库 | v4.3.0 |
| v4.4.0 | 体验筑基 | 令牌体系门禁 / dark 令牌层 / WCAG 对比度 / 主题收敛 | v4.4.0 |
| v4.5.0 | 便捷收尾 | 美林快捷入口 / 登录并行 / 按钮反馈 / ai_models 拆分 / CI gate | v4.5.0 |
| v4.6.0 | 美术打磨 | 间距 4px 网格 / 动效统一 / 排版令牌化 / 配色门禁 | v4.6.0 |
| v4.7.x | 数据真实化+并发安全 | 选股池真实轮动 / 年视图 32 倍提速 / 引擎异步化+原子写 | v4.7.0/1 |
| v4.8.x | 时间轴个性化+暗色质感 | 阶段详情弹窗 / dark-pro / 默认活力金 | v4.8.x |
| v4.9.x | 执行看板+稳定修复 | 执行看板/研究概览/回测历史 / 系列修复 | v4.9.x |
| v5.0.x | 稳定性与数据可靠基座 | 数据资产/自愈/回测/风险组合/通知/性能/协作/RBAC | v5.0.11 |
| v5.1.x | 策略研究主线 | 研究基座/因子/回测严谨/组合风险/流程闭环/复盘结构化 | v5.1.5 |
| v5.2.0 | 短线数据基座 | 三池/梯队/龙虎榜/板块资金/交易日历/迁移0004/API/前端/盘后入库 | v5.2.0 |
| v5.2.1 | 派生情绪指标与盘面 | 赚钱效应/晋级率/连板溢价/情绪周期/市场事实/验证条件/热度/板块资金子页 | v5.2.1 |
| v5.2.2 | AI 多视角复盘与闭环 | 多分析师/裁判/反思/盘中核验/样本统计/归档漂移/追问聊天/历史检索/webhook | v5.2.2 |
| v5.2.3 | 数据源兜底+UI 优化+菜单重组 | 同花顺/tushare 兜底/lhb 500 修复/三页 UI/菜单重组/高效加载 | v5.2.3 |
| **v5.2.4** | **联动·风格统一·打磨** | 子页日期共享/弹窗跳日历/核验闭环/状态条/overview 缓存/梯队图过滤/活跃方向联动/摘要条/分页 | **v5.2.4** |
| **v5.3.0** | **工程卫生** | Pydantic V2 迁移/锁上界解除/测试隔离/jobs worker 停机/DDL 收归迁移(0005)/审计日志轮转/i18n 缺词守卫 5 语 | v5.3.0 |
| **v5.3.1** | **体验统一** | 页面头全站统一/空错态收敛/短线 3 步引导/无障碍收尾 | v5.3.1 |
| **v5.3.2** | **视觉设计系统** | 语义配色令牌+涨跌强弱/ECharts 专业图表/信息密度三档/动效令牌统一 | v5.3.2 |
| **v5.3.3** | **命令面板扩展** | DEFAULT_COMMANDS 12 条 + Ctrl+D/E/G | v5.3.3 |
| **v5.3.4** | **性能与容量** | 体积预算/虚拟滚动守护/缓存失效中心/热点索引 0006/CI 性能门禁 | v5.3.4 |
| **v5.3.5** | **智能决策** | AI 归因/今日一屏信号化/胜率趋势/报表 HTML/语义令牌涨跌分档 | v5.3.5 |
| **v5.3.6/7** | **运维发布** | 数据旧了告警/隧道文档/回滚演练/SLO | v5.3.6/7 |
| **v5.3.8** | **短线修复** | K线加载修复(新浪源 fallback)+ 盘中核验抓实时池 | v5.3.8 |
| **v5.3.9** | **token 污染修复** | 测试写真实配置+隔离+回退三缺陷; _is_valid_token 回退 .env | v5.3.9 |
| **v5.3.10** | **sxsc 优先调度** | 涨停/跌停/龙虎榜 sxsc 最先 + 业绩预告/快报展示 | v5.3.10 |
| **v5.3.11** | **6 位代码规范化** | _normalize_ts_code + 5 个 _fetch_* 入口, 修复 K线/因子空数据与三源冷却级联 | v5.3.11 |
| **v5.3.12** | **数据字典补全** | 5 类 26 字段 → 11 类 71 字段, 与真实模块键对拍守护 | v5.3.12 |
| **v5.3.13** | **健康统计优化** | 客户端缺失源不记失败, _source_client_ready + 7 处遍历跳过 | v5.3.13 |
| **v5.5.0** | **版本编号并入 5.X** | 原 6.x 开发线(6.0~6.9.6, 期间无 tag)整体并入 5.X 序列, 以 v5.5.0 为汇合点; APP_VERSION 6.9.6→5.5.0; 两远端 master + tag 对齐 | v5.5.0 |
| **v5.6.0** | **交互体验与信息呈现优化 (v5.15)** | F1 0%共识移除 / F2 组配置首屏可见性兜底 / F3 美林时间轴优化 / F4 弹窗样式 / F5 重点跟踪列表网格化 / F6 顶部标签溢出(更多▾+滚动按钮) / F7 短线双栏 / F8 基础配置更名 | v5.6.0 |
| **v5.6.1** | **详情内嵌双栏工作区 (v5.16)** | 大盘行情/策略共识TOP5/策略共识榜/量化日历(全部·新入池·当前持仓·已出池) 中栏列表+右栏详情内嵌面板; 默认显示首条, 切换跟随; 内嵌模式无关闭按钮; 配置可回退弹窗(界面与个性化); 移动端≤1024px 强制弹窗; C4-A 指数详情一并双栏 | v5.6.1 |
| **v5.17** | **中栏美化/默认宽度/拖拽调宽 (v5.16.1 + 5.6.1-3)** | 四大池标签横跨双栏顶部公用空间; 中栏主题适配美化(卡片化/滚动条/选中态, 全 CSS 变量适配明暗); 默认宽度 260/250→320px; **拖拽调宽(下限=默认, 上限=50%, localStorage 持久化)**; 修复弹窗模式导航被 auto-open 弹窗拦截(!!state.detailSplitEnabled → .value) | v5.6.1 |
| **v5.17.1** | **默认分割比例 35% + 标题移除 + CI 债务** | 中栏默认分割比例改为 35%(5% 整数倍, 用户确认); 个股/指数工作区移除「股票详情分析/指数详情分析」标题(内容上移, 弹窗保留关闭按钮); **CI 历史债务清零**: 5 项 CSS 门禁(对比度/间距/排版/动效/阴影) + focus 测试兼容 fastapi 0.141(_IncludedRouter) + akshare 补入依赖声明 + 锁文件刷新 | v5.6.1 |
| **v5.20** | **评估历史/问股历史双栏** | 通用壳复用面扩至 9 处; 两页接入 (详情复用 `qc-stock-detail-dialog` 内嵌, 零新组件); 双栏自动载入首条 + 首组展开; 窄栏行压缩 (内边距/间距/字号) 消除溢出 (150px → 79px); 顺带修复弹窗态既有行裁切 (`row-height` 72 → 96) | 无(待打) |
| **v5.19** | **详情双栏全站统一** | 通用壳 `qc-detail-split` (消 6 处模板四件套重复) + 双栏推广 3 页: 我的自选 (窄栏两行适配 56→76 / 报价独占第二行 / 按钮收图标) / 美林时钟 (248 行详情内嵌化 + 自动载入当前阶段) / 重点跟踪 (档位分组保留 + 手风琴移除 + 4 列 2 行); F2 旧式回迁与 F3 StockList 多选经实测/决策撤销; F7 移出 | 无(待打) |
| **v6.1.0** | **治理基座 (6.1.X 演进线启动)** | 版本编号统一: APP_VERSION/tag/README/HANDOVER 单一来源 (`scripts/bump_version.py` + CI 门禁 `test_version_governance_610.py`) / 技术债清理: 孤儿导出 timeSinceRefresh 移除 (qcState 键 503→502) + `!important` 直写收敛门禁 (`test_important_gate_610.py`) + 死 token 白名单审计 + test_color_tokens Windows 路径修复 / 视觉回归基线扩展至 11 场景 | v6.1.0 |
| **v6.3.0** | **结构分治基座** | 前端大文件按页面/职责拆至 ≤700 行 (app-logic/系统/研究/策略/自选/AI/短线) + 按域片段化与装配契约对拍 + 单文件行数门禁 + 静默异常分级治理 31→7 | v6.3.0 |
| **v6.3.1** | **交互与体验一致性** | 原生弹窗清零 / 长列表虚拟滚动覆盖 / 四态一致 (加载-空-错误统一状态面板 + 模板编译门禁) / 无障碍收尾 / i18n 五语收敛 / 便捷性补齐 (命令集与页面一一对应 + 右键菜单链路 + 快捷键接线) / 拆分产物覆盖率门禁 | v6.3.1 |
| **v6.3.2** | **效率与可靠性** | 日志口径统一 (三路径结构化字段) / 备份校验接入调度 / 健康与新鲜度联动告警 (面板可见) / 日志轮转复核 / 热点 P95 扩展 + 慢查询索引复核 / 体积守门 | v6.3.2 |
| **v6.3.3** | **智能化收敛与收尾** | AI 降级口径统一 (结构化失败回退纯文本并标注 + 无数据说明缺什么 + 晨晚报口径一致) / AI 观测 (调用次数/耗时/失败率进用量统计 + 比例偏高面板提示) / 文档交接 / 双端回归与发布演练 | v6.3.3 |

当前 master: **v7.33.0** (APP_VERSION **7.33.0**; 8 择时策略改进与雷达效能联动; 见 docs/PRD-7.33.0-策略迭代与雷达效能联动.md + docs/EVAL-7.33-8择时策略改进评估.md)
> 前序 v7.32.0 (APP_VERSION 7.32.0; 回测四口径收敛·T+1/涨跌停约束·模块拆分) 见 docs/PRD-7.32.0-*.md
> 前序 v6.3.3 (APP_VERSION 6.3.3; 智能化收敛) 见 docs/PRD-6.3.X.md
> 前序 v6.1.0 (APP_VERSION 6.1.0; 治理基座) 见 docs/PRD-6.1.X.md
> 前序 v5.20 (APP_VERSION 5.10.0; 评估历史/问股历史双栏) 见 docs/PRD-v5.20.md
> 前序 v5.19 (APP_VERSION 5.9.0; 详情双栏全站统一) 见 docs/PRD-v5.19.md
> 前序 v5.17.1 里程碑说明 (中栏 35% 默认分割 + 详情标题移除 + CI 债务清零) 见 §4.6

## 3. 环境拓扑与同步

> **部署机已迁出本机**: 现有两台独立 Ubuntu 主机（**非 ubuntu-tce**），生产与开发分别由 systemd `--user` 单元托管，开机自启已启用。本机（Windows 开发机）只做代码与验证。

| 环境 | 主机 / 路径 | 说明 |
|---|---|---|
| ops（生产） | `evergreen@100.77.41.66` · `/home/evergreen/dsh-workspace/quant-calendar-ops` | `quant-calendar-ops.service` (:8000, `DEBUG=False`)，**覆盖式解包部署** |
| dev（开发） | 同上主机 · `/home/evergreen/dsh-workspace/quant-calendar-dev` | `quant-calendar-dev.service` (:8001, `DEBUG=True`)，**git 检出式部署** |
| 依赖包 | `/home/evergreen/dsh-workspace/qc_ws_pkgs` | 两台实例共用；**无 venv**，靠 `PYTHONPATH` 注入 |
| 备份存档 | `/home/evergreen/dsh-workspace/quant-calendar-archive/pre-<TS>[-<comp>]` | 每次升级前自动打，含 `.git` 与 `data` 以外全量 |
| GitHub | origin: `bangbang8000-cell/quant-calendar` | master 为当前开发线（HEAD 已到 v7.33.0） |
| GitLab | gitlab: `http://10.202.54.53/evergreen/quant-calendar` | 流水线主门禁；`deploy:manual` 需 runner 配 `QC_DEPLOY_DIR` |
| 群辉 | synology: `ssh://evergreenzhou@ds1522plus/volume1/...` | 用 Tailscale 别名；原 192.168.1.2 已不通 |

### 3.1 部署清单（DEPLOY_MANIFEST.json）— v7.33.0 起强制

**问题背景**：ops 是覆盖式解包，部署目录的 `.git HEAD` **不随部署移动**。v7.33.0 上线后实测 `git log -1` 停在 `d6323b2b`(7.31.5)，而 `/api/health` 报 7.33.0 —— 单看 git 会误判线上是旧版。

**机制**：每次升级在部署目录根写 `DEPLOY_MANIFEST.json`（version / git_commit / git_tag / deployed_at / package_sha256 / backup_dir），**线上版本以清单为准，不以 git HEAD 为准**。

```bash
# 服务器端执行（脚本已入库，勿再用 ~/qc_deploy.sh 手改版）
bash ~/server_upgrade.sh /tmp/qc-update.tar.gz 7.33.0 ops   # 仓库内 scripts/deploy/server_upgrade.sh
bash ~/server_upgrade.sh /tmp/qc-update.tar.gz 7.33.0 dev

# 查线上到底是什么
cat ~/dsh-workspace/quant-calendar-ops/DEPLOY_MANIFEST.json
curl -s http://127.0.0.1:8000/api/health
```

### 3.2 双端同步链

```bash
# 单点事实源：Windows 开发机 → GitLab/GitHub → 服务器
git push gitlab master && git push gitlab v7.33.0   # GitLab 部分 commit 不建流水线，用 tag 触发
git push origin master && git push origin v7.33.0   # GitHub Actions: CI + Docker Build

# 制品上传（Git Bash 需 MSYS_NO_PATHCONV=1；sftp subsystem 未启用，走管道）
tar -czf /tmp/qc-update.tar.gz -C quant-calendar-dev --exclude=.git --exclude=.venv --exclude=data .
MSYS_NO_PATHCONV=1 ssh evergreen@100.77.41.66 'cat > /tmp/qc-update.tar.gz' < /tmp/qc-update.tar.gz
```

> 历史遗留：`~/qc_deploy.sh` 为 v7.33.0 上线时的手工版，**未写清单、无 dev 目标**，已被 `scripts/deploy/server_upgrade.sh` 取代（保留在服务器仅作应急）。

## 4. 文档索引 (docs/ 当前 15 份 + archive)

| 文档 | 说明 |
|---|---|
| PRD/DEV&TEST-PLAN-v5.20.md | **v5.20 评估历史/问股历史双栏 (5.10.0)** 三份规划 (已批准; F1/F2/F3 全部完成) |
| PRD-6.1.X.md / DEV&TEST-PLAN-6.1.X.md | **v6.1.X 治理基座 (6.1.0 完成)** 规划 (已批准; 版本单一来源 + 技术债清理) |
| PRD-6.3.X.md / DEV&TEST-PLAN-6.3.X.md | **v6.3.X 结构分治与三轮收尾 (6.3.0~6.3.3 全部完成)** 规划 (已批准; 6.3.0 结构分治 → 6.3.1 交互一致性 → 6.3.2 效率可靠性 → 6.3.3 智能化收敛与收尾) |
| PRD/DEV-PLAN/TEST-PLAN-v5.19.md + EVAL-v5.19-plan-review.md | **v5.19 详情双栏全站统一 (5.9.0)** 三份规划 + 计划评审 (已批准; F1/F4/F5/F6 全部完成, F2/F3 撤销, F7 移出) |
| PRD/DEV-PLAN/TEST-PLAN-v5.16.md | **v5.16 详情内嵌双栏工作区 (v5.6.1)** 三份规划(已批准, F1-F4 + C1-C4 全部完成) |
| PRD/DEV-PLAN/TEST-PLAN-v5.15.md | **v5.15 交互体验与信息呈现优化 (v5.6.0)** 三份规划(已批准, F1-F8 全部完成) |
| PRD/DEV-PLAN/TEST-PLAN-v5.2.4.md | **v5.2.4 联动·风格统一·打磨** 三份规划(已批准, 大部分完成) |
| PRD-v5.3.md / DEV&TEST-PLAN-v5.3.md | **v5.3 规划(已批准, v5.3.0~v5.3.13 全部完成)** |
| PRD/DEV-PLAN/TEST-PLAN-v5.2.md | v5.2 短线复盘主线三份规划 |
| PRD/DEV-PLAN/TEST-PLAN-v5.1.md | v5.1 策略研究主线 |
| PRD/DEV-PLAN/TEST-PLAN-v5.0.md | V5.0 稳定性基座 |
| V5-ASSESSMENT.md | V5 系列多维度评估报告 |
| PRD/DEV-PLAN/TEST-PLAN-v4.1-4.5.md / UI-ASSESSMENT-V4.6.md | 旧版规划与 UI 评估 |
| DESIGN-SYSTEM.md / component-contract.md | 设计系统 / 组件契约 |
| HANDOVER.md | 本交接文档 |

> docs/archive/ 存旧版本文档(本地保留)。

### 4.1 V5.2.4 交付详情 (2026-09-03, HEAD 099987c9, tag v5.2.4)

**联动 (T-5.2.41~46 已完成 41/42/43/44/45/46)**:
- 41 短线 7 子页共享 `shortDate`(原 4 日期 ref 合并), 任一子页改日期全同步
- 42 个股详情弹窗加「📅 跳转日历」(5 语 i18n detail.gotoCalendar)
- 43 AI 盘面研判活跃方向 chip 点击 → 跳板块资金并预选搜索(sectorKeyword + 搜索框)
- 44 `/verification/verify` 次日三态核验 + reflection 记分板落盘
- 45 梯队条形图点击 → 涨停池按连板档过滤(ztBoardFilter + 高亮 + 清除 chip)
- 46 `/overview` 返回 session_status + 复盘看板顶部状态条(已收盘/盘中/历史)

**风格统一 (T-5.2.47/48/54 已完成)**: 市场复盘(复盘总数/最新) / 异动扫描(命中/日期) / 量化研究(策略总数/当前) 摘要条; 龙虎榜/板块资金 >200 行 el-pagination 分页(每页 50)。新增 `stat-value-lg` 令牌类(替代内联 font-size, 满足无内联样式守卫)。

**打磨 (T-5.2.52 已完成)**: `/overview` 服务端 TTL 缓存(今日 10min/历史 1h, refresh 强制)。

### 4.3 V5.3 系列交付详情 (v5.3.0 ~ v5.3.13, 全量 2937 用例)

**规划**: docs/PRD-v5.3.md + docs/DEV&TEST-PLAN-v5.3.md(已批准)。v5.3 系列分三阶段: 打磨(v5.3.0~7) → 短线修复(v5.3.8/9) → 数据源优先调度与健全(v5.3.10~13)。

- **v5.3.0 工程卫生**: Pydantic V2 迁移 / requirements 锁上界解除 / 测试隔离 / jobs worker 停机事件 / 4 处 ad-hoc ALTER TABLE 收归迁移 0005 / 审计日志按日轮转(env 可配) / i18n 缺词守卫扩展至 5 语严格一一对应
- **v5.3.1 体验统一**: 页面头全站统一(ai/calendar/system 三页补 page-header, 与 research/shortterm/strategies 5.2.5 基线一致) / 空错态/加载态收敛 qc-state-panel(ai/stock-detail/index-detail/merrill) / 短线复盘 3 步新手引导(硬指标→AI研判→核验) / 无障碍收尾(纯图标按钮 aria-label + dialog 语义)
- **v5.3.2 视觉设计系统**: 语义配色令牌 `--sem-opportunity/risk/neutral/warning`(alias 行情涨跌) + 涨跌强弱分档 / ECharts 专业图表(净值+回撤双轴 / IC 分位带 / 情绪趋势带, 纯函数可测) / 信息密度三档 +spacious / 动效令牌统一(`--duration-*`/`--easing-*`)
- **v5.3.3 命令面板**: DEFAULT_COMMANDS 扩至 12 条(今日一屏/组合/系统/数据源/短线/研究/日历) + Ctrl+D/E/G
- **v5.3.4 性能与容量**: 前端源码体积预算(主逻辑≤80KB/总量≤1.3MB) / 长表虚拟滚动守护 / run_pipeline 刷新后缓存失效中心(invalidate_stale) / 迁移 0006 热点索引 / CI performance-gate 必跑
- **v5.3.5 智能决策**: AI 评估归因(命中/未命中因子清单 + 模型一致性提示, 空数据诚实降级) / 今日一屏信号化(美林/池变动/情绪/数据源 → 机会/风险角标纯计算) / 评估分析胜率趋势按周分桶+样本量 / 报表 HTML 导出(_md_to_html 自包含 UTF-8) / 信号角标语义令牌+4px 合规
- **v5.3.6/7 运维发布**: 健康面板数据旧了告警条(stale/missing 资产计数) / DEPLOYMENT 公网隧道方案 / 升级回滚演练 / SLO
- **v5.3.8 短线修复**: 个股弹窗 K线无法加载(data_sources `__all__` 漏 `_SINA_STOCK_COLUMN_MAP` → 新浪源 fallback NameError) / 盘中核验无数据(改抓实时池)
- **v5.3.9 token 污染修复**: 测试写真实配置 + conftest 隔离漏洞 + 回退缺陷三缺陷叠加(用户判断正确, 非 token 失效) / conftest 重定向 `DATASOURCE_CONFIG_FILE` / `_is_valid_token`(32-64 hex)无效回退 .env
- **v5.3.10 sxsc 优先调度**: 涨停/跌停池 sxsc `limit_list_d` 最先(`up_stat 'X/Y'` 解析连板数, U 类封单如实空) / 龙虎榜 sxsc `top_list`(含 reason) / 个股业绩预告/快报 tab(forecast/express, 5 语 i18n) / 用户提供山证Tushare文档实测网关能力确认功能与实效性更高
- **v5.3.11 6 位代码规范化**: `_normalize_ts_code`(6 位补 .SH/.SZ/.BJ) + 5 个 `_fetch_*` 入口统一, 修复涨停池 6 位代码 → sxsc/tushare 空数据 → 三源冷却级联(K线/因子/资金流/基本面全部恢复)
- **v5.3.12 数据字典补全**: 5 类 26 字段 → 11 类 71 字段(短线三池/龙虎榜/板块资金流/个股资金流/业绩/盘中快照), 每字段完整九要素 + 数据源特性口径, 与真实模块输出键对拍守护
- **v5.3.13 健康统计优化**: `_source_client_ready` + 7 处路由遍历跳过客户端缺失源, 不 record_call 不冷却(dev 无 sxsc token 场景健康面板零假失败)
### 4.2 V5.2.0~5.2.3 增量能力速览

- **5.2.0 数据基座**: 三池(zt 东财→tushare 兜底) + 龙虎榜 + 板块资金 + 交易日历/is_settled + 迁移 0004 + 单一实现(limits.py 复用 scan_engine) + 16:05 盘后抓取(重试+错过补偿) + 菜单/i18n 修复
- **5.2.1 情绪指标**: emotion_metrics(定稿优先+覆盖率闸门) + market_facts + verification(三态+用户自设+落盘) + weekly 热度 + /overview + 复盘看板落地页 + 板块资金子页
- **5.2.2 AI 复盘**: roles/analysts 多分析师 + synthesizer 裁判 + reflection 三路投票 + intraday 盘中核验 + backtest 样本统计 + archive 漂移 + /review(dates/chat) + AI 盘面研判卡 + webhook shortterm_review_ready
- **5.2.3 兜底+UI+菜单**: 板块资金 同花顺兜底 / 龙虎榜 tushare top_list 兜底 + **「上榜日」date 对象序列化 500 修复(曾致 lhb 一直加载失败)** / 盘中核验抓实时池 / 三页摘要条+红涨绿跌+排序+badge 时间轴 / 菜单重组(市场复盘/异动扫描→短线复盘, 执行看板→系统配置 usage 前, 组件复用渲染) / 短线按需懒加载+客户端 TTL 缓存+竞态防护 / 执行看板空修复(watch immediate)

**测试规模**: v5.0.11 2304 → v5.2.4 **2768 用例**(短线专项 ~190, 模块覆盖 93%)

### 4.4 V5.15 交付详情 (v5.6.0, 2026-09-15, HEAD d5ebfb7, tag v5.6.0)

**规划**: docs/PRD-v5.15.md + docs/DEV-PLAN-v5.15.md + docs/TEST-PLAN-v5.15.md(已批准)。9 项需求 F1-F8 + 6 项决策 C1-C6(全部按推荐方案实施: C1 A 隐藏 / C2 B / C3 B / C4 A「基础配置」/ C5 A 版本 5.6.0 / C6 A 更多▾+按钮)。

- **F1 0% 共识移除**: 共识达成率 0% 展示下线
- **F2 组配置首屏**: 用户组过滤后当前页被隐藏时自动重定向到首个可见菜单(ensureVisiblePage + watch(menus)); 含 TDZ 崩溃修复(见 §5.5)
- **F3 美林时钟时间轴优化**
- **F4 个股弹窗样式**: kline-dialog 头部透明覆盖
- **F5 重点跟踪列表网格化**: focus-view 网格类 focus-row(实测 18 行)
- **F6 顶部标签溢出优化**: TopTabs.vue 容器类 qc-top-tabs → qc-top-tabs-bar, 溢出时左右滚动按钮 + 「更多▾」下拉(被裁切标签可达); 键盘 ←/→ 滚动
- **F7 短线复盘双栏**: 左列表 + 右看板
- **F8 基础配置更名**: 功能配置 → 基础配置(子页 sub.feature)

**冒烟实证 (2026-09-15)**: dev(:8001) guest 登录, T48 全导航 **0 pageerror**, F1/F4/F5/F6/F7/F8 **17/17 全绿**(v515_smoke.py); 登录页 body_len 9419→16191、input 0→2(崩溃修复后)。
**测试基线**: 全量 3343 passed + 7 failed(5 CSS 门禁 + test_data_sources_fetch 环境相关, 与 ops 基线一致) + 2 skipped; v5.15 新增 35 用例全绿。

### 4.5 V5.16 交付详情 (v5.6.1, 2026-09-15, HEAD 056b67a)

**规划**: docs/PRD-v5.16.md + docs/DEV-PLAN-v5.16.md + docs/TEST-PLAN-v5.16.md(已批准)。需求 = 将「中栏列表+右栏内容工作区」模式推广到 大盘行情 / 策略共识TOP5 / 策略共识榜 / 量化日历(全部·新入池·当前持仓·已出池); 默认显示第一条内容, 切换后更新; 内嵌模式无关闭按钮; 原弹窗布局保留(配置可调); 移动端保留弹窗。决策 C1-C4 全部按推荐: C1 默认内嵌双栏 / C2 配置入口=系统配置界面与个性化 / C3 移动端 ≤1024px 强制弹窗 / **C4-A 大盘行情指数详情一并双栏**。

- **架构(最终)**: stock/index-detail 弹窗组件加 `embedded` prop(`:append-to-body="!embedded" :modal="!embedded" :show-close="!embedded"`); 双栏页在右栏渲染 `<qc-...-dialog embedded>`, 全局弹窗 `v-if="!detailSplitEnabled"` 门控 → **同一组件实例状态, 无双实例无内容复制**; `showStockDetail/showIndexDetail` 完全复用(仅设共享 visible 状态)。
- **核心坑(Element Plus)**: `modal=false` 时 el-dialog 仍渲染 `.el-modal-dialog`(内联 `position:fixed; inset:0`) + `.el-overlay-dialog` 两层全屏容器 → 覆盖整页拦截所有点击(tab 点不动)。修复 = CSS `:has()` 内嵌化两层容器(`.el-overlay-dialog:has(> .qc-embedded-dialog), .el-modal-dialog:has(.qc-embedded-dialog)` → static)。
- **auto-open 首条**: strategies-page/calendar-page 各加 `Vue.watch`(immediate) 联动 `{sub, split, list}` → 首条自动打开(TOP5 第一/共识榜首条/指数第一个/日历第一只); `_autoOpened` + cur-not-in-list 守卫防过滤重开; **必须传完整对象**(传 {code,name} 子集会让模板 `pct_chg.toFixed` 崩溃 → 渲染失败空面板)。
- **配置**: `detailDisplayMode`(localStorage `qc_detail_mode`) + `isNarrow(≤1024px)` + `detailSplitEnabled = split && !isNarrow`; system-page 界面与个性化「详情展示模式」radio(内嵌双栏/弹窗, 窄屏 disabled + 提示)。
- **4 页面接入**: 量化日历(`.stock-pool-body.detail-split`, 4 个 statusFilter 共用) / TOP5 / 共识榜(`.detail-split-wrap.detail-split`) / 大盘行情(`.market-grid.is-vertical` 指数卡竖排 + `.is-active` 高亮 + index-detail embedded)。

**冒烟实证 (2026-09-15)**: dev(:8001) guest 登录 + `qc_detail_mode=split`。F1 日历/F2 TOP5/F3 共识榜/F4 大盘行情 4 页双栏 `split=1 pane=1 embed=1 关闭按钮=0 等高差=0`; 默认首条(日历 600036 招商银行 / 大盘 上证指数 000001); 切换(日历 招行→白云机场, 共识榜 招行→茅台, 大盘 上证→深证成指); 弹窗模式回退(全局弹窗 + 关闭按钮); 800px 移动端强制弹窗(无双栏, 点击全局弹窗); **全程 0 pageerror**; v515_smoke.py 17/17 全绿。
**测试基线**: 全量 3343 passed + 7 failed(5 CSS 门禁 + test_data_sources_fetch 环境相关 + research-page 🔄 历史遗留) + 2 skipped; 新增/更新门禁: qcstate 键数 490→494(V5.16 +4: detailDisplayMode/setDetailDisplayMode/isNarrow/detailSplitEnabled)、CSS 补 detail-split-wrap/stock-pool-body 定义、ruff 清 2 个 F401(market_cache)。

### 4.6 V5.17 交付详情 (v5.6.1-3 + v5.6.1-4, 2026-09-15, HEAD 8f52710)

**v5.17 (中栏美化 + 默认宽度 + 拖拽调宽)**:
- 需求1 主题适配美化: 三套中栏(`.detail-split-list`/`.shortterm-date-list`/`.market-review-date-list`)统一卡片化(surface 背景+圆角+边框+轻阴影), 滚动条 6px 圆角美化, 行 hover(淡背景)/选中态(左侧主色条 + 淡色背景), 拖拽手柄 hover 主色高亮 — **全 CSS 变量, 明/暗主题自动适配**(dark-pro 实测: 中栏 `rgb(17,24,39)`、边框、行、选中态全部正确切换)。
- 需求2 默认宽度: 260/250px → **320px**(CSS 变量 `--split-w` 定义于 tokens.css)。
- 需求3 拖拽调宽: grid 中间列插入 `.split-divider`(data-split-resize) 手柄, app-logic 全局事件委托(mousedown capture → mousemove/up); **下限=默认宽, 上限=容器 50%**; `qc_split_width` localStorage 持久化(刷新保留); `--split-w` 同步到根元素继承(模板无 `:style` → 通过 market_review_no_inline_style 门禁); 窄屏 ≤1024px 隐藏分隔条。
- 顺带修复 v5.16 遗留 bug: watch getter `!!state.detailSplitEnabled`(ref 恒 true) → 弹窗模式 auto-open 误触发全局弹窗覆盖侧栏拦截导航; 改 `.value`。
- 覆盖: 量化日历/TOP5/共识榜/大盘行情(detail-split) + 短线复盘(shortterm-split) + 每日复盘(market-review-split)。

**v5.17.1 (默认分割比例 + 标题移除 + CI 债务清零)**:
- 需求1 默认分割比例: **默认 320px → 35%**(5% 整数倍, 用户确认)。机制改百分比制: `SPLIT_DEFAULT_PCT=35`, 无持久化值时 `--split-w: 35%`, 拖拽后 px 持久化; **拖拽下限=默认比例 35%, 上限=容器 50%**(实测 1138px 容器: 默认 398px=35%, 拖最左停 35%, 拖最右停 50%)。
- 需求2 标题移除: stock-detail/index-detail 弹窗标题置空(移除「股票详情分析/指数详情分析」), **内嵌工作区 header display:none(内容上移)**, 弹窗模式 header 压缩至仅关闭按钮(8px 12px); 关闭按钮保留。
- 需求3 CI 历史债务清零(9 项失败 → 仅剩环境相关 2 项):
  - **CSS 门禁 5 项全修**: transition 非标(0.15s→0.2s + `--qc-transition-none` 令牌) / typography 裸字号(17/18/20px→var(--qc-font-size-*)) / spacing `--sp-` 令牌使用 / contrast dark 边框(`--border-base #2c4060` 1.66, `--border-heavy #4f6b99` 3.22) / theme_shadows chart 色(`--chart-split #2c4060` 1.59, `--chart-axis #4f6b99` 3.09)。
  - **focus 测试兼容 fastapi 0.141.1**: `_IncludedRouter` 无 `.path` → 递归展开 routes 收集 path(focus_api/v542)。
  - **akshare 补入 requirements.in**(三源热备数据源之一但从未声明 — 历史 bug, CI `ModuleNotFoundError` 根因) + 锁文件刷新(akshare 1.18.94)。
  - 剩余 2 failed = test_data_sources_fetch(dev 无 SXSC token, 环境/凭据问题) + test_v65_m2_icons(research 页 🔄 历史遗留, 非代码缺陷)。

**冒烟实证 (2026-09-15)**: 默认中栏 35%(1138px 容器 → 398px, pane 726px); 拖拽 +120 → 440px 持久化(刷新保留), 拖最左停 35%, 拖最右停 50%; 标题移除(embedded header none + 弹窗 title 空/关闭按钮保留); 4 页面双栏回归 0 pageerror; 暗色主题适配; 移动端 800px 无分隔条; v515_smoke 17/17。

## 5. 关键技术要点

### 5.1 开发流程 (TDD 纪律)
1. 先写门禁测试 → 跑红 → 改源码 → 跑绿
2. 前端改动 (V4.3+): **Vite 构建管线** — 改 frontend/src|js 后必须 `cd frontend && ./node_modules/.bin/vite build` 重建 dist(产物 index-<hash>.js 入库), 再重启后端 + 硬刷新
3. 后端改动: `systemctl --user restart quant-calendar-dev.service quant-calendar-ops.service`(无 --reload)
4. 浏览器强刷(Ctrl+Shift+R) + 冒烟
5. 全量回归: `cd .../quant-calendar-dev && pytest -q -m 'not e2e'`(注意 cwd 必须 dev 根, 否则误收 workspace 其他 tests)
6. **前端 dist/CSS 改动无需重启后端**(静态文件从磁盘实时读)

### 5.2 发布流程
1. bump APP_VERSION(backend/main_new.py) + README 版本历史
2. vite build + 全量回归 + 门禁(令牌/间距/一致性/无内联样式)
3. commit + tag vX.Y.Z + `git push origin master` + `git push origin vX.Y.Z` + `git push synology master --tags`
4. (可选) `gh release create vX.Y.Z`(用户授权后)
5. 服务器升级：`bash server_upgrade.sh <制品> <版本> ops` → 脚本自动备份/解包/重启/校验/写 `DEPLOY_MANIFEST.json`，版本不符自动回滚
6. 冒烟：`curl -s http://127.0.0.1:8000/api/health`（version 与 tag 一致）+ `cat DEPLOY_MANIFEST.json`（commit 与 tag 一致）

### 5.3 已知事项
- **沙箱**: ~/.local 只读 → 依赖 qc_ws_pkgs + UV_CACHE_DIR 重定向; urllib 502, 验证用 curl
- **前端 Vite 构建 (V4.3+)**: 业务 JS 全打进 dist/assets/index-<hash>.js, 只改源码不 build 则浏览器拿到旧 bundle; 产物内容哈希 + immutable 头, 手改 dist 不改文件名对已访问浏览器无效 → 必须重建。npm 需 `--registry=https://registry.npmmirror.com --cache=<workspace>/.npm-cache`(registry.npmjs.org 不通)
- **admin 口令**: dev 为 admin; **ops(:8000) 已轮换**(admin/admin123 失效)。公网 qc.evergreenzhou.com 建议保持轮换 + 密钥加固
- **测试隔离坑 (已根治 v5.3.9)**: conftest patch_data_dir 现重定向 `DATASOURCE_CONFIG_FILE`; test_today_snapshot 顶层 import 已延迟到 fixture
- **锁文件漂移**: test_lockfile_consistent 用默认 uv 缓存重编译比对; 漂移时用同条件 `uv pip compile` 重新生成
- **jobs_queue 测试偶发失败**: 全量顺序敏感(单独跑过), 与功能无关
- **数据源架构 (v5.3.10~13)**: sxsc-tushare 优先(K线/指数/个股资金流/涨停跌停池/龙虎榜/业绩), akshare 兜底; 6 位代码自动 `_normalize_ts_code` 补后缀; 客户端缺失源 `_source_client_ready` 跳过不记失败; 空数据记失败 → 连续 3 次冷却 300s
- **sxsc 涨停池必须用 `limit_list_d`**(44 行), `limit_list` 返回 0 行; sxsc `up_stat` 是 `'X/Y'` 字符串需解析 X=连板数; U 类封单金额网关不填如实空
- **测试用合成 token**: prepush gate 拦截真实 token 片段 → 测试/脚本用合成 hex(如 deadbeef...f)
- **v4.6/v4.7 旧 tag**: 群辉浅克隆拒绝推送(预存问题, 不影响 v5 tags)
- **前端 Vue watch TDZ 坑 (v5.15 F2 实战)**: `watch(source, cb)` 创建时**立即求值 source 基线**(oldValue = effect.run()), 与 computed 的惰性不同。若 watch 注册在依赖 ref(const) 声明之前 → TDZ ReferenceError(Cannot access 'X' before initialization), 应用初始化即崩溃、登录页白屏。**规则: watch 必须注册在其 source 求值所需的全部 ref/const 声明之后**; 排查 minify 崩溃先核对声明顺序(computed 惰性不报, watch/computed 立即 .value 才报)。

## 6. 测试体系 (v7.11.0 基线 **4459 passed / 0 failed / 4 deselected**，覆盖率 78%，2026-11-20 实测)

> 一键复跑: `bash scripts/local-ci-gate.sh`（全量，约 5~6 分钟）／`--fast`（只静态层，约 10 秒）
> 部署冒烟: `bash scripts/deploy-smoke.sh --port 8020`（独立端口起停，验完自动关）
> 五维审计: `scripts/five_dim_audit.py`（当前 100.0 / PASS）

- 门禁: test_tokens_defined / contrast / accessibility / spacing_grid(4px) / typography / theme_contrast / tokens_no_hardcode / **market_review/scan 无内联样式** / 版本纪律 / 覆盖率门禁(短线模块 93%)
- **V6.10 配色专项·D 新增/重写 (运行期口径)**:
  - `tests/color_probe.js` — Node 最小 DOM shim 执行 `frontend/js/themes.js`, 导出 14 套配置的运行期令牌 (唯一真相源)
  - `tests/color_gate.py` — 按 index.html 加载顺序复现 CSS 级联 + 递归解析 `var()`, 提供对比度工具
  - `tests/test_theme_contrast.py` (重写) — 14 套 × 36 项契约: 文本/品牌/导航/语义/涨跌/焦点环/控件边界/图表画布/EP 桥/中性档
  - `tests/test_contrast.py` (重写) — 文字层级 4 级 × 2 表面 + 占位符/弱化文本 + 涨跌文字档
  - `tests/test_color_tokens.py` (新增) — 悬空引用 0 / 死 token 白名单 / 语义层明暗对称 / 双源上限 / 散落硬编码 0
  - `tests/e2e/color_audit.py` — 固化的 DOM 实测审计 (14 套 × 6 页面, 逐文本节点, 含渐变底色合成)
  - CI 增加 `actions/setup-node` (运行期门禁需要 Node 执行 themes.js)
- 前端一致性: test_frontend_consistency(令牌/类/注入/i18n/menu) + deps_audit + lockfile
- 功能: 策略/日历/AI/美林/开放平台/回测/数据源/研究/风险/复盘/短线 全覆盖
- v5.15 新增 35 用例(test_v515x_*.py 8 文件)全绿
- **V5.17.1 更新**: 5 项 CSS 门禁(对比度/间距/排版/动效/阴影)全部转绿 + focus 测试适配 fastapi 0.141 + akshare 补依赖 + 锁文件刷新; **剩余 2 failed = test_data_sources_fetch(dev 无 SXSC token, 环境相关) + test_v65_m2_icons(research 页 🔄 历史遗留)**
- e2e(视觉/移动): continue-on-error(信息性)

## 7. 下一步 / 待办

### 7.0 v7.4~v7.11 交付摘要（2026-11，已全部完成并交审）

| 版本 | 主题 | commit | 用例数 |
|---|---|---|---|
| v7.4.0 | 策略资产扩容（12 形态策略 + 五维评分 + 回测口径校准） | `33fee95` | — |
| v7.5.0 | 择时与市场认知（8 策略 + Overlay + HMM + 择时 API） | `7406cb3` | 4354 |
| v7.6.0 | 形态匹配实验室（四维特征 + DTW + 案例库 + API） | `baa620a` | 4371 |
| v7.7.0 | 参数锁定追踪与审计（migration 0009 + RBAC API） | `30b660c` | 4377 |
| v7.8.0 | 执行与实盘联动（狩猎场 + 执行计划 + 受控交换 + VaR） | `f8f4f9d` | 4409 |
| v7.9.0 | 体验与效率专项（五维复检 + 五维分析报告生成器） | `b41e3a2` | 4426 |
| v7.10.0 | 平台化与生态（策略/案例市场 + 向量化回测 + 口径修正） | `170091e` | 4445 |
| **v7.11.0** | **前端收口（六个新域接入界面）+ 回测口径重跑件** | `567ef5d` | **4456** |

- 累计 `97 files, +10716 / -69`；新增 4 个连续迁移（0008~0011）
- v7.11 后五维回到 **100.0 / PASS（FAIL 0 / WARN 0）**，C1 前端可达性由 1/7 → **7/7**
- **远程 GitHub CI 七版均未触发**（按决策暂缓，以本地等价门禁为准），各验收文档均如实标注"未触发"
- 审核入口：`docs/REVIEW-PACKAGE-v7.5-v7.11.md`（含 7 条待裁定判断点）

### 7.1 遗留待办

- [x] **v5.15 里程碑 (v5.6.0) 完成**: F1-F8 九项需求全部交付 — 0%共识移除 / 组配置首屏 / 美林时间轴 / 弹窗样式 / 重点跟踪网格 / 标签溢出 / 短线双栏 / 基础配置更名; 浏览器冒烟 17/17 + T48 0 pageerror; tag v5.6.0 已推送(CI/Docker 触发)
- [x] **v5.6.0 发布链完成 (2026-09-15)**: 锁文件刷新(tqdm/tzdata/uvicorn/wrapt) → TDZ 崩溃修复 + dist 重建 → 冒烟 17/17 → 提交 e47f397/d5ebfb7 → push origin → ops reset 对齐 + 双端重启 → /api/health 双端 5.6.0 → tag v5.6.0 push
- [x] **v5.3 系列 (v5.3.0~v5.3.13) 全部完成**: 工程卫生 / 体验统一 / 视觉设计系统 / 命令面板 / 性能容量 / 智能决策 / 运维发布 / 短线修复 / token 污染修复 / sxsc 优先调度 / 6 位代码规范化 / 数据字典补全 / 健康统计优化 — 全部 tag v5.3.N ↔ APP_VERSION + 双端推送 + GitHub release(v5.3.10~13)
- [x] **Docker ghcr.io 镜像实际推送 (v5.3.7 验证完成)**: tag v5.3.6 推送自动触发 CI 构建, ghcr.io/bangbang8000-cell/quant-calendar:v5.3.6 + latest 已可拉取并运行健康 (version 5.3.6)
- [x] **测试隔离坑根治 (v5.3.9)**: conftest 重定向 `DATASOURCE_CONFIG_FILE` + test_today_snapshot 顶层 import 延迟到 fixture
- [ ] (可选) 配置 IWENCAI_API_KEY 点亮涨停原因/题材串
- [ ] 观察短线 16:05 抓取: 每日验证三池/龙虎榜/prev_zt 入库 + AI 复盘生成
- [ ] (可选) dev 环境配置 SXSC_TUSHARE_TOKEN 验证 sxsc 全链(当前 dev 无 token, sxsc 客户端缺失自动跳过; ops 已配置真实 token)
- [ ] 旧版 v5.1.5/v5.2.0/v5.2.1/v5.2.2 未建 GitHub release(仅 v5.2.3/v5.2.4/v5.3.10~13 有); 如需补齐历史 release 可 gh release create
- [ ] **确认 v5.6.0 的 CI/Docker 发布结果**(tag 已推送自动触发; 需在 GitHub Actions 页确认 ci + docker-publish 两个 workflow 绿, ghcr.io:v5.6.0 镜像可拉取)

> v5.15 里程碑(交互体验与信息呈现优化)已收官 (tag v5.6.0); 后续主攻方向见 PRD-v5.15.md 与 DEV-PLAN-v5.15.md 的后续规划。
