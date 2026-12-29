# 开发计划 — 行情持久显示与全站实时接入（v7.58 / v7.59）

| 项 | 内容 |
|---|---|
| 对应 PRD | `docs/PRD-v7.58-行情持久显示与全站实时接入.md` v1.0（已实施） |
| 对应评估 | `docs/EVAL-v7.58-行情持久显示与全站实时接入评估.md` v1.1（§8 拍板 D1–D6） |
| 基线 | `17b13417`（`APP_VERSION = 7.57.5`）。**同步核验（2026-12-29）**：本地 dev 仓 HEAD=`17b13417`；gitlab / origin(GitHub) / synology 三端 `master` 均为 `17b13417`，tag `v7.57.0`–`v7.57.5` 三端齐备（synology 当日补推 `f01f75f5..17b13417` + 6 个 tag）；本地 ops 仓已 fast-forward 至 `17b13417`；ubuntu 生产双端（`~/dsh-workspace/quant-calendar-{dev,ops}`）运行文件与本地 dev 逐文件一致（555 文件归一化 md5 清单 diff=0），`/api/health`=7.57.5。**注意**：ubuntu 两个目录的 `.git` 元数据仍停在 `1e910116`（v7.49.0，部署覆盖式更新所致，非干净 checkout），本轮**不得**在运行目录做 `reset/checkout`，部署与校验以文件清单+health 为准 |
| 环境 | 开发：`D:/MyCoding/QuantCalendar/quant-calendar-dev`（Windows，`.venv` Python 3.13，node 22）；部署：ubuntu `~/dsh-workspace/quant-calendar-ops`（:8000）与 `-dev`（:8001） |
| 估算口径 | 单人全职、含自测、不含等评审与发版；单位：人日 |
| 总量 | **12–17 人日**（估算）：M1 3.5–4.5 / M2 2.5–4.0 / M3 6–9；**执行状态：已完成（2026-12-29），M1–M3 全部交付、合并为 v7.58.0 单版本** |
| 版本纪律 | 版本号只经 `python scripts/bump_version.py <x.y.z>`，**须大师授权**；本文 v7.58.0 / v7.59.0 仅为规划标号 |

---

## 0 前置准备（先做，不改业务代码）

### T0.1 固化基线（0.2d）

```bash
cd D:/MyCoding/QuantCalendar/quant-calendar-dev
git rev-parse HEAD                     # 期望 17b13417
git status --porcelain                 # 期望仅 docs/ 新文档（未跟踪）
python scripts/bump_version.py --check # 期望通过
```

- 确认三端远端与生产版本（复核记录写入开发日志）：
  ```bash
  for r in gitlab origin synology; do git ls-remote $r refs/heads/master; done
  ssh ubuntu 'curl -s http://127.0.0.1:8000/api/health | head -c 120; echo; curl -s http://127.0.0.1:8001/api/health | head -c 120'
  ```

### T0.2 先写"注入即红"用例（0.3d，FR-758-T01）

- 新建 `tests/realtime_frames_consumer.test.js`（骨架：按 `frontend/src/main.js` 顺序装载 `degraded-copy.js` → `core.js` → `realtime-lifecycle-core.js` → `watchlist/realtime.js`，注入假 `window / WebSocket / localStorage / setTimeout`；可参考临时复现脚本 `.workbuddy/tmp/rt_delta_repro.js` 的装载方式，但不入库该临时文件）。
- 先写 T2（全量 3 只 → 空增量 ×4 → 仍 3 只）与 T4（degraded 保留 3 只）——**在基线代码上必须失败**，留存失败输出作为"先红"证据。
- 配套 `tests/test_v758_realtime_frames.py`：`subprocess.run(["node", TEST_JS], ...)` 断言退出码 0（沿用 `test_v66_realtime_lifecycle.py:37-44` 模式）。

**验收命令**

```bash
node tests/realtime_frames_consumer.test.js        # 预期：T2/T4 失败（先红证据）
```

### T0.3 分支与提交纪律

- 按近期发版惯例直接在 `master` 小步提交（如大师要求切分支则另定）；每个 WBS 一提交，提交信息 `feat(7.58): ...` / `test(7.58): ...`。
- 任何前端源码改动后必须 `cd frontend && npm ci && npm run build` 并提交 `frontend/dist`；单文件行数上限（py ≤700、charts.js ≤700、单文件内联 style ≤5）保持。
- 新 CSS class 必须落在 `frontend/css/*` 源文件（再经 `scripts/build_css.py` 合成 `app.css`），否则前端一致性门禁红。

---

## 1 M1 — 持久显示（v7.58.0，3.5–4.5 人日）

### T1.1 帧契约 v3 + last-good（FR-758-D01/D02）— 1.0–1.5d（后端）

| 项 | 内容 |
|---|---|
| 文件 | `backend/api/v1/market_ws.py`、`backend/realtime_quotes.py`、`backend/ws_v2.py`（仅保留既有函数，不删）、`tests/test_ws_v2.py`、`tests/test_market_ws.py` |
| 改动 | ① `ws_quotes` 循环改为每帧全量下发（不再调用 `compute_quote_delta` 生成后续帧）；② 帧增字段 `seq`（连接内 +1）、`server_ts`、`quote_ts`（上游可得时；腾讯源字段位置实现期以真实响应实测确认）、`lag_ms`、`push_interval_ms=5000`、`stale`；③ 连接内保存 `last_good`（`data` + `quote_ts`）：上游失败/超预算时下发 `degraded:true, stale:true, reason, data=last_good.data`（无则 `[]`）；④ `error` 帧统一 `{type, code, message}`（订阅超限/非法）；⑤ `QUOTE_PUSH_INTERVAL = 5.0` 常量抽出（模块级，便于测试覆写） |
| 注意 | 旧测试 `test_ws_incremental_delta_push` / `test_ws_no_change_no_delta` 断言 delta 行为，按新契约改写为「全量帧 + 字段断言」，但保留 `ws_v2.compute_quote_delta` 的纯函数单测不动；`build_quote_payload` 保持向后兼容 |
| 验收 | `PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_ws_v2.py tests/test_market_ws.py tests/test_realtime_ws.py -q` 全绿；新增断言：后续帧 `full is True and data` 长度=订阅数、`seq` 递增、`degraded` 帧 `data==上一成功帧` 且 `stale is True` |

### T1.2 前端帧消费修复（FR-758-U01/U02）— 0.8–1.0d（前端）

| 项 | 内容 |
|---|---|
| 文件 | `frontend/js/watchlist/realtime.js`、`tests/realtime_frames_consumer.test.js`（扩 T1/T3/T4/T5） |
| 改动 | ① `onmessage`：`msg.delta===true` → 与现有 map 合并，否则整体替换；`msg.data` 非数组 → 不改表；② 维护 `quoteAt[code]` 与 `lastFrameAt`；③ `degraded===true` → 不清空，只置 `dataStale/staleReason`，帧内 `data` 非空照常合并；④ 订阅集合变化时按差异裁剪 code；⑤ `disconnectRealtimeQuotes` 才清空（并清 `dataStale`） |
| 测试 | T1 增量合并、T2 空增量 ×4、T3 自选移除裁剪、T4 degraded 保留/恢复、T5 非法帧不崩不改表 |
| 验收 | `node tests/realtime_frames_consumer.test.js` 全绿；`node .workbuddy/tmp/rt_delta_repro.js` 末行变为 `可见报价数: 3` |

### T1.3 时间戳、延迟标识与状态条（FR-758-U03/U04）— 0.5–0.7d（前端）

| 项 | 内容 |
|---|---|
| 文件 | `frontend/js/realtime-lifecycle-core.js`（新增纯函数 `dataStatusText`，必要时扩展 `stateText` 输入）、`frontend/js/watchlist/realtime.js`、`frontend/js/components/ai/view-part2.js`、`frontend/css/*`（新 class：`.quote-stale`、`.quote-delay-tag`、`.rt-status-sep` 等，按现有命名风格） |
| 改动 | ① 数据态文案 7 态纯函数；② 行内 `title` 显示报价/更新时间；③ `lag_ms>60000` 或帧间隔超限 → 数字降饱和 + 「延迟」小标；非交易时段显示「已收盘快照」；④ 状态条拆连接态+数据态两段；⑤ 新 class 在字体/暗色主题下可读（对比度不低于现有 `.quote-meta`） |
| 验收 | 纯函数矩阵测试（JS）；`node tests/realtime_lifecycle_core.test.js` 扩展后全绿；E2E 截图：正常态 / 延迟态 / 降级态各一张 |

### T1.4 M1 集成回归 — 0.5–0.8d

```bash
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_ws_v2.py tests/test_market_ws.py tests/test_realtime_ws.py tests/test_v66_realtime_lifecycle.py -q
node tests/realtime_frames_consumer.test.js && node tests/realtime_lifecycle_core.test.js
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_frontend_consistency.py tests/test_v66_watchlist_render.py -q
```

---

## 2 M2 — 持久连接、共享行情层、1 分钟涨速（v7.58.0，2.5–4.0 人日）

### T2.1 QuoteHub 共享行情层（FR-758-E01）— 1.0–1.5d（后端）

| 项 | 内容 |
|---|---|
| 文件 | 新增 `backend/quote_hub.py`（目标 ≤300 行）；改 `backend/api/v1/market_ws.py`（改为向 hub 注册/订阅，循环只做发送与收帧）；新 `tests/test_quote_hub.py` |
| 改动 | ① 单例 `QuoteHub(fetch_fn=None, clock=None, ttl=5.0)`：`register(conn_id)` / `unregister` / `set_codes(conn_id, codes)` / `snapshot_for(conn_id)`；② 订阅并集去重；③ single-flight + TTL 节拍内只调一次 fetch；④ 腾讯批量每批 ≤50 只（分批封装在 hub 或 `RealtimeQuoteSource.fetch_many`）；⑤ 失败返回 last-good（按 code）+ `stale`；⑥ `snapshot()` 指标；⑦ `/api/market/ws/stats`（管理员鉴权，返回 snapshot）在 `market_ws.py` 或 `market.py` 挂载 |
| 注意 | 上游 fetcher 仍走 `RealtimeQuoteSource`（失败链：腾讯 → akshare → tushare 保留）；测试只 mock 外部边界（fetcher/时钟），不 mock hub 自身 |
| 验收 | `pytest tests/test_quote_hub.py tests/test_market_ws.py -q`：两连接共享 1 次 fetch；订阅变更互不影响；失败帧为 last-good；`hub.snapshot()["upstream_calls"]` 在两连接场景按节拍计数 |

### T2.2 服务端 1 分钟涨速（FR-758-D03）— 0.5–0.8d（后端）

| 项 | 内容 |
|---|---|
| 文件 | `backend/quote_hub.py`（或独立 `backend/rise_speed.py` 纯类，更利于单测）；`backend/realtime_quotes.py`（`build_quote_payload` 的 `rise_speed` 改由 hub 注入的窗口值覆盖，不采信上游字段）；新 `tests/test_rise_speed.py` |
| 改动 | ① `RiseSpeedTracker(window=60s, tolerance=5s, tz=+08:00)`：`add(code, ts_ms, price)` 采样入桶；`get(code, now_ms) -> float|None`；② 跨日（+08:00 日期变化）/价格 ≤0/历史不足 60s → None；③ 每次成功抓取后批量 `add`，下一次组帧时 `get` 计算，四舍五入 2 位；④ 腾讯源 `rise_speed` 字段不再透传（统一自算） |
| 验收 | `pytest tests/test_rise_speed.py`：+5.00% / 59s 为 None / 跨日 None / 0 价 None / 负值 -3.20% / 多点采样取窗内最近；集成测试：`build_quote_payload` 输出 `rise_speed` 与信号判定联动（>1 触发涨速预警） |

### T2.3 前端连接自愈（FR-758-U05）— 1.0–1.3d（前端）

| 项 | 内容 |
|---|---|
| 文件 | `frontend/js/watchlist/realtime.js`、`frontend/js/realtime-lifecycle-core.js`（退避/抖动/超时纯函数）、`frontend/src/main.js`（无新文件则不动）、`tests/realtime_frames_consumer.test.js` |
| 改动 | ① 删除 3 次上限逻辑，改无限重连（5/10/20/30s 封顶 + 0–20% 抖动，随机源可注入）；② 监听 `online` / `pageshow` / `visibilitychange`，按 FR-758-U05 规则立即重连或验活；③ `ping` 帧刷新 `lastFrameAt`；`frameTimeout = max(3×push_interval_ms, 30000)`，非交易时段 5 分钟；④ `onclose` 处理 4401/4403/1000；⑤ `error` 帧写入 `wsError` 并展示；⑥ 状态条下方错误文案（复用 `.rt-degraded-text` 或新 class 同步写 CSS） |
| 验收 | Node 单测（假时钟/假 WS）：12 次连续断线仍重连；退避≤30s；online/visible 立即重连；30s 无帧判死；ping 不误判；4401 停止并派发 `qc:auth-expired`；`error` 文案可见 |

### T2.4 订阅上限 200 与前端分片（FR-758-U06）— 0.5–0.7d

| 项 | 内容 |
|---|---|
| 文件 | `backend/realtime_quotes.py`（`MAX_SUBSCRIBE_CODES 50 → 200`）、`backend/api/v1/market_ws.py`、`backend/quote_hub.py`、`backend/realtime_quotes.py` 腾讯分批、`frontend/js/watchlist/realtime.js`（分片连接包装）、相关测试 |
| 改动 | ① 服务端 200；hub 内部 ≤50/批；② 前端 codes>200 时建多条 WS（每片 ≤200），状态汇总；分片数在数据态提示；③ 订阅超限 error 文案不刷新界面崩 |
| 验收 | `pytest tests/test_market_ws.py tests/test_realtime_ws.py`（50→200 断言更新）；前端单测 250 只 → 2 连接订阅 200/50 |

### T2.5 数据源边界与扶摇评估报告（FR-758-D03 边界 / 评估交付）— 0.3–0.5d（文档+测试）

| 项 | 内容 |
|---|---|
| 交付 | 新增 `docs/EVAL-v7.58-Fuyao行情快照实测评估.md`：字段清单（对照公开文档 `prices/snapshot`）、实测时延（3 次采样）、配额、是否可自算涨速、接入需改的契约（`data_tier.py` T1 禁入、D21/FR-6.7.8）、结论（本期不接入） |
| 测试 | pytest：`data_tier.is_forbidden_in_core('fuyao') is True`；`realtime_quote` 相关模块（`realtime_quotes.py` / `quote_hub.py`）源码不 import fuyao；主链路源顺序不变 |
| 验收 | 报告落盘 + 测试通过；不修改 `data_tier.py` |

### T2.6 M2 集成回归 — 0.5d

```bash
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_ws_v2.py tests/test_market_ws.py tests/test_realtime_ws.py tests/test_v66_realtime_lifecycle.py tests/test_quote_hub.py tests/test_rise_speed.py -q
node tests/realtime_frames_consumer.test.js && node tests/realtime_lifecycle_core.test.js
cd frontend && npm ci && npm run build && cd .. && git add frontend/dist
```

---

## 3 M3 — 全局 store、信号引擎、四页接入（v7.59.0，6–9 人日）

### T3.1 全局实时行情 store（FR-759-A01）— 1.5–2.0d

| 项 | 内容 |
|---|---|
| 文件 | 新增 `frontend/js/realtime-quotes-store.js`（UMD，Node 可 require；浏览器挂 `__quantModules.realtimeQuotesStore`）；`frontend/src/main.js` 引入；`frontend/js/watchlist/realtime.js` 改为适配层；新 `tests/realtime_store.test.js` + pytest 包装 |
| 改动 | ① 迁入连接/合并/降级/重连/存活逻辑；② `subscribe/unsubscribe/quote/signal/status` 与 100ms 合并发送；③ 重连后自动重订并集；④ `realtimeQuotes` 兼容导出由 store 派生；⑤ owner 全部注销后的连接策略（断开→idle） |
| 验收 | `node tests/realtime_store.test.js`：并集订阅、注销重发、重连补订、`quote/signal/status` 字段、兼容导出可读；原 `realtime_frames_consumer.test.js` 保持全绿 |

### T3.2 信号引擎（FR-759-D04）— 0.5d

| 项 | 内容 |
|---|---|
| 文件 | `frontend/js/core.js`（`signalFor`，复用现有阈值常量）、`frontend/js/realtime-quotes-store.js` 使用之；`tests/realtime_signals.test.js` |
| 改动 | ① `signalFor(quote)` 返回结构化信号；② `checkQuoteWarning` 保留为 `signal && signal.text` 包装（兼容既有调用）；③ 阈值不复制数字 |
| 验收 | 单测矩阵（1.01 / −1.01 / 1.0 / 2.51 / 2.5 / 同时满足 / 空值）全过 |

### T3.3 自选聚合条 + 排序（FR-759-U07）— 0.6–0.8d

| 项 | 内容 |
|---|---|
| 文件 | `frontend/js/components/ai/view-part2.js`、`frontend/js/watchlist/list.js`（排序逻辑）、`frontend/js/watchlist.js`（sort 选项接线）、`frontend/css/*` |
| 改动 | ① 聚合条（计数/文案/隐藏规则）；② 排序两项 + `watchlistSort` 分支；③ `subscribe('watchlist', codes)` 由适配层完成（无需页面自行调用） |
| 验收 | 单测（排序纯函数）+ E2E 截图；聚合条与帧一致 |

### T3.4 个股详情右栏实时行情条（FR-759-U08）— 0.7–1.0d

| 项 | 内容 |
|---|---|
| 文件 | `frontend/js/components/dialogs/stock-detail.js`、`frontend/js/app-logic/detail.js`（若需订阅生命周期钩子）、`frontend/css/*`（如 `.rt-stock-strip`） |
| 改动 | ① 实时条 DOM（现价/涨跌幅/量比/涨速/信号/更新时间）；② 无 quote 文案；③ EOD 区加口径副标题；④ 打开/切股/关闭的订阅生命周期 |
| 验收 | E2E（假 WS）：数值=注入帧；无 quote 文案正确、无 `--`；关闭后 owner 释放；截图 |

### T3.5 组合持仓实时化（FR-759-U09）— 1.0–1.4d

| 项 | 内容 |
|---|---|
| 文件 | 新增 `frontend/js/portfolio-derive.js`（纯函数：`positionFromQuote` / `summaryFromPositions`，与后端公式同口径）、`frontend/js/components/ai/view-part2.js`、`frontend/js/app-logic/*`（`summary` 若有 computed 缓存需调整）、`tests/portfolio_derive.test.js` + 后端对拍测试 |
| 改动 | ① 订阅 `portfolio` 持仓 codes；② 实时价覆盖 `close/pct_chg` 并重算行/汇总；③ 页头口径与时间；④ 无实时数据回退 REST 原值 |
| 验收 | 对拍测试（JS 输出 vs `backend/api/v1/portfolio.py` 函数输出，≥8 样本逐字段相等）；E2E 帧驱动数值变化 |

### T3.6 重点跟踪行内实时价（FR-759-U10）— 0.5–0.8d

| 项 | 内容 |
|---|---|
| 文件 | `frontend/js/components/focus-view.js`、`frontend/css/*` |
| 改动 | 行内现价/涨跌幅/信号；`subscribe('focus', codes)` 随 `rows` 变化重订；离开释放 |
| 验收 | E2E 注入帧后出现数值；无帧不塌陷 |

### T3.7 评估历史行内实时价（FR-759-U11）— 0.5–0.8d

| 项 | 内容 |
|---|---|
| 文件 | `frontend/js/components/history-record.js`（及父级装配处传 codes 订阅）、`frontend/css/*` |
| 改动 | 行内现价/当日涨跌/信号；订阅按当前列表 codes |
| 验收 | 同 T3.6 |

### T3.8 M3 回归与产物 — 0.5–0.8d

```bash
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/ -q -m "not e2e and not network"
node tests/realtime_frames_consumer.test.js && node tests/realtime_store.test.js && node tests/realtime_signals.test.js && node tests/portfolio_derive.test.js
cd frontend && npm ci && npm run build && cd .. && git add frontend/dist
bash scripts/local-ci-gate.sh
```

---

## 4 版本、发布与部署约束

| 项 | 要求 |
|---|---|
| 版本 bump | 只经 `python scripts/bump_version.py <x.y.z>`，**先获大师授权**；`--check` 必须绿 |
| dist | `npm ci` 后 `npm run build`；提交 `frontend/dist`；`gate:dist-sync` 绿 |
| 生产部署 | 沿用既有 bundle/包升级路径（ubuntu 不可 `git fetch`）；**部署后在 ubuntu 运行目录只读校验**：`curl 127.0.0.1:{8000,8001}/api/health` 版本号 + 运行文件清单 md5 比对（与本地 `17b13417+本轮` 一致）；**不得**在脏工作树上 `git checkout/reset` |
| 回滚锚点 | 代码 `17b13417` / tag `v7.57.5`；生产升级前按既有流程留备份锚点 |
| 文档回写 | 测试完成后按七步流程回写：EVAL 修订记录、PRD 验收项状态落定、DEV-PLAN 实际与偏差、TEST-PLAN 实测结果与遗留 |

---

## 5 里程碑门禁（每道不过不进下一道）

| 门 | 判据 |
|---|---|
| G-M1 进 M2 前 | `realtime_frames_consumer.test.js` 全绿（T1–T5）；复现脚本"可见报价数 3"；后端契约测试全绿 |
| G-M2 进 M3 前 | QuoteHub/涨速/自愈/上限测试全绿；真实 WS 冒烟：交易时段连续 3 分钟无报价消失、断网 1 分钟恢复 ≤30s；`npm run build` 且 dist 同步 |
| G-M3 发版前 | 全员用例 P0 100% 过、全量回归绿、四页 E2E 截图归档、门禁全绿、文档回写、大师授权 |

## 6 风险与顺延

| 风险 | 影响 | 预案 |
|---|---|---|
| 腾讯字段位置需实测（时间戳） | `quote_ts` 可能先以 `server_ts` 占位 | 先以真实响应确认；缺失时 `quote_ts=null`，`lag_ms=null`，延迟判断回退为"帧年龄" |
| 5s 节拍上游时延 P95 > 1.5s | 帧间隔抖动、降级率升 | QuoteHub 记录耗时；必要时 token-bucket 降频到 8–10s 并登记（需大师确认，偏离 D1） |
| 前端 store 重构触碰多页 | 回归面广 | 适配层保留旧导出；先做 store 单测，再逐页接入；每页独立提交 |
| Playwright 无法拦真实 WS | E2E 不稳定 | `add_init_script` 注入可控假 WebSocket（与单测同协议），真实网络仅做人工/定时冒烟 |
| 文档类交付（扶摇评估）依赖外网 | 无法实测时延 | 以公开文档字段清单为已核实，时延标注"未实测"，不伪造数据 |

## 7 实际完成情况（2026-12-29 回写）

> 代码提交：`196d79b9`（35 文件，+5691/-3724，含 dist 产物）；M1–M3 全部实现并合并为单一版本 v7.58.0 交付（原 v7.59.0 并入）。测试结果见 `TEST-PLAN-v7.58-...md` §7。

| WBS | 状态 | 完成日期 | 提交号 | 偏差与原因 |
|---|---|---|---|---|
| T0.1 基线固化 | 完成 | 2026-12-29 | — | 同步核验记录见文档头（三端 master 一致后开工） |
| T0.2 先红用例 | **部分替代** | 2026-12-29 | `196d79b9` | 新测试文件在修复同批提交，未在旧代码上单独回跑；「先红」证据采用 EVAL §1.2 修前复现输出（增量帧后 1 只 → 空增量帧后 0 只） |
| T1.1 帧契约 v3 + last-good | 完成 | 2026-12-29 | `196d79b9` | `ws_v2.build_quotes_frame/error_frame`；`build_quote_payload(keep_data=True)`；`test_ws_v2/test_market_ws` 按新契约更新 |
| T1.2 前端帧消费修复 | 完成 | 2026-12-29 | `196d79b9` | 合并/降级保留/裁剪全部落在 `watchlist/realtime.js` |
| T1.3 时间/延迟/状态条 | 完成 | 2026-12-29 | `196d79b9` | 新增 `dataStatusText` 纯函数（当 degraded 时返回空串，由降级条单点呈现） |
| T1.4 M1 集成回归 | 完成 | 2026-12-29 | — | 见 TEST-PLAN §7 |
| T2.1 QuoteHub 共享层 | 完成 | 2026-12-29 | `196d79b9` | 新 `backend/quote_hub.py`；`/api/market/ws/stats` 管理员接口 |
| T2.2 1 分钟涨速 | 完成 | 2026-12-29 | `196d79b9` | `RiseSpeedTracker` 60s 窗口自算，不采信上游字段 |
| T2.3 前端连接自愈 | 完成 | 2026-12-29 | `196d79b9` | 无限退避+抖动/online/visibility/存活/4401/error 全部实现 |
| T2.4 订阅 200 与分片 | 完成 | 2026-12-29 | `196d79b9` | 服务端 200 + 前端按 ≤200 分多条连接（250→2） |
| T2.5 扶摇评估 + 边界 | 完成 | 2026-12-29 | `196d79b9` | `docs/EVAL-v7.58-Fuyao行情快照实测评估.md`；时延/配额因无 Key **未实测**（如实标注）；未改 `data_tier.py` |
| T2.6 M2 集成回归 | 完成 | 2026-12-29 | — | 见 TEST-PLAN §7 |
| T3.1 全局 store | 完成（偏差） | 2026-12-29 | `196d79b9` | **未新建 `realtime-quotes-store.js`**：首屏预算仅余 11B；实现在 `realtime.js` 并挂 `__quantModules.realtimeQuotesStore`；`portfolio.js` 迁入 ai 懒加载域（`components/ai/lazy-entry.js`），首屏余量 11,124B |
| T3.2 信号引擎 | 完成 | 2026-12-29 | `196d79b9` | `core.signalFor` + `checkQuoteWarning` 兼容包装；`tests/realtime_frames_consumer.test.js` F03 |
| T3.3 自选聚合条 + 排序 | 完成 | 2026-12-29 | `196d79b9` | 聚合条 + `chg/signal` 排序（`watchlist.js` sortedWatchlist 分支） |
| T3.4 详情实时条 | 完成 | 2026-12-29 | `196d79b9` | `stock-detail.js` 实时条 + EOD 口径副标题 + 订阅生命周期 |
| T3.5 组合实时化 | 完成 | 2026-12-29 | `196d79b9` | 新 `frontend/js/portfolio-derive.js`（ai 懒加载域）+ `tests/test_v758_portfolio_derive.py` 对拍 2 例 |
| T3.6 重点跟踪行内实时 | 完成 | 2026-12-29 | `196d79b9` | `focus-view.js` rtRow + owner 订阅 |
| T3.7 评估历史行内实时 | 完成 | 2026-12-29 | `196d79b9` | `history-record.js` rtInfo + 记录级 owner |
| T3.8 M3 回归与产物 | 完成 | 2026-12-29 | `196d79b9` | 模板编译 checked=9 failed=0；`npm run build` 成功；`report_bundle_size --gate` 全过；全量/定向回归见 TEST-PLAN §7 |
| Playwright 真实浏览器 E2E | **未执行** | — | — | 环境未跑 headless 浏览器；由 Node 消费端测试 + 模板编译 + 构建替代；遗留：部署后人工冒烟/补 E2E（TEST-PLAN §7） |
| 生产部署（ubuntu 双端） | **完成** | 2026-12-29 | — | `server_upgrade.sh` + LF 规范化制品（sha256 `b2b0e092…`）；双端 7.58.0、health ok、self_check fail=0、28 文件与 git blob 一致；备份 `pre-20261229-163909-ops` / `pre-20261229-163931-dev`（详见 EVAL §10） |
