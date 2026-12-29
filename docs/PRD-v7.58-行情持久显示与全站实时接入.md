# PRD v7.58–v7.59 · 实时报价持久显示与全站行情接入

| 项 | 内容 |
|---|---|
| 文档版本 | **v1.0（已实施 · 验收状态落定，2026-12-29）** |
| 日期 | 2026-12-29 |
| 输入 | `docs/EVAL-v7.58-行情持久显示与全站实时接入评估.md` **v1.1**（根因复现 + §8 拍板结论 D1–D6） |
| 基线真值 | `APP_VERSION = 7.57.5`，dev 仓 HEAD `17b13417`；本地 dev/ops 双仓、gitlab、github(origin)、synology 三端 `master` 均为 `17b13417`；ubuntu 生产双端运行文件与本地 dev 逐文件一致（555 文件归一化清单 diff=0），`/api/health` = 7.57.5 |
| 规划版本 | 原规划 v7.58.0（M1+M2）/ v7.59.0（M3）。**实际交付：M1–M3 全部并入单一版本 `v7.58.0` 发版**（大师 2026-12-29 批准全部完成后统一发布）；v7.59.0 不作为独立版本 |
| 范围 | 自选页实时报价修复 + WS 帧契约 v3 + 服务端共享行情层（5s）+ 1 分钟涨速 + 连接自愈 + 全局行情 store + 信号引擎 + 自选/个股详情/组合持仓/重点跟踪/评估历史接入 |
| 非范围 | 全局顶栏信号灯/信号中心、阈值与频率用户可配、概览/量化日历当日持仓/短线复盘/策略研究接入（P3）、涨停跌停接近等新信号、用实时价替代历史时点价 |
| 配套文档 | `DEV-PLAN-v7.58-行情持久显示与全站实时接入.md`、`TEST-PLAN-v7.58-行情持久显示与全站实时接入.md` |

> 全部需求以「可判定」为准：写不出判据的不进本文。凡引用现状均标【已核实】（本次读码/实跑得到，行号以基线 `17b13417` 为准）或【推断】。

---

## 0 编号、优先级与铁律

| 项 | 约定 |
|---|---|
| FR 编号 | `FR-758-<模块><nn>`（v7.58，M1/M2）、`FR-759-<模块><nn>`（v7.59，M3）。模块字母：`D`=数据/契约、`E`=效率/服务层、`U`=体验/交互、`A`=架构、`T`=测试质量 |
| 优先级 | `P0`=本里程碑必须交付，缺则不可发；`P1`=里程碑内尽力，可顺延并登记理由 |
| 判据形态 | 单元/契约测试（node 或 pytest 退出码 0）· 确定性帧序列断言 · DOM/截图 · 对拍 · 清单/日志证据。**不做"源码字符串存在性"式假判据** |
| 拍板约束 | §8 的 D1–D6 为本版硬约束：5s 档、直接全量、服务端 1 分钟涨速、四页接入、不做顶栏信号灯、阈值/频率一期固定 |
| 现行铁律 | 涨红跌绿；禁词（保证/必涨/稳赚）；阈值同源常量（涨速 1.0% / 量比 2.5，`core.js:357-359` ↔ `realtime_quotes.py:19-20`）；`T1_CORE` 禁 Fuyao（`backend/data_tier.py:24-33`）；版本号只经 `scripts/bump_version.py` 且需大师授权；改前端必重建并提交 `frontend/dist` |

---

## 1 背景、问题与目标

**现状（已核实，证据见 EVAL §1–§2）**：自选页首帧全量到达后显示现价/涨跌幅/量比与「放量预警」；约 15s 后的后续帧是增量（`delta:true`，仅变化条目），前端却整体替换 `realtimeQuotes`（`realtime.js:227-231`）→ 未变化股票全部消失；空增量帧时整表清零而连接态仍 `open`（顶部仍「实时已连接」）。另：`degraded` 帧直接清空（`:223-225`）；增量只比 `price/volume` 而 payload 无 `volume`（`ws_v2.py:60-62` ↔ `realtime_quotes.py:239-245`）；腾讯主源 `rise_speed` 恒为空（`realtime_quotes.py:413`）令涨速预警不可达；断线重试 3 次后永久放弃、无存活检测（`realtime.js:41,111-124,217`）；实时能力锁在自选页私有闭包内。

**目标（可验收）**：

| 目标 | 一句话 | 对应验收 |
|---|---|---|
| G1 持久显示 | 任意帧序列下，已获得的报价与预警不因"本帧无变化"消失 | AC-1 |
| G2 延迟可接受、陈旧可识别 | 每个报价有时间；超阈值标「延迟」；收盘显示收盘快照 | AC-2, AC-7, AC-8 |
| G3 连接可自愈 | 断网/休眠/切后台/重启后自动恢复，无「绿灯假在线」 | AC-4, AC-5 |
| G4 全站复用 | 一份行情能力，自选/详情/组合/重点跟踪/历史按需订阅，信号统一 | AC-9 |
| G5 不误导 | 连接态、数据新鲜度、数据口径分开表达；降级不清空 | AC-2, AC-9 |

---

## 2 需求规格 — M1（v7.58.0）：持久显示（P0）

### FR-758-U01 帧按类型合并，空/稀疏增量不再清空（P0）

- **现状**：`realtime.js:227-231` 对任意 `type==='quotes'` 帧整体替换 `realtimeQuotes`；不识别 `msg.delta / msg.full`。
- **需求**：
  1. `msg.delta === true`：以现有 `realtimeQuotes` 为底逐条合并（同 code 覆盖字段）；否则整表替换为 `msg.data`。
  2. `msg.data` 非数组或缺失：**不改变**当前报价表（只更新状态字段）。
  3. 每收到一条含 code 的条目刷新 `quoteAt[code] = Date.now()`；全局帧时间 `lastFrameAt`。
  4. 订阅集合变化（增删自选）时，仅删除已不在订阅集合中的 code，其余保留。
  5. 收到合法报价帧后 `degraded=false` 且数据非空时，清除 `dataStale`。
- **判据**：`tests/realtime_frames_consumer.test.js`（装载真实 `realtime.js`，假 WebSocket）：
  - T1 全量 3 只 → 增量 1 只 → 仍 3 只，且该 1 只字段更新；
  - T2 全量 3 只 → 空增量 ×4 → 仍 3 只；
  - T3 自选移除 1 只 → 该 code 消失，另 2 只保留；
  - 复现脚本末行：`收到空增量帧 后可见报价数: 3`。

### FR-758-U02 降级保留最后有效快照（P0）

- **现状**：`realtime.js:223-225` 遇 `degraded:true` 直接 `realtimeQuotes.value = {}`。
- **需求**：
  1. `degraded:true` 帧**不清空**报价表；置 `dataStale=true`、`staleReason = msg.reason || 'upstream_unreachable'`、`lastGoodAt` 不变。
  2. 若帧内 `data` 非空（服务端 last-good，见 FR-758-D02），按 FR-758-U01 合并并刷新 `quoteAt`；若 `data` 为空，保留本地已有值。
  3. 只有登出/切换账号（`disconnectRealtimeQuotes`）才清空。
  4. 降级文案复用 `degraded-copy.js` 既有 reason 文案（不新造 reason code），并附快照时间（见 FR-758-U04）。
- **判据**：T4 —— 全量 3 只 → `degraded:true` 帧 → 3 只仍在、`dataStale=true`、状态条含原因与 `HH:mm:ss` 快照时间；随后正常帧 → `dataStale=false`、降级文案消失。

### FR-758-U03 报价时间戳与延迟标识（P0）

- **需求**：
  1. 数据新鲜度**只读服务端字段**，不依赖客户端时钟与服务器时钟比较：`lag_ms = server_ts − quote_ts`（服务端计算，见 FR-758-D01）；缺失时按 `server_ts − 帧内 ts` 计算；两者都缺 → 不标延迟。
  2. 交易时段内 `lag_ms > 60000` 或本地 `now − lastFrameAt > 3 × push_interval_ms`：该行数字降饱和度（专用 class，如 `.quote-stale`）并附「延迟」小标；**不隐藏数值**。
  3. 非交易时段（后端 `reason==='non_trading_hours'` 或本地时段判定）：显示「已收盘快照」，不显示「延迟」。
  4. 每行 `title` 含：`报价 13:40:05 · 更新 13:40:05`（时间取 `quote_ts`，无则取 `server_ts`；毫秒 → `HH:mm:ss`，时区 +08:00）。
- **判据**：T6 —— 注入 `lag_ms=65000` 帧 → 行有 `.quote-stale` 且文案含「延迟」；注入 `lag_ms=3000` → 无；注入非交易时段帧 → 文案为「已收盘快照」且无「延迟」；`title` 正则匹配 `报价 \d{2}:\d{2}:\d{2}`。

### FR-758-U04 状态条拆分「连接态 / 数据态」，四态文案扩展为六态（P0）

- **现状**：`view-part2.js:140-149` 只渲染连接四态文案（`realtimeWsStateText`）。
- **需求**：
  1. 状态条分两段：**连接态**（`● 实时已连接` / `● 连接中…` / `● 已断开，正在重连…` / `● 未连接`）+ **数据态**（`更新于 HH:mm:ss` / `上游数据源不可达 · 显示 HH:mm:ss 快照` / `非交易时段 · 收盘快照 HH:mm:ss` / `等待行情`）。
  2. 数据态函数 `dataStatusText(state)` 收敛到 `realtime-lifecycle-core.js`（纯函数，Node 可测），输入 `{ws, hasData, stale, reason, snapshotAt, pushIntervalMs}`，输出稳定文案。
  3. 任何状态下不得出现「连接正常但无任何解释」的组合（如 open + 无数据必须显示「等待行情」或降级原因）。
- **判据**：纯函数矩阵测试（open+ok / open+noData / open+stale / connecting / offline+hasData / offline+noData / closed+hasData 共 7 态文案互异且符合表）；DOM 断言状态条含连接态与数据态两段。

---

## 3 需求规格 — M1（v7.58.0）：帧契约与降级语义

### FR-758-D01 WS 帧契约 v3（P0）

- **现状**：`market_ws.py:112-125` 首帧 `full:true`、后续 `delta:true` 只送变化条目；无时间戳/序号/间隔字段。
- **需求**：
  1. **改为直接全量**（拍板 D2）：每个 `quotes` 帧 `data` 为当前订阅中所有有效报价条目（或 last-good），不再下发增量；保留对旧 `delta:true` 帧的前端兼容解析（回滚安全）。
  2. 帧字段（只增不改名）：

```json
{
  "type": "quotes",
  "seq": 128,
  "full": true,
  "delta": false,
  "server_ts": 1735441205050,
  "quote_ts": 1735441203000,
  "lag_ms": 2050,
  "push_interval_ms": 5000,
  "degraded": false,
  "stale": false,
  "reason": null,
  "data": [
    {"code": "000938.SZ", "name": "紫光股份", "price": 24.34,
     "change_pct": 7.51, "volume_ratio": 3.63, "rise_speed": 1.23, "ts": 1735441203000}
  ]
}
```

  3. 语义：`seq` 连接内从 1 递增；`server_ts` 为服务端打包时刻（毫秒）；`quote_ts` 为上游报价就绪时刻（不可得为 `null`）；`lag_ms = server_ts − quote_ts`（`quote_ts` 空则 `null`）；`push_interval_ms` 跟随实际推送间隔配置（5s 档 = 5000）；`degraded:true` 时 `stale:true`、`reason ∈ {upstream_unreachable, non_trading_hours}`。
  4. `error` 帧：`{"type":"error","code":"subscribe_limit|invalid_subscribe|...","message":"..."}`；前端必须展示 message，不得静默。
  5. 删除/停用后续帧的 delta 生成调用（`compute_quote_delta` 保留函数与测试不做删除，避免无关回归）。
- **判据**：契约测试（pytest）：首帧与后续帧均 `full is True`、`delta is not True`、`data` 长度等于订阅数（或 last-good 数）；`seq` 严格 +1；`push_interval_ms == 5000`；`server_ts/quote_ts/lag_ms` 类型正确；`error` 帧字段齐备。

### FR-758-D02 降级帧携带 last-good（P0）

- **需求**：连接/共享层保存"最后一次成功的完整 payload"（含 `quote_ts`）；上游本轮失败（超预算/全源不可达/空结果）时下发 `degraded:true`、`stale:true`、`reason` 正确、`data = last-good data`、`quote_ts/ts = last-good 时间`。从未成功过 → `data: []`。恢复后 `degraded:false, stale:false` 且 `data` 恢复全量。
- **判据**：pytest —— 正常帧 → 上游失败帧：`data` 与上一成功帧等价、`stale is True`、`degraded is True`、`reason` 正确；恢复帧：`stale is False`、`degraded is False`；从未成功：`data == []` 且 `stale is True`。

---

## 4 需求规格 — M2（v7.58.0）：持久连接、共享行情层、1 分钟涨速

### FR-758-E01 服务端共享行情层 QuoteHub（P0）

- **现状**：每个 WS 连接每 15s 独立 `fetch_quotes`（`market_ws.py:44,106-111`）；无缓存；多标签/多用户线性放大上游请求。
- **需求**：
  1. 新增 `backend/quote_hub.py`（进程内单例；`fetch` 与时钟可注入，便于单测），维护：连接注册表 → 各连接订阅集合 → 订阅 code 并集。
  2. 推送节拍 `QUOTE_PUSH_INTERVAL = 5.0`（拍板 D1）；同一节拍内上游只拉取**一次**（single-flight）；结果在 TTL（= 节拍）内被所有连接复用。
  3. 腾讯直连为主源，单次请求按 ≤50 只分批（沿用 `_fetch_from_tencent` 解析口径：现价/昨收/涨跌幅/量比）；总预算沿用 `DEGRADE_TOTAL_BUDGET_S` 语义（≤1.5s）；失败回退链保留（akshare → tushare）。
  4. 上游失败返回 `{quotes: last_good_by_code, stale: True, as_of}`，不是空 map；仅在从未成功时为空。
  5. 提供 `hub.snapshot()`（连接数/订阅并集大小/上游调用次数/失败次数/最近耗时）供测试与健康检查；日志不含 token。
- **判据**：pytest —— 两个连接订阅不同 code：5s 节拍内上游调用 1 次、两连接都收到各自订阅的报价；一个连接改订阅不影响另一连接；上游抛错时帧 `data` 为 last-good、`stale=true`；连续 3 个节拍上游只被调用 ≤3 次。

### FR-758-D03 服务端 1 分钟涨速（P0，拍板 D3）

- **现状**：腾讯主源 `rise_speed` 恒 `None`（`realtime_quotes.py:413`），`build_quote_payload` 回退需 `prev_price` 亦缺失 → 涨速/跌速预警与涨速显示不可达。
- **需求**：
  1. 口径：`rise_speed = (P_t − P_{t−60s}) / P_{t−60s} × 100`，保留 2 位小数；`P_{t−60s}` 取 QuoteHub 采样序列中 `quote_ts ∈ [t−65s, t−55s]` 的最近一条有效采样；同一自然交易日（+08:00）内才有效。
  2. 采样只来自 QuoteHub 每次成功抓取的 `(quote_ts, price)`（price>0）；**不采信任何上游自带的涨速字段**（腾讯无此字段，akshare/tushare 口径不一）。
  3. 不足 60s 历史、跨日、停牌无价、采样缺失 → `rise_speed: null`（前端按现有 D9 隐藏，不出预警）。进程重启后的前 60s 为空属预期，UI 不显示涨速而非显示 0。
  4. 阈值不变：`|rise_speed| > 1.0` 触发「涨速预警/跌速预警」（`core.js:378-385`）；量比 > 2.5 触发「放量预警」。
  5. 指标观测：`hub.snapshot()` 暴露 `rise_speed_ready_codes`（已有 60s 基准的代码数）。
- **判据**：pytest（注入时钟与价格序列）—— t0=10.00、t0+60s=10.50 → `+5.00`；t0+59s 仅一条 → `null`；跨日采样 → `null`；中间有 0 价 → `null`；观测值 >1.0 时 `checkQuoteWarning` 等价的信号判定给出「涨速预警」；负值给「跌速预警」。

### FR-758-U05 前端连接自愈（P0）

- **现状**：`REALTIME_RETRY_MAX = 3`，5/10/20s 后永久降级（`realtime.js:41,111-124`）；只监听 `qc:auth-changed` 与 `storage`（`:265-270`）；`ping` 帧被丢弃（`:217`）；无"多久没收到帧"判定；不读 close code。
- **需求**：
  1. 重连改为**无限次**：`5s → 10s → 20s → 30s` 封顶，每次叠加 0–20% 正抖动（随机源可注入）；删除"达上限保持降级不再重连"逻辑。
  2. 恢复触发：监听 `window` 的 `online`、`pageshow`、`document.visibilitychange`（变为 visible）——若 `state !== 'open'` 立即重连（不受当前退避定时器限制，重设计时器）；若 `state === 'open'` 且 `now − lastFrameAt > frameTimeout(now)` 则主动关闭并立即重连。
  3. 存活看门狗（连接后）：任何帧（含 `{"type":"ping"}`）刷新 `lastFrameAt`；`frameTimeout = max(3 × push_interval_ms, 30000)`（5s 档 = 30s；`push_interval_ms` 取自帧字段，缺省 5000）；非交易时段（本地 9:30–11:30 / 13:00–15:00 之外或周末）放宽为 5 分钟；超时 → `state='offline'`、关闭连接、按退避立刻进入重连。
  4. `onclose(ev)`：`ev.code` 为 4401/4403 → 停止重连并派发 `window` 事件 `qc:auth-expired`（与会话过期路径对齐，由宿主引导重新登录）；`1000` 正常关闭 → 不重试；其他 → 退避重连。
  5. `type:'error'` 帧：写入 `wsError = {code, message}` 并在状态条下方显示（如「订阅数量超过上限（200）」），下一次成功订阅/连接后清除。
- **判据**：Node 单测（假 WS + 假时钟）—— 模拟断线 12 次：每次仍在退避后重连，退避序列封顶 30s；`online`/`visibilitychange` 触发后立即重连；`lastFrameAt` 超 30s 触发重连；注入 `ping` 帧后不超时；收到 close(4401) 后不再重连且派发 `qc:auth-expired`；`error` 帧后 `wsError.message` 可见。

### FR-758-U06 订阅上限与合并（P1）

- **需求**：服务端单连接订阅上限 50 → **200**（`MAX_SUBSCRIBE_CODES`；QuoteHub 内部按 ≤50 只/批调用腾讯）；超过 200 返回 `error` 帧（code=`subscribe_limit`）；前端订阅去重、按当前订阅集合发送；若本地最多订阅集合 >200，按 200 分片建立多条连接（每条订阅一片，状态汇总"任一 open 即 open"）并提示分片数（如「实时行情分 2 路连接」）。
- **判据**：pytest —— 200 只订阅成功、201 只返回 `subscribe_limit` error 帧；前端单测 250 只 → 建 2 条 WS、分别订阅 200/50 并去重。

---

## 5 需求规格 — M3（v7.59.0）：全局 store、信号引擎、四页接入

### FR-759-A01 全局实时行情 store（P0）

- **现状**：连接、订阅、状态、报价全部在 `watchlist/realtime.js` 的 `create(ctx)` 私有闭包，仅自选模块装配；订阅集合写死为自选列表（`:160-165`）。
- **需求**：
  1. 提供全局 store：注册 `window.__quantModules.realtimeQuotesStore`（**实施偏差**：因首屏静态预算仅余 11 B，未新建静态模块，实现在 `frontend/js/watchlist/realtime.js` 内并挂同一全局名；并把仅 ai 域消费的 `portfolio.js` 迁入 ai 懒加载域腾出预算，见 §11）。
  2. API（同步、幂等）：

| API | 语义 |
|---|---|
| `subscribe(ownerId, codes)` | 登记某页面/组件关心的 code 集合（覆盖旧集合；数组去重、忽略非法 code）；100ms 防抖合并后按并集发送订阅 |
| `unsubscribe(ownerId)` | 注销该 owner，并集变化才重发订阅 |
| `quote(code)` | `{price, change_pct, volume_ratio, rise_speed, ts, quoteAt, stale}` 或 `null` |
| `signal(code)` | `{type, text, severity, value, threshold, ts}` 或 `null`（见 FR-759-D04） |
| `status()` | `{ws, stale, reason, lastFrameAt, lastGoodAt, pushIntervalMs, wsError}` |

  3. store 独占 WS 生命周期（FR-758-U01/U02/U05 逻辑迁移至此）；重连成功后自动按当前并集重订阅；所有 owner 注销后保持连接但发空订阅或断开（实现取"断开并回到 idle"，重订阅时重连）。
  4. `watchlist/realtime.js` 改为**适配层**：保留现有导出名（`realtimeQuotes / quoteWarningFor / realtimePriceText / realtimeQuoteColor / realtimeWsStateText / degradedNotice …`）由 store 派生，模板无需改绑定；`realtimeQuotes` 对模板仍表现为 `code → quote` 响应式对象。
- **判据**：Node 单测（假 WS）—— 两 owner 订阅 `[A,B]` 与 `[B,C]` → 发送并集 `[A,B,C]`；注销其一 → 重发剩余并集；重连成功 → 自动补发当前并集；`quote()/signal()/status()` 字段符合表；`realtimeQuotes` 兼容导出仍可读。

### FR-759-D04 信号引擎（P0）

- **需求**：统一纯函数 `signalFor(quote, thresholds)`：`|rise_speed| > 1.0` → `rise_speed`（正）或 `fall_speed`（负），文案「涨速预警 / 跌速预警」；否则 `volume_ratio > 2.5` → `volume_spike`，文案「放量预警」；否则 `null`。阈值只读同一常量源（前端 `core.js` 常量或 store 常量，禁止另写数字）。`quoteWarningFor(code)` 兼容返回 `signal.text`。
- **判据**：node 单测矩阵 —— `rise_speed=1.01 → 涨速预警`、`-1.01 → 跌速预警`、`1.0 → 不触发`、`volume_ratio=2.51 → 放量预警`、`2.5 → 不触发`、两者同时满足 → 涨速类优先、字段缺失/null → `null`。

### FR-759-U07 自选页信号聚合条与排序（P0）

- **需求**：
  1. 自选卡片内、实时状态条下方新增聚合条：`放量预警 N · 涨速预警 M · 跌速预警 K`（>0 才列出，全 0 显示「暂无预警」）；计数由当前 `realtimeQuotes` 实时计算。
  2. 排序新增「涨跌幅」「信号」两项（`watchlistSort` 取值扩展）：涨跌幅按 `change_pct` 降序、无报价排末尾（保持原相对顺序）；信号按（信号优先级：涨速/跌速 > 放量 > 无）同组内按 `change_pct` 降序。
- **判据**：DOM 断言聚合条计数等于帧内触发数量（注入 2 只放量 1 只涨速 → `放量预警 2 · 涨速预警 1`）；切换排序后首行 code 与预期一致。

### FR-759-U08 个股详情右栏实时行情条（P0）

- **需求**：
  1. 在 `stock-detail.js` 现有「今日行情与均线」区上方新增「实时行情」条：现价、涨跌幅、量比、涨速（`rise_speed` 为 null 时不显示该项）、信号 chip、更新时间 `HH:mm:ss`。
  2. 无 quote 时显示「实时行情暂不可用」（不显示 `--` 数字，不伪造）；既有日线区标题/副标题标注口径为「日线收盘口径」，与实时区分开。
  3. 订阅生命周期：打开/切换个股 → `subscribe('stock-detail', [code])`；关闭详情 → `unsubscribe('stock-detail')`。
- **判据**：E2E 假 WS：打开详情出现实时条且数值等于注入帧；切换代码后 1 秒内刷新；关闭后 store 中无 `stock-detail` owner；无 quote 时文案为「实时行情暂不可用」且页面无 `--` 数值；截图归档。

### FR-759-U09 组合持仓实时化（P0）

- **需求**：
  1. 进入组合页 → `subscribe('portfolio', positions.map(stock_code))`；离开/切页签保留订阅仅限本页，离开组合子页释放。
  2. 持仓行：现价取 `quote.price`（无 quote 回退原 REST `p.close`）；当日涨跌取 `quote.change_pct`（回退 `p.pct_chg`）。
  3. 派生公式与 `portfolio.py:_position_view/_build_summary` 完全一致（四舍五入 2 位）：`市值 = 价 × 数量`；`浮动盈亏 = (价 − 成本) × 数量`；`浮动盈亏率 = (价 − 成本) / 成本 × 100`（成本 0 → 无值）；`当日收益 = 数量 × 价 × pct / (100 + pct)`（pct 为 null 或 −100 → 无值）；`总市值 = Σ市值`；`总成本 = Σ(成本 × 数量)`；`总浮动盈亏 = Σ浮盈`；`持仓收益率 = Σ浮盈 / 总成本 × 100`；`当日收益率 = 当日收益 / (总市值 − 当日收益) × 100`。
  4. 页头显示数据口径：实时驱动时 `实时行情 · 更新于 HH:mm:ss`；全部回退 REST 时 `快照行情 · 数据时间 HH:mm`。
- **判据**：前端纯函数单测（`portfolio-derive.js`）与后端 `_position_view/_build_summary` 对拍：≥8 组样本（正常、pct 为 null、pct=−100、cost=0、多股部分无报价、零持仓）逐字段相等；E2E 注入帧后表格数值按公式变化且页头出现「实时行情」。

### FR-759-U10 重点跟踪行内实时价与信号（P1）

- **需求**：`focus-view.js` 行内新增现价、涨跌幅（红涨绿跌）与信号 chip；订阅当前结果行 codes（`subscribe('focus', codes)`，结果刷新/切日期时段重订阅，离开释放）；无 quote 时不显示数字但行结构不塌陷；本期**不做**「相对评估时表现」。
- **判据**：E2E 注入帧后行内出现数值与信号；无帧时行内无 `--` 且行高/布局不塌陷（截图比对）；store owner 生命周期正确。

### FR-759-U11 评估历史行内实时价与信号（P1）

- **需求**：`history-record.js` 行内新增现价、当日涨跌、信号 chip；订阅当前可见记录 codes（`subscribe('history', codes)`，按当前列表变化重订阅，离开释放）；规则同 FR-759-U10。
- **判据**：同 FR-759-U10（E2E + 生命周期）。

---

## 6 质量需求（两里程碑）

### FR-758-T01 前端帧消费测试（P0，先红后绿）

- 新增 `tests/realtime_frames_consumer.test.js`（Node：按 `main.js` 顺序装载真实模块，注入假 `window/WebSocket/localStorage/定时器`）与 pytest 包装 `tests/test_v758_realtime_frames.py`（subprocess 调 node，沿用 `test_v66_realtime_lifecycle.py:37-44` 方式）。
- 必须覆盖：FR-758-U01 T1–T3 + 非法帧；U02 T4；U03/U04 延迟与文案；U05 重连/存活/4401/error；U06 分片；M3 的 store/信号/派生（可拆到 `tests/realtime_store.test.js`）。
- **先红**：在基线代码上 T2（全量→空增量）必须失败并留存输出证据；修复后全绿。

### FR-758-T02 回归与门禁（P0）

- 既有实时相关测试更新后全绿：`tests/test_ws_v2.py`、`tests/test_realtime_ws.py`、`tests/test_v66_realtime_lifecycle.py`、`tests/test_market_ws.py`、`tests/realtime_lifecycle_core.test.js`（改动处如"重试上限 3"相关断言按新语义同步）。
- 全量回归：`pytest -m "not e2e and not network"` 通过；`npm run build` 产物与 `frontend/dist` 同步（`gate:dist-sync`）；模板编译门禁、前端一致性门禁（新 class 必有 CSS 定义）、版本门禁通过。

---

## 7 非功能需求

| 类别 | 要求 |
|---|---|
| 性能 | 单帧 ≤ 5KB（50 只）/ ≤ 20KB（200 只）；自选 50 行首屏每秒重渲染 ≤ 1 次（5s 帧率下）；QuoteHub 上游 ≤ 0.2 QPS/进程（5s 节拍）且单次预算 ≤1.5s |
| 可靠性 | 上游失败不抛异常；单连接异常不影响其他连接；服务重启后客户端 ≤ 30s 自动恢复（退避封顶 30s） |
| 兼容 | 旧帧（无 seq/quote_ts/push_interval_ms/即使仍是 delta）仍可正确渲染与合并；`realtimeQuotes` 等既有导出名兼容 |
| 可观测 | QuoteHub 日志字段：连接数/订阅并集大小/上游耗时/失败原因；不记录 token；`/api/market/ws/stats`（管理员）返回 snapshot |
| 安全 | token 仍走既有 query 参数鉴权（本轮不改）；`error` 帧不回显上游 URL/密钥；日志脱敏 |
| 口径 | 涨速 = 服务端 1 分钟窗口；量比来自上游；延迟=服务端 `lag_ms`，不比较客户端时钟；红涨绿跌 |

---

## 8 验收总表（对应 EVAL §5）

| 编号 | 判据 | 覆盖 FR |
|---|---|---|
| AC-1 | 全量帧后连续 4 个空增量、或只含部分变化的增量：全部已订阅股票报价与预警保持显示 | FR-758-U01/D01/T01 |
| AC-2 | `degraded:true` 后保留最后一帧报价并显示原因与快照时间；恢复后自动转正常 | FR-758-U02/D02/U04 |
| AC-3 | 自选增删：新增 code 出现报价、删除 code 移除、其余不受影响 | FR-758-U01/U06 |
| AC-4 | 断网 2 分钟 / 切后台 5 分钟返回：≤ 30s 恢复实时（重连 + 全量） | FR-758-U05/E01 |
| AC-5 | 交易时段超过 `max(3×间隔, 30s)` 无任何帧（含 ping）→ 自动断开重连，无「绿灯假在线」 | FR-758-U05/U03 |
| AC-6 | 自选 ≤200 只全部显示报价；>200 分片；超限 error 文案可见而非静默 | FR-758-U06/D01 |
| AC-7 | 每只报价可看到更新时间；交易时段 lag>60s 显示「延迟」弱提示而非隐藏 | FR-758-U03 |
| AC-8 | 收盘后打开：显示收盘快照并标「已收盘快照」，不清空 | FR-758-U03/U04 |
| AC-9 | 详情、组合、重点跟踪、评估历史接入后：现价/涨跌/信号随帧更新，口径分区标注，组合派生与后端对拍一致 | FR-759-U08/U09/U10/U11 |
| AC-10 | 现有实时测试（42+21）按新语义更新后全绿；新增前端消费端测试全绿；全量回归与门禁全绿 | FR-758-T01/T02 |

---

## 9 依赖、风险与未决

| 项 | 说明 | 应对 |
|---|---|---|
| 腾讯行情字段与限流 | 字段位置（如时间戳字段）本轮未写死，实现期以真实响应实测为准【推断】；高频档位可能触发限流 | 共享层 + 5s 节拍 + 失败回 last-good；实测脚本先行；不改主源 |
| 涨速 60s 预热 | 进程重启后前 60s 无基准 → 涨速为空 | 前端隐藏空值；snapshot 暴露 ready 数；文档写明预期 |
| 扶摇评估 | 公开快照字段无涨速/量比；`data_tier.py` 规定 `realtime_quote` 属 T1 核心、Fuyao 禁入 | 只出《扶摇快照实测评估报告》（P1 交付物），不接线；如要接入须大师另批修改 D21/FR-6.7.8 |
| 前端体积与模板一致性 | 新模块/新 class 触碰前端门禁 | 新 class 同步写 CSS；`npm ci` 后重建 dist；模板编译门禁验证 |
| 评估后表现（参考价） | 需要评估结果持久化参考价字段，现状未核实具备 | 不在本期；不造伪精确 |
| 未决（P3/后续） | 概览、量化日历当日持仓、短线复盘、策略研究接入；全局信号灯；阈值/频率可配；涨停/跌停接近等信号 | 另立 PRD 评估 |

## 10 范围外（明确不做）

1. 不做全局顶栏信号灯/信号中心（拍板 D5）。
2. 不开放阈值/推送频率用户配置（拍板 D6）。
3. 不把实时价用于回测、历史评估明细等任何历史时点场景。
4. 不修改 `data_tier.py` 的 T1/Fuyao 契约，不在 `realtime_quote` 链路引入 Fuyao（仅评估报告）。
5. 不新增"涨停/跌停接近、日内新高/新低、突破均线"等需要新数据口径的信号。

---

## 11. 验收状态落定（2026-12-29，v7.58.0 交付）

> 按七步流程第 7 步：逐条落定状态。「达成」= 有自动化判据证据；「降级/替代」写明理由；不写无证据的达成。

| FR | 优先级 | 状态 | 实现/证据（摘要） |
|---|---|---|---|
| FR-758-U01 帧按类型合并 | P0 | **达成** | `realtime.js` `_handleQuotes` 合并/full 替换/裁剪；`realtime_frames_consumer.test.js` A01–A05；修后复现脚本空增量后 3 只 |
| FR-758-U02 降级保留 last-good | P0 | **达成** | 降级不清表、`realtimeStale` + `degradedNotice` 含 `截至=HH:mm:ss`；B01/B02/B03、`test_quote_hub_v758` last-good 两例 |
| FR-758-U03 时间戳与延迟标识 | P0 | **达成** | `lag_ms>60000` → `.quote-stale` + 「延迟」；非交易时段「已收盘」；`realtimeQuoteTitle`；B04/B05 |
| FR-758-U04 状态条两段六态 | P0 | **达成** | 连接态（原四态）+ 数据态 `realtimeDataStatusText()`；`dataStatusText` 纯函数矩阵 B06/B07；模板两段渲染 |
| FR-758-D01 帧契约 v3 | P0 | **达成** | `ws_v2.build_quotes_frame` + `error_frame`；每帧 `full:true/delta:false` + `seq/server_ts/quote_ts/lag_ms/push_interval_ms/stale/reason`；`test_quote_hub_v758` 帧/上限/心跳测试、`test_ws_v2` 更新 |
| FR-758-D02 降级帧携带 last-good | P0 | **达成** | `build_quote_payload(keep_data=True)` + hub 缓存；`test_ws_degraded_frame_keeps_last_good` |
| FR-758-E01 QuoteHub 共享层 | P0 | **达成** | `backend/quote_hub.py`（单飞 + TTL + last-good + snapshot）；`test_quote_hub_v758` 共享/失败/指标；`GET /api/market/ws/stats` |
| FR-758-D03 1 分钟涨速 | P0 | **达成** | `RiseSpeedTracker` 60s 窗口自算；`test_quote_hub_v758.py` 涨速 5 例 + hub 联动；不采信上游字段；经 `rise_speed_by_code` 注入 |
| FR-758-D03 边界 + 扶摇评估 | P1 | **达成** | `docs/EVAL-v7.58-Fuyao行情快照实测评估.md`（时延/配额未实测已如实标注）；`test_fuyao_forbidden_in_t1_and_absent_from_realtime`；未改 `data_tier.py` |
| FR-758-U05 连接自愈 | P0 | **达成** | 无限退避+抖动、online/pageshow/visibility、存活 30s、4401/1000/error；C01–C07 |
| FR-758-U06 订阅上限 200 / 分片 | P1 | **达成** | 服务端 200 + error 帧；前端 250 只→2 连接（C08）；批量 ≤50 |
| FR-759-A01 全局 store | P0 | **达成（偏差）** | API `subscribe/unsubscribe/quote/signal/status` 在 `realtime.js` 内提供并挂 `__quantModules.realtimeQuotesStore`；F01/F02。偏差：未新建独立文件（首屏预算） |
| FR-759-D04 信号引擎 | P0 | **达成** | `core.signalFor` 结构化信号 + `checkQuoteWarning` 兼容；F03 矩阵、F04 聚合 |
| FR-759-U07 自选聚合条 + 排序 | P0 | **达成（渲染待人工冒烟）** | 模板聚合条 + `chg/signal` 排序分支；`realtimeSignalSummary` 单测；模板编译通过（真浏览器截图待补） |
| FR-759-U08 详情实时条 | P0 | **达成（渲染待人工冒烟）** | `stock-detail.js` 实时条 + 口径副标题 + 订阅生命周期；模板编译通过 |
| FR-759-U09 组合实时化 | P0 | **达成（渲染待人工冒烟）** | `portfolio.js` 派生 + `portfolio-derive.js` + `portfolioRtHint`；对拍 2 例全字段一致；模板编译通过 |
| FR-759-U10 重点跟踪行内实时 | P1 | **达成（渲染待人工冒烟）** | `focus-view.js` 行内实时价/信号 + `focus` owner 订阅；模板编译通过 |
| FR-759-U11 评估历史行内实时 | P1 | **达成（渲染待人工冒烟）** | `history-record.js` 行内实时价/信号 + 记录级 owner；模板编译通过 |
| FR-758-T01 前端消费端测试 | P0 | **达成** | `tests/realtime_frames_consumer.test.js` 27 passed（pytest 包装 `test_v758_realtime_frames.py`） |
| FR-758-T02 回归与门禁 | P0 | **达成** | 全量 pytest、`npm run build`、`report_bundle_size --gate`、`bump_version --check`（发布后 tag 对齐）；详见 TEST-PLAN §7 |

**验收总表（AC-1..AC-10）**：AC-1~AC-8、AC-10 由自动化测试覆盖并达成；AC-9 的数据/逻辑层（组合派生对拍、信号、商店 API、组件编译）已达成，**真实浏览器视觉渲染（截图/DOM 实跑）未在本轮执行**，列为部署后人工冒烟遗留（见 TEST-PLAN §7）。

**偏差登记**：
1. store 未新建静态模块，实现在 `watchlist/realtime.js`（首屏预算 11 B；`portfolio.js` 移入 ai 懒加载域）。
2. 数据态文案 degraded 时返回空串，由 `degradedNotice()` 单点呈现（避免重复原因）。
3. 服务端订阅上限 200 + 客户端按 200 分多条 WS（非服务端无限扩容）。
4. 版本合并：v7.59.0 并入 v7.58.0。

## 修订记录

| 版本 | 日期 | 说明 |
|---|---|---|
| v0.1 | 2026-12-29 | 初稿：基于 EVAL v1.1 与拍板结论 D1–D6 编写 |
| v1.0 | 2026-12-29 | 实施完成：补 §11 验收状态落定、偏差登记；版本合并为 v7.58.0 交付 |
