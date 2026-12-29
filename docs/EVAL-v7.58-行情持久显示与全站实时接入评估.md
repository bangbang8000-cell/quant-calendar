# 量化选股日历 v7.58 — 实时报价「先有后无」根因评估与全站行情接入改进报告

| 项 | 内容 |
|---|---|
| 报告版本 | v1.2（评估 + 拍板记录 + 2026-12-29 实施/验收回写） |
| 报告日期 | 2026-12-29 |
| 审计对象 | `quant-calendar-dev` **v7.57.5**（`17b13417`）；对照 `quant-calendar-ops` **v7.49.0**（`1e910116`） |
| 触发问题 | 「智能评估 → 我的自选」：打开时显示现价 / 涨跌幅 / 量比 / 放量预警，约 15 秒后整列消失，只剩代码、名称、评分，但顶部仍显示「实时已连接」。用户诉求：实时报价可接受一定延迟，但必须**持久显示**；并希望其他必要页面也接入实时报价与信号 |
| 审计方法 | 前后端全链路代码走查 + Node 装载**真实前端模块**复现 WS 帧序列 + 复核既有单测基线 + dev/ops 源码比对 |
| 报告性质 | **只出评估与改进报告，不改业务代码**。批准后按项目七步流程出 PRD → 开发计划 → 测试计划，再开发 |
| 结论 | **根因已复现并定位**：后端首帧下发全量、后续帧下发增量（`delta`），前端把每个增量帧当完整快照**整体替换**本地报价表。第 2 帧起（约 15s），本帧未变化的股票一律从界面消失；空增量帧时整表归零，而 WS 连接态仍是 `open` →「实时已连接 + 整页无报价」。另查出 4 项放大因子、5 项结构性缺陷，一并给出分期改进方案 |

---

## 0. 速读（给决策者的 10 条）

1. **直接根因（P0，已复现）**：`frontend/js/watchlist/realtime.js:227-231` 对每个 `quotes` 帧都 `realtimeQuotes.value = map` **整体替换**；后端 `backend/api/v1/market_ws.py:112-124` 首帧 `full:true` 全量、之后 `delta:true` 只含变化条目。→ 第 2 帧（约 15s 后）未变化的股票消失；空增量帧（`data: []`）时整表清零；`realtimeWsState` 仍 `open`，顶部仍是绿色「实时已连接」。**与两张截图逐项吻合。**
2. **复现证据（真实模块，非模拟）**：`node .workbuddy/tmp/rt_delta_repro.js` → 全量帧后 3 只可见 → 含 1 只变化的增量帧后只剩 1 只 → 空增量帧后 0 只，文案仍「实时已连接」。
3. **为什么增量帧几乎总是空 / 稀疏**：`backend/ws_v2.py:60-62` 的 `compute_quote_delta` 只比 `price` 与 `volume`，而 payload 里**没有 `volume` 字段**（`realtime_quotes.py:239-245`）→ 只有价格变化才进增量；量比、涨跌幅、涨速变化不推送。收盘、午休、成交清淡时价格不变 → 100% 空增量 → 15s 后必全空。
4. **第二个清空入口**：`realtime.js:223-225` 收到 `degraded:true` 帧直接 `realtimeQuotes.value = {}`。上游超时（总预算 1.5s，`realtime_quotes.py:32`）时连"最后有效报价"也清除，与「有延迟也要持久显示」正相反。
5. **持久性隐患（P1，代码确认）**：断线只重试 3 次（5/10/20s）后**永久放弃**（`realtime.js:41,111-124`）；服务端心跳 `{"type":"ping"}` 被前端丢弃（`realtime.js:217`），也没有"多久没收到帧"的存活检测；无 `online` / `visibilitychange` 恢复；4401 关闭码与 `type:'error'` 帧均未处理 → 半开连接会长期「绿灯假在线」，过期 token 白重试 3 次，订阅超限静默失败。
6. **能力事实（P1）**：腾讯主源 `rise_speed` 恒为 `None`（`realtime_quotes.py:413`），且无 `prev_price` → 默认数据源下**涨速 / 跌速预警永不触发**、涨速项永不显示（截图 1 只有「量比」与「放量预警」，与此一致）。「涨速」口径已拍板：服务端 1 分钟涨速（§8-D3）。
7. **架构问题（P2）**：实时能力锁死在「自选页模块」里，只订阅自选列表（`realtime.js:160-165,246-248`），其他页面（重点跟踪、评估历史、组合持仓、个股详情、量化日历持仓、短线复盘）拿不到；载荷无报价时间戳、无序号；服务端每连接独立 15s 拉一次上游、无共享缓存。
8. **改进分三期**：**P0 止血**（前端合并增量 + 降级保留快照 + 时间戳，约 3.5–4.5 人日）→ **P1 持久连接 + 契约修正**（无限退避重连、存活看门狗、共享行情层、涨速源，约 2.5–4 人日）→ **P2 全局行情 store + 信号引擎 + 多页接入**（约 6–9 人日）。建议 v7.58 先落 P0+P1，v7.59 落 P2。
9. **测试为何没拦住**：现有实时相关测试实跑**全绿**（pytest 42 passed；node 21 passed），但前端测试只做「源码字符串存在性 + 纯函数」断言（`tests/test_v66_realtime_lifecycle.py`），**没有一条测试把 `full → delta → 空 delta` 帧序列喂给前端消费端**。协议两侧各有测试，唯独没有"两侧一致性"测试。
10. **6 项决策已拍板（2026-12-29，见 §8）**：推送 5 秒、后端改直接全量、服务端 1 分钟涨速（先评扶摇 API 再 akshare）、本期接入详情/组合/重点跟踪/评估历史、不做顶栏信号灯、阈值与频率一期固定。报告获批后据此出 PRD。

---

## 1. 现场复现与时间线

### 1.1 截图对照

| 截图 | 界面现象 | 对应代码事实 |
|---|---|---|
| 图 1（刚打开） | 顶部「实时报价 · 实时已连接」（绿）；每行有现价、涨跌幅、量比、「放量预警」 | 首帧 `full:true` 全量到达，`realtimeQuotes.value = map` 整体替换后 13 只都有值；`quoteWarningFor` 按量比 > 2.5 给出「放量预警」（`core.js:370-387`） |
| 图 2（隔了一会） | 同一位置**仍**「实时已连接」（绿）；所有行只剩代码、名称、评分、按钮，无任何报价与预警 | 后续某帧是 `delta:true`，`msg.data` 只含本帧发生变化的股票；空增量时 `map = {}` → 13 只全部消失；连接态没变 → 文案照旧 |

> 注：截图 URL 为 `127.0.0.1:8000`，本次审计时本机 8000 未监听，无法确认截图命中 dev 还是 ops 实例；但**两个仓库的 `onmessage` 消费逻辑一致**（§2.1），任一实例都必然复现。

### 1.2 复现（装载真实模块，确定性）

脚本：`.workbuddy/tmp/rt_delta_repro.js`（临时复现脚本，不入库）。它按浏览器加载顺序装载 `degraded-copy.js` → `core.js` → `realtime-lifecycle-core.js` → `watchlist/realtime.js`，用假 WebSocket 依次注入「全量帧 → 含 1 只变化的增量帧 → 空增量帧」，读取模块真实导出的 `realtimeQuotes` 与 `realtimeWsStateText()`。

实跑输出：

```
订阅帧: {"subscribe":["600105.SH","002049.SZ","000938.SZ"]}
收到首帧(全量) 后可见报价数: 3 | 000938 量比: 3.63 | 预警: 放量预警
收到增量帧(1 只变化) 后可见报价数: 1 | 键: 600105.SH
收到空增量帧 后可见报价数: 0 | WS 状态文案: 实时已连接
```

最后一行就是第二张截图：**可见报价 0，状态文案仍是「实时已连接」**。

### 1.3 时间线推演

```
t=0s      页面加载，localStorage 有 token → 500ms 后 connectRealtimeQuotes()
t≈0.x s   onopen → 发送 {"subscribe":[13 只]}
t≈0.x s   后端收订阅 → 拉报价 → 首帧 {full:true, data:[13 只]} → 13 只全部显示 ✔（图 1）
t≈15s     后端第 2 帧 {delta:true, data:[仅价格变化的那几只]}
          → 前端整体替换：其余股票的报价 / 量比 / 预警全部消失
t≈30s+    若某帧所有股票价格都没变 → {delta:true, data:[]}
          → realtimeQuotes = {} → 13 只全部「裸行」（图 2）
          状态 realtimeWsState 仍为 open → 顶部仍是「实时已连接」
```

补充：任意一轮上游超过 1.5s 预算或全部取数失败 → 后端下发 `degraded:true` → 前端同样立即清空（且顶部会切到降级文案）；恢复后的第一帧因为 `prev_payload` 已被记成空，会是"delta 形式的全量"暂态恢复，随后又被下一帧增量清掉 → 现场观感是"闪一下又没了"。

---

## 2. 根因分析

### 2.1 直接根因（P0）：把「增量事件」当「完整状态」

| 帧 | 后端行为（`market_ws.py:112-125`） | 前端行为（`realtime.js:214-232`） | 结果 |
|---|---|---|---|
| 首帧 / 订阅变更后的首帧 | `dict(payload)` + `full:true`，含全部订阅股票 | 整体替换 `realtimeQuotes` | 正常 |
| 后续帧 | `delta:true`，`data` 只含 `compute_quote_delta` 判为变化的条目 | **同样整体替换**（不读 `msg.delta` / `msg.full`） | 未变化者全部丢失 |
| 无变化的帧 | `delta:true, data: []`（测试 `tests/test_ws_v2.py:186` 显式断言） | `map = {}` → 归零 | 整页报价消失 |
| `degraded:true` 帧 | `data: []`（`realtime_quotes.py:217-219`） | `realtimeQuotes.value = {}` | 最后有效快照被丢弃 |

问题本质：**WebSocket 推送的是"变化事件"，前端却把它当成"当前全量状态"**；同时状态条只反映传输层（open/offline），导致"绿灯 + 空数据"并存的误导画面。

### 2.2 放大因子 1（P1）：增量判定字段与 payload 实际字段不一致

| 项 | 内容 |
|---|---|
| 判定代码 | `ws_v2.py:60-62`：`prev.price != item.price or prev.volume != item.volume` |
| payload 字段 | `realtime_quotes.py:239-245`：`code / name / price / change_pct / volume_ratio / rise_speed` —— **无 `volume`** |
| 后果 | `volume` 恒为 `None == None`，增量实际只由**价格变化**触发；量比、涨跌幅、涨速变化不推送；「放量预警」只在股价跳动的帧才可能刷新；未清掉的股票其量比可能长期停留在旧帧值 |
| 频率放大 | 收盘、午休、清淡时段价格不动 → 每帧都是空增量 → 15s 后必全空；盘中也只需 1–2 个周期就只剩零星几只 |

### 2.3 放大因子 2（P1）：降级帧清空"最后有效报价"

- `realtime.js:223-225`：`if (msg.degraded || !Array.isArray(msg.data)) { realtimeQuotes.value = {}; return; }`
- 后端 `DEGRADE_TOTAL_BUDGET_S = 1.5`（`realtime_quotes.py:32`）—— 单轮上游超过预算、或 `quotes_map` 为空 / 无匹配（`realtime_quotes.py:217-219, 246-248`）都判 degraded。
- 用户诉求是「接受一定延迟、但要持久显示」；现实现是「一抖就归零」，方向相反。正确语义应是 **保留最后一次有效快照 + 标注陈旧 / 更新时间 + 原因**（stale-while-revalidate）。

### 2.4 放大因子 3（P1，能力事实）：涨速在主数据源下不可得

- 腾讯直连（主源，`realtime_quotes.py:369-414`）只解析 `现价 / 昨收 / 涨跌幅 / 量比`，且显式 `'rise_speed': None`（`:413`），也不提供 `prev_price`、`volume`。
- `build_quote_payload` 的涨速回退 `_rise_speed(price, q.get('prev_price'))`（`:235-237`）因 `prev_price` 缺失恒为 `None`。
- 前端 `checkQuoteWarning`（`core.js:378-385`）仅在 `|rise_speed| > 1.0` 时给「涨速预警 / 跌速预警」→ **主源下永不触发**；模板 `realtimeRatioAvailable`（`realtime.js:152-156`）为 false → 涨速项永不显示（与截图 1 只有「量比」一致）。
- akshare 全市场快照虽有量比/涨速（`:443`），但成本高且限流冷却 300s（`:34`），正常路径不会走到。
- 判定：**不是本次"消失"的原因，但属于"信号信息不完整"的实锤**——已宣称的涨速预警在默认配置下是空能力。

### 2.5 结构性缺陷 A（P1）：连接生命周期不支撑"持久"

| # | 现状 | 代码 | 现场后果 |
|---|---|---|---|
| A1 | 断线仅重试 3 次（5s/10s/20s）后永久降级 | `realtime.js:41,111-124`；`realtime-lifecycle-core.js:24,65-70` | 网络抖动、休眠唤醒、服务重启后**永远不恢复**，只能手动刷新 |
| A2 | 仅在 `qc:auth-changed` 与 `storage` 事件上触发连接 | `realtime.js:265-270` | 没有 `online` / `visibilitychange` / `pageshow`：切回标签页不校验、不重连 |
| A3 | 服务端每 30s 发 `{"type":"ping"}`（`market_ws.py:46,127-131`），前端只认 `type==='quotes'`（`realtime.js:217`） | 心跳被丢弃，且无 `lastFrameAt` 超时判死 | 半开连接（NAT/休眠静默断流）下永远"绿灯假在线"，数字停在旧值 |
| A4 | `onclose` 不读 `ev.code` | 后端鉴权失败 `close(4401)`（`market_ws.py:66-68`） | token 过期时拿失效 token 重试 3 次后降级，不触发会话过期/重登 |
| A5 | `type:'error'` 帧被直接忽略 | 后端订阅超限返回 `{"type":"error"}`（`market_ws.py:92-95`；上限 50，`realtime_quotes.py:24`） | 自选 >50 只时新增订阅**静默失败**，界面无任何提示 |
| A6 | 订阅不分片 | `realtime.js:160-165` | 同上；超出部分永远无报价 |

### 2.6 结构性缺陷 B（P1）：缺"数据年龄"，连接状态被当成数据状态

- payload 无 `quote_ts` / `server_ts` / `seq`；前端每只报价没有更新时间，全局也没有「最后成功时间」。
- 状态条只渲染四态文案（`view-part2.js:140-149`）：`open` → 「实时已连接」，它仅代表 socket 活着。本案正是「连接是绿的、数据是空的」。
- 改进要求：**连接状态**（连没连上）与**数据状态**（数据几点的、是否陈旧、来源是什么）必须分开表达；每个展示出来的数字都应能回答"这是几点几分几秒的值"。

### 2.7 结构性缺陷 C（P2）：实时能力是「自选页私有」，无法复用

- 连接、订阅、状态、格式化全部封装在 `watchlist/realtime.js` 的 `create(ctx)` 闭包内，仅由 `watchlist.js` 装配；订阅集合固定取 `watchlist.value.map(s => s.code)`（`:162-164`）。
- 其他页面没有可用的 API 入口；模板绑定也直接依赖 `realtimeQuotes`（`view-part2.js:231-244`）。
- 服务端无共享缓存：每个连接每 15s 独立拉一次上游（`market_ws.py:106-111`）；多标签页/多用户线性放大上游请求，更易触发限流 → 反过来加剧降级。

### 2.8 为什么现有测试没拦住

| 测试 | 实跑结果 | 覆盖内容 | 缺口 |
|---|---|---|---|
| `tests/test_ws_v2.py` + `test_realtime_ws.py` + `test_v66_realtime_lifecycle.py` | **42 passed** | 后端增量帧生成（首帧全量、第二帧 delta、无变化空 delta）、源回退链、生命周期纯函数/源码接线 | 没有任何测试消费前端帧逻辑 |
| `tests/realtime_lifecycle_core.test.js` | **21 passed** | 状态文案 / 退避 / 看门狗纯函数 | 不涉及 `onmessage` |
| `tests/test_v66_realtime_lifecycle.py` | 包含在上述 42 项内 | 对 `realtime.js` 做**源码字符串存在性**断言（如"存在 `_onAuthChanged`"） | 断言"代码里有"，不断言"帧来了数据还在" |

结论：**后端测试按"会发空 delta"通过，前端测试按"代码存在"通过，中间那条"协议一致性"没人测**。本次修复必须先补这条测试（P0-4）。

---

## 3. 改进目标与设计原则

| 目标 | 可验收表述 |
|---|---|
| G1 持久显示 | 任意帧序列（全量 → 增量 → 空增量 → 降级 → 恢复）下，已获得的报价与预警**不会因本帧无变化而消失** |
| G2 延迟可接受、陈旧可识别 | 显示"最后更新时间"；交易时段超阈值标「延迟」而非隐藏；收盘后显示「已收盘」的最后快照 |
| G3 连接可自愈 | 断网 / 休眠 / 切后台 / 服务重启后自动恢复，无需刷新；不允许"绿灯假在线" |
| G4 全站复用 | 一份行情能力，多页面按需订阅；信号统一生成、统一展示 |
| G5 不误导 | 连接态、数据新鲜度、数据来源三者分开表达；`degraded` 不再等于"清空" |

设计原则：

1. **增量是事件，状态自己维护**：客户端对 delta 做 merge，不做 replace。
2. **last-known-good**：断流保留旧值并标注年龄，而不是归零（stale-while-revalidate）。
3. **"实时"是带时间宽度的承诺**（如 ≤15s / ≤5s），不是布尔值；没有时间戳的数字不可信。
4. **单一来源**：阈值/格式化/信号判定前后端同源（现有 `core.js` 与 `realtime_quotes.py` 常量已同源，继续保持）。
5. **订阅按需、可叠加、有上限且失败必须显式**。

---

## 4. 改进方案

### 4.1 P0 — 恢复「持久显示」（先止血，改动集中在前端消费端 + 少量帧字段）

**P0-1 按帧类型合并（`realtime.js:214-232`）**

```js
const list = Array.isArray(msg.data) ? msg.data : [];
if (msg.delta === true) {
  const next = Object.assign({}, realtimeQuotes.value);       // 以上一状态为底，不整表替换
  for (const q of list) {
    if (q && q.code) next[q.code] = Object.assign({}, next[q.code] || {}, q);
  }
  realtimeQuotes.value = next;
} else {
  const next = {};
  for (const q of list) if (q && q.code) next[q.code] = q;
  realtimeQuotes.value = next;                                // 仅 full / 无 delta 标记时整体替换
}
```

配套：
- 记录 `quoteUpdatedAt[code] = Date.now()`、全局 `lastFrameAt / lastGoodAt`；
- 订阅集合变化时**按 code 集合差异裁剪**（只删不再订阅的 code，不整表清空）；
- 收到 `delta` 但本地没有底（首次或刚重连）时，主动发送一次订阅帧以触发后端全量（后端对订阅变更会置 `prev_payload=None` → 下帧 full）。

**P0-2 降级保留最后有效快照**

- 删除 `realtime.js:223-225` 的清空逻辑；`degraded:true` 时只置 `realtimeStale = true`、`staleReason = msg.reason`、`lastGoodAt` 不变，报价表保留；
- 状态条展示「上游数据源不可达 · 显示 HH:mm:ss 快照」（`degraded-copy.js` 的 `formatDegradedNotice` 已支持"截至时间"口径，实现时核对参数即可）；
- 收到正常帧清除 `stale`；仅当**从未成功过**时展示空态；
- `disconnectRealtimeQuotes()`（登出）才真正清空。

**P0-3 展示与文案**

- 行模板 `v-if="realtimeQuotes[stock.code]"`（`view-part2.js:231`）保留；**从未拿到**时给固定占位（`--` 或「等待行情」），不要整块塌陷；
- 报价行增加更新时间（`title` 或弱文本），超过阈值（交易时段 60s）数字降饱和度 + 「延迟」小标；
- 顶部状态拆分两段：**连接态**（实时已连接 / 连接中… / 已断开重连中）+ **数据态**（更新于 13:40:12 / 已收盘快照 / 上游不可达 · 显示 13:40:12 快照）；
- `error` 帧、4401 关闭码在 P0 至少记入控制台/状态对象，P1 再做 UI。

**P0-4 测试补位（先红后绿）**

用本次复现脚本的方式把真实 `realtime.js` 装进 Node（假 WebSocket），新增前端消费端测试：

| 用例 | 断言 |
|---|---|
| T1 全量 3 只 → 增量 1 只 | 3 只仍在，1 只字段已更新 |
| T2 全量 3 只 → 空增量 ×4 | 3 只仍在，字段不变 |
| T3 自选删除 1 只 | 该 code 消失，其余保留 |
| T4 degraded 帧 | 3 只保留 + `stale=true`；随后正常帧 → `stale=false` |
| T5 重连后收到 full | 结果与本地合并一致，无脏 code |

验收：**复现脚本输出「空增量帧后可见报价数: 3」**；现有 42 + 21 项保持全绿。

### 4.2 P1 — 契约修正与「持久连接」

**P1-1 帧契约 v3（只增字段，向后兼容）**

```json
{
  "type": "quotes",
  "seq": 128,
  "full": false,
  "delta": true,
  "server_ts": 1735441205,
  "quote_ts": 1735441203,
  "degraded": false,
  "stale": false,
  "reason": null,
  "data": [
    {"code": "000938.SZ", "name": "紫光股份", "price": 24.34, "change_pct": 7.51,
     "volume_ratio": 3.63, "rise_speed": null, "ts": 1735441203}
  ]
}
```

- `seq`：连接内递增，前端发现跳号即请求全量（识别丢帧）；
- `quote_ts`：上游报价时间（腾讯字段位置**实现期用真实响应实测确认**，本文不写死索引）；
- **周期性全量**：每 20 帧（约 5 分钟）或订阅变更后强制一次 `full:true`，防客户端丢帧后永久漂移。

**P1-2 增量判定对齐（或直接全量）**

- 若保留 delta：`compute_quote_delta` 比较 payload 实际输出字段 `price / change_pct / volume_ratio / rise_speed`（+ `name`），删掉不存在的 `volume`；
- 备选：订阅 ≤ 50 只时每帧全量（50 × ~100B ≈ 5KB，15s 一次可忽略），**删掉 delta 复杂度最稳**。**已拍板（§8-D2）：采用直接全量**；保留 delta 的改法仅作前端兼容兜底。

**P1-3 涨速口径与来源（已拍板 §8-D3：服务端 1 分钟涨速；来源先评扶摇再 akshare）**

- 推荐口径：**1 分钟涨速** = `(now_price − price_60s_ago) / price_60s_ago × 100`，由服务端共享行情层按 code 维护最近 60s 的有效价与时戳；不足 60s 返回 `null`（不显示、不猜）。
- 不推荐用「与上一帧（15s）之差」冒充涨速——与主流软件口径不一致，易误导。
- 阈值 1.0% / 2.5% 保持前后端同源（`core.js:357-359` ↔ `realtime_quotes.py:19-20`）。

**P1-4 连接自愈**

| 项 | 现状 | 改为 |
|---|---|---|
| 重试 | 最多 3 次后永久降级 | **无限重试**：5s → 10s → 20s → 30s 封顶 + 0–20% 抖动 |
| 恢复触发 | 无 | `online` / `visibilitychange`(visible) / `pageshow`：非 open 立即连；open 但 `now - lastFrameAt > 2×间隔` 则断开重连 |
| 存活检测 | 8s 看门狗只管建连 | 收任何帧（含 `ping`）刷新 `lastFrameAt`；交易时段超过 `max(3×推送间隔, 30s)` 无任何帧（5s 档 = 30s）即判死重连；非交易时段放宽到 5 分钟 |
| 关闭码 | 不区分 | `4401/4403` → 不重试，派发会话失效并提示重登；`1000` 正常关闭不重试；其余按退避 |
| error 帧 | 丢弃 | 解析 `message` 在状态条提示（如「订阅数量超过上限（50）」） |
| 订阅上限 | 整帧被拒 | 前端按 50 只分片订阅（或后续由共享行情层取消单连接 50 限制） |

**P1-5 服务端共享行情层（QuoteHub）**

- 进程内维护「所有连接订阅 code 的并集」，统一按 3–5s TTL（或后台轮询）拉腾讯快照，连接间复用；
- 上游失败时返回「**上次快照 + stale=true + 原 quote_ts**」，而不是空 `data`；
- 效果：多标签/多用户不再线性放大上游调用；同时具备 3–5s 档推送能力（当前 15s 是"每连接各查一次"下的妥协）。

### 4.3 P2 — 全局行情 store + 信号引擎 + 多页接入

**P2-1 抽出全局行情 store（建议 `frontend/js/realtime-quotes-store.js`）**

```js
qcs.realtime.subscribe(ownerId, codes)   // 页面/组件注册关心的集合
qcs.realtime.unsubscribe(ownerId)
qcs.realtime.quote(code)                  // { price, change_pct, volume_ratio, rise_speed, ts, stale }
qcs.realtime.signal(code)                 // { type, text, severity, ts } | null
qcs.realtime.status()                     // { ws, stale, lastFrameAt, lastGoodAt, reason }
```

- store 计算各 owner 的并集去重后订阅；WS 生命周期只此一处；断线重连自动按当前并集重订阅；
- `watchlist/realtime.js` 退化为薄适配层，保留现有导出名（`realtimeQuotes / quoteWarningFor / realtimePriceText …`），模板改动最小；
- 组件 `onMounted / onActivated` 订阅，`onUnmounted / onDeactivated` 释放（keep-alive 兼容）。

**P2-2 信号引擎**

- 现有：放量预警（量比 > 2.5）、涨速 / 跌速预警（|涨速| > 1.0%）。
- 第一期只做**有数据支撑**的：
  1. 自选顶部信号聚合条：「放量预警 N · 涨速预警 M · 跌速预警 K」，点击筛选/定位；
  2. 排序新增「按涨跌幅」「信号优先」；
  3. 统一信号 chip 组件，详情 / 组合 / 重点跟踪 / 历史共用；
- 暂不纳入（口径风险高、需另行评估）：涨停/跌停接近（需板块、ST、北交所涨跌幅规则）、日内新高/新低、突破均线（缺实时均线数据）。
- 文案约束：沿用「预警」措辞，不出现「保证 / 必涨 / 稳赚」类禁词。

**P2-3 全站接入清单（按优先级）**

| 优先级 | 页面 / 位置 | 现状 | 建议 | 依赖 |
|---|---|---|---|---|
| **P0** | 智能评估 · 我的自选（`view-part2.js:140-149, 231-244`） | 有实时报价，但约 15s 后消失 | 修复持久显示；每行更新时间；顶部信号聚合条；排序加涨跌幅/信号 | 本报告 P0 |
| **P1** | 个股详情右栏（`stock-detail.js:125-146`；截图右侧） | 仅 `daily_data` 日线收盘口径，「今日行情与均线」在截图中为空 | 顶部增加**实时行情条**：现价 / 涨跌幅 / 量比 / 涨速 / 信号 / 更新时间；与下方日线 EOD 行情**分区标注口径**（"实时" vs "所选日期日线"） | P0+P1，store |
| **P2** | 智能评估 · 组合持仓（`view-part2.js:270-420`） | 现价 / 市值 / 浮盈 / 当日收益为 `/api/portfolio` 快照，切页签或操作才刷新 | 现价、当日涨跌用实时价；派生市值 / 浮盈 / 总市值 / 当日收益实时重算；页头显示行情时间；行内信号 chip | store |
| **P2** | 智能评估 · 重点跟踪（`focus-view.js` 行模板） | 仅档位 / 评分 / 方向，无价格 | 行内加现价 / 涨跌幅 + 信号；「相对评估时表现」需评估结果持久化参考价，**无该字段就不做**，不造伪精确 | store；参考价字段另行评估 |
| **P2** | 智能评估 · 评估历史（`qc-history-record`） | 仅评估内容 | 现价 / 当日涨跌；「评估后涨跌」同上依赖参考价字段 | store |
| **P3** | 智能评估 · 概览 | 统计卡 | 自选 / 持仓今日红绿分布 + 信号数卡片 | store |
| **P3** | 量化日历 · 当日策略持仓 | 静态 | 仅**当日**持仓行挂实时价与涨跌；历史日期不挂（避免口径混淆） | store |
| **P3** | 短线复盘（涨停池 / 强势 / 异动） | 表格静态 | 加现价 / 涨速 / 信号（该页对即时性需求最高） | store；需确认单页标的规模与分页订阅 |
| **P3** | 策略研究 / 形态选股结果 | 无价格列 | 结果行加现价列（低优先） | store |
| 不做 | 回测、历史评估明细 | — | 不得用实时价替代历史时点价（口径污染） | — |
| 本期不做 | 全局顶栏信号灯 | — | 按拍板结论暂不新增顶栏入口（§8-D5） | — |

**P2-4 视觉与文案规范（沿用现有主题令牌）**

- 报价：`现价 + 涨跌幅`（涨红跌绿，`--color-rise / --color-fall`）+ `量比 x.xx` + `涨速 ±x.xx%`（无数据显示即隐藏，沿用 D9 决策）+ 信号 chip + 更新时间弱文本；
- 陈旧态：数字降饱和 + 「延迟」角标，**不隐藏**；
- 状态条示例：`● 实时已连接 · 更新于 13:40:12` / `● 重连中 · 显示 13:40:12 快照` / `● 已收盘 · 13:00:00 收盘快照`。

---

## 5. 验收判据

| 编号 | 判据 | 验证方式 |
|---|---|---|
| AC-1 | 全量帧后连续 4 个空增量帧、或只含部分变化的增量帧：全部已订阅股票的报价与预警保持显示 | 前端消费端单测（T1/T2）+ 浏览器实测 |
| AC-2 | `degraded:true` 帧后保留最后一帧报价，状态条显示原因与快照时间；恢复帧到达后自动转正常 | 单测（T4）+ 断上游实测 |
| AC-3 | 自选新增/删除：新增 code 出现报价，删除 code 从报价表移除，其余不受影响 | 单测（T3）+ 实测 |
| AC-4 | 断网 2 分钟恢复 / 切后台 5 分钟返回：≤30s 恢复实时（重连成功 + 全量快照） | 浏览器 DevTools offline 实测 + 单测 |
| AC-5 | 交易时段超过 `max(3×推送间隔, 30s)`（5s 档 = 30s）未收到任何帧（含 ping）→ 自动断开重连，不出现"绿灯假在线" | 单测（伪造时钟）+ 代理静默断流实测 |
| AC-6 | 自选 >50 只时全部能显示报价（分片或共享层支持），超限错误可见而非静默 | 后端契约测试 + 实测 |
| AC-7 | 每只报价可看到更新时间；交易时段 >60s 未更新显示「延迟」弱提示而非隐藏 | 浏览器实测 |
| AC-8 | 收盘后打开页面：显示收盘快照并标注「已收盘」，不清空 | 非交易时段实测 |
| AC-9 | 关键新页面（详情、组合、重点跟踪）接入后，现价与涨跌随 WS 更新，且与 EOD 口径分区标注 | 浏览器实测 |
| AC-10 | 现有实时测试（42 + 21）全绿，新增消费端测试全绿，`gate:dist-sync` 等门禁全绿 | `pytest` / `node` / 本地门禁 |

---

## 6. 工作量粗估与分期建议

| 阶段 | 范围 | 粗估 | 建议版本 |
|---|---|---|---|
| P0 止血 | 前端 merge + 降级保留 + 时间戳/状态拆分 + 消费端测试；后端补 `quote_ts/seq` + delta 字段修正 | 3.5–4.5 人日 | **v7.58.0** |
| P1 持久连接 | 无限退避重连 + 存活看门狗 + online/visibility + 4401/error 处理 + 分片；共享行情层 QuoteHub；涨速源 | 2.5–4.0 人日 | v7.58.x / v7.59.0 |
| P2 全站接入 | 全局 store 抽取（1.5–2）；信号引擎 + 聚合条（1.5–2）；4 个主页面各 0.5–1.0；其余页面 1.5–2.5 | 6–9 人日 | v7.59.0 |
| **合计** | — | **约 12–17 人日**（不含评审、发版、双端部署） | — |

> 人日为粗估，供排期参考；实际以 PRD 后的开发计划为准。

---

## 7. 风险与口径注意事项

1. **上游依赖**：腾讯 `qt.gtimg.cn` 无 SLA；必须靠共享缓存 + stale 兜底，不能把"上游没空"当成"清空界面"的理由。
2. **限流**：akshare 全市场快照限流冷却 300s，只适合回退，不适合作为高频主源；高频档位（3–5s）应先落共享缓存再调。
3. **"实时"措辞**：UI 需写清刷新档（如 15s / 5s）与最后更新时间；**严禁把 stale 数据标成实时**。
4. **涨速口径**：上线前必须与用户口径对齐（建议 1 分钟）；变更会影响既有"涨速预警"的触发条件。
5. **红涨绿跌**：保持现有 `--color-rise / --color-fall` 语义，不改。
6. **变更面**：涉及 WS 契约与多个页面模板；按项目铁律必须重建 `frontend/dist` 并提交；先补测试再改逻辑。
7. **流程**：本报告只到评估环节；后续 PRD（FR + 验收判据）、开发计划、测试计划、执行、文档回写按七步流程走，测试未过不得发版。

---

## 8. 拍板结论（2026-12-29，大师已定）

| 编号 | 决策点 | 拍板结论 | 对方案的约束 |
|---|---|---|---|
| D1 | 推送频率 | **5 秒** | 服务端先落共享行情层（P1-5，TTL ≤5s），再由连接广播；15s 常量 `market_ws.py:44` 改 5s |
| D2 | delta 协议 | **改为直接全量**（订阅 ≤50 只每帧全量，约 5KB）；前端仍兼容 `delta` 字段 | 后端删除/停用增量帧下发，不再依赖 `compute_quote_delta`；前端 merge 逻辑保留（兼容旧帧 + 防丢） |
| D3 | 涨速口径与来源 | **服务端 1 分钟涨速**；来源按顺序评估：**① 同花顺扶摇 API 是否具备该能力 → ② akshare** | 见下方「D3 核实备注」；无论哪个源，计算口径固定 1 分钟、不足 60s 返回 null |
| D4 | 本期（P2）接入页面 | **个股详情右栏、组合持仓、重点跟踪、评估历史**（四项全做）；概览、日历当日持仓、短线复盘、策略研究放 P3 | P2 交付范围锁定为这四页 + 自选修复；「相对评估时表现」依赖参考价字段，无字段则先不显示该列 |
| D5 | 全局顶栏信号灯 / 信号中心 | **本期不做** | 不新增顶栏入口；信号聚合条只放在「我的自选」页内 |
| D6 | 阈值与频率用户可配置 | **一期固定**（涨速 1.0%、量比 2.5、频率 5s 均为同源常量） | 不新增用户配置项与后端配置接口 |

### D3 核实备注（学徒已查，截至 2026-12-29）

1. **本项目现状**：`backend/data_sources/_fuyao.py` 的 Fuyao 客户端能力开关只声明 `prices / valuation / special / news / concept / dwh`（`_constants.py:75`），**无实时报价 / 涨速专用能力**；且 `data_tier.py` 把 `realtime_quote` 列入 `T1_CORE`、`T1_FORBIDDEN = {'fuyao'}`（「自选实时」在 T1 核心、Fuyao 硬禁入）。**若走 Fuyao，需大师另行修改数据分层契约（D21 / FR-6.7.8）**。
2. **扶摇公开文档**：`GET /api/a-share/prices/snapshot` 支持按 `thscodes` 批量取行情快照，字段为 `last_price / price_change / price_change_ratio_pct / open_price / high_price / low_price / prev_price / volume / turnover`，**没有涨速与量比字段**；响应带 `timestamp`（毫秒）。
   - 结论：**扶摇没有现成"涨速"字段**；但若允许接入，可用其快照 `last_price` + `timestamp` 由服务端维护 60s 价格自行计算 1 分钟涨速（与口径方案一致），量比仍需腾讯/akshare。
3. **akshare**：`stock_zh_a_spot_em` 有 `量比`、`涨速` 列（`realtime_quotes.py:443` 已在回退路径使用），但全市场快照成本高、限流冷却 300s（`AKSHARE_COOLDOWN_S`），且其「涨速」口径需实测核对是否等于 1 分钟。
4. **建议执行顺序（写入 PRD 待确认）**：① 主源仍走腾讯直连（现价/涨跌幅/量比 + 时间戳），服务端按 1 分钟窗口自算涨速（不新增外部依赖，且不触碰 T1/Fuyao 禁止条款）；② 并行完成「扶摇快照字段与配额/时延实测」评估报告——若大师同意放开 T1 禁入并验证其快照时延 ≤5s，可作为第二源接入；③ akshare 仅保留为回退源（其涨速字段口径实测后再决定是否采信，不直接信任）。
5. 说明：`fuyao.aicubes.cn` 文档站需同花顺账号登录查看完整 API 参考，以上字段清单来自公开文档镜像（`prices/snapshot` 页），**实现期须以实测响应复核**（标注为推断/待验证，非已核实线上行为）。

---

## 附录 A — 证据索引

| 结论 | 位置 |
|---|---|
| 前端所有 `quotes` 帧整体替换报价表（根因） | `frontend/js/watchlist/realtime.js:214-232`（替换在 `:231`） |
| degraded 帧清空报价表 | `frontend/js/watchlist/realtime.js:223-225` |
| 重试上限 3 次 | `frontend/js/watchlist/realtime.js:41,111-124`；`frontend/js/realtime-lifecycle-core.js:24,65-70` |
| 只订阅自选代码 | `frontend/js/watchlist/realtime.js:160-165,246-248` |
| 只监听 auth / storage 事件 | `frontend/js/watchlist/realtime.js:265-270` |
| 非 quotes 帧（ping/error）被丢弃 | `frontend/js/watchlist/realtime.js:217` |
| 后端首帧 full、后续 delta | `backend/api/v1/market_ws.py:112-125`（15s 周期 `:44,80-83`；心跳 `:46,127-131`） |
| 增量只比 price/volume | `backend/ws_v2.py:43-66`（`:60-62`） |
| payload 无 volume 字段 | `backend/realtime_quotes.py:239-245` |
| 降级判定与 1.5s 预算 | `backend/realtime_quotes.py:32,217-219,246-248` |
| 腾讯主源 rise_speed 恒 None | `backend/realtime_quotes.py:369-414`（`:413`） |
| 订阅上限 50、超限报错帧 | `backend/realtime_quotes.py:24`；`backend/api/v1/market_ws.py:91-95` |
| 预警阈值（前后端同源） | `frontend/js/core.js:357-387`；`backend/realtime_quotes.py:19-20` |
| 报价行模板与状态条 | `frontend/js/components/ai/view-part2.js:140-149,231-244` |
| 后端测试把空 delta 当预期 | `tests/test_ws_v2.py:166,186-196` |
| 前端测试只做源码字符串断言 | `tests/test_v66_realtime_lifecycle.py:46-100` |
| 详情页行情为日线收盘口径 | `frontend/js/components/dialogs/stock-detail.js:125-146,660-730` |
| 组合持仓现价来自 REST 快照 | `frontend/js/components/ai/view-part2.js:270-420`；`backend/api/v1/portfolio.py` |

## 附录 B — 复现脚本

- 路径：`.workbuddy/tmp/rt_delta_repro.js`（临时脚本，不入库；脚本内 `BASE` 指向 `quant-calendar-dev/frontend/js`）
- 运行：`node .workbuddy/tmp/rt_delta_repro.js`
- 期望（即当前缺陷态）：末行 `收到空增量帧 后可见报价数: 0 | WS 状态文案: 实时已连接`

## 附录 C — 本次实测记录（2026-12-29）

```
$ PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_ws_v2.py tests/test_realtime_ws.py tests/test_v66_realtime_lifecycle.py -q -m "not e2e and not network"
42 passed, 17 warnings in 25.39s

$ node tests/realtime_lifecycle_core.test.js
21 passed

$ node .workbuddy/tmp/rt_delta_repro.js
订阅帧: {"subscribe":["600105.SH","002049.SZ","000938.SZ"]}
收到首帧(全量) 后可见报价数: 3 | 000938 量比: 3.63 | 预警: 放量预警
收到增量帧(1 只变化) 后可见报价数: 1 | 键: 600105.SH
收到空增量帧 后可见报价数: 0 | WS 状态文案: 实时已连接
```

---

## 9. 实施与验收回写（2026-12-29，v7.58.0 已交付）

> 按七步流程第 7 步回写：假设被实测推翻的逐条改掉并留记录；不悄悄改数字。

### 9.1 交付范围与版本

- **M1（持久显示）+ M2（持久连接/共享行情层/1 分钟涨速）+ M3（全局 store/信号/四页接入）全部实现，以单一版本 `v7.58.0` 交付**；原规划 `v7.59.0` 并入，不单独发版（PRD 规划标号为规划值，实际发版号由大师拍板流程确认）。
- 生产/仓库版本按既有流程 bump 到 `7.58.0` 并由三端 git（GitHub / GitLab / 群晖）与 CI 流水线验证（见 TEST-PLAN 执行记录）。

### 9.2 实施中被实测推翻/修正的假设

| # | 评估稿原假设 | 实测事实 | 处理 |
|---|---|---|---|
| 1 | 可新增首屏静态模块 `realtime-quotes-store.js` 与信号模块 | 首屏静态预算只剩 **11 B**（1,399,989 / 1,400,000）且门禁「只降不升」 | **store + 信号 + 连接自愈全部落在 `frontend/js/watchlist/realtime.js`** 内，对外仍暴露 `__quantModules.realtimeQuotesStore`；把仅 ai 域消费的 `portfolio.js` 迁入 `components/ai/lazy-entry.js`，首屏预算余量回到 11,124 B（`test_bundle_budget_v534` 绿） |
| 2 | 降级/陈旧时连接态与数据态各出一段文案 | 现有 `degradedNotice()` 已含 reason/来源/截至时间，双份展示会重复 | `realtimeDataStatusText()` 在 degraded 时返回空串，由降级条单点呈现；其余 6 态（更新于/等待行情/数据延迟/已收盘快照/离线快照/空）由纯函数 `dataStatusText` 覆盖 |
| 3 | 超 200 只由服务端内部扩展/分片 | 单连接 200 更利于上游批量与连接管理 | 服务端上限 50→200（内部按 ≤50 只/批拉取）；前端 >200 时按 200 **分多条 WS**（单测 250 只 → 2 条：200+50） |
| 4 | 扶摇/akshare 可能提供涨速字段 | 扶摇公开快照字段无涨速/量比；本机无 Key（时延/配额未实测）；`data_tier.py` 仍规定 `realtime_quote` 属 T1 核心、Fuyao 禁入 | 涨速统一由 `quote_hub.RiseSpeedTracker` 60s 窗口自算（不采信任何上游涨速）；产出 `docs/EVAL-v7.58-Fuyao行情快照实测评估.md`，未接 Fuyao/akshare |
| 5 | 现场"熄灭"只由 delta 替换解释 | 复现确认主因即 delta 整体替换；另有 degraded 清空、增量字段失配（payload 无 `volume`）、腾讯源涨速为空等放大因子 | 全部按 P0/P1 修复：全量帧 + 合并兼容 + 降级保留 last-good + 服务端 1 分钟涨速 |

### 9.3 根因修复验证证据（关键项）

> 代码提交：`196d79b9`（feat(7.58)），文档/版本提交见 git log。

| 项 | 结果 |
|---|---|
| 修前复现（真实前端模块） | 首帧 3 只 → 增量帧后 1 只 → 空增量帧后 **0 只**，状态仍「实时已连接」（v1.0 §1.2） |
| 修后复现（同一脚本） | 首帧 3 只 → 增量帧后 **3 只** → 空增量帧后 **3 只**，状态「实时已连接」 |
| 前端消费端测试 | `tests/realtime_frames_consumer.test.js` **27 passed**（覆盖 A/B/C/F 组：合并、降级保留、延迟/收盘、无限重连、存活、4401、error、分片、store、信号） |
| 后端新增测试 | `tests/test_quote_hub_v758.py` **19 passed**（共享单飞、last-good、帧 v3、200 上限、涨速 60s、T1 边界） |
| 组合派生对拍 | `tests/test_v758_portfolio_derive.py` **2 passed**（8 组样本与后端 `_position_view/_build_summary` 逐字段一致） |
| 全量回归（最终树 `d0429b71`） | `pytest -q -m "not e2e and not network"`：**5658 passed, 5 skipped, 4 xfailed, 1 xpassed, 0 failed**（1464s）。首轮曾 4 failed（3 项本轮基线/门禁漂移 + 1 项本地旧日志 SLO 假红），修复后复验全绿 |

### 9.3.1 CI/CD 与三端发布（2026-12-29）

| 项 | 结果 |
|---|---|
| GitLab 流水线（master, `d0429b71`） | **pipeline 567 success**（bootstrap/security×4/gate×9/build 共 14 job 全绿；gate:unit 5662 passed） |
| GitLab 流水线（tag `v7.58.0`） | **pipeline 568**：全部阻塞 job success（含 build:package / dist-sync / gate:version）；`deploy:manual` 留待人工；`gate:unit` 首次因 `tests/test_cache.py::test_cache_store_ttl_hit_and_expire` 时序抖动失败（与本轮改动无关，master 同 commit 已绿），重试 job 4842 通过 |
| GitHub Actions CI | run **52475329357 success**（11 个硬 job 全绿） |
| GitHub Actions Docker Build & Publish | run **52475329196 success** → GHCR `ghcr.io/bangbang8000-cell/quant-calendar:{7.58.0,7.58,v7.58.0,latest}`；保留发行版 v7.58.0 / v7.57.0 |
| 三端 git | gitlab / origin(GitHub) / synology `master` 与 tag `v7.58.0`（tag 对象 `1e67ed1c` → `d0429b71`）一致；发版后文档回写提交见 git log |
| 生产部署（2026-12-29 16:39） | **已完成**：`server_upgrade.sh` 双端升级 ops(:8000)/dev(:8001) 7.57.5→7.58.0；备份锚点 `pre-20261229-163909-ops` / `pre-20261229-163931-dev`；`DEPLOY_MANIFEST.json` version=7.58.0 / git_tag=v7.58.0 / git_commit=c17bb990 / package_sha256=b2b0e092…；`/api/health` 双端 `version=7.58.0 status=ok`、self_check ok=9 warn=1 fail=0；首页注入 `v=7.58.0`、bundle `index-BJ9eZcmT.js`（md5 f0aebff5… = git blob）；28 个关键运行文件与 git blob 逐字节一致（diff=0）；重启后 ERROR/Traceback=0。详见 §10 |

### 9.4 遗留（如实）

1. **真实浏览器 E2E 未在本轮执行**：Playwright/Chromium 实跑与生产人工冒烟需在部署后补做（组件逻辑由 Node 消费端测试 + 模板编译门禁 + 构建验证覆盖）。对应 TEST-PLAN 中标注为「替代验证」的 E2E 用例。
2. **涨速首发 60s 预热**：服务重启后 1 分钟内涨速为空属设计行为，UI 隐藏而非显示 0。
3. **ubuntu 部署目录 `.git` 元数据停在旧提交**（覆盖式部署历史遗留，运行文件经清单比对为 7.57.5/本轮一致），发版校验以「文件清单 md5 + `/api/health` 版本」为准。

---

## 10. 生产部署记录（2026-12-29 16:39，ubuntu `evergreen@100.77.41.66`）

| 项 | 结果 |
|---|---|
| 目标 | `~/dsh-workspace/quant-calendar-ops`（:8000）与 `~/dsh-workspace/quant-calendar-dev`（:8001） |
| 制品 | `git -c core.autocrlf=false archive HEAD`（commit `c17bb990`，tag `v7.58.0` → `d0429b71` + 发版文档回写）→ `qc-update-7.58.0-lf.tar.gz`，sha256 `b2b0e092f219924073e19568643bd6d68b99adf2daead48b115a6aea0359dd4f`，49.6 MB（仅 tracked 文件；**不含** `.env`/`data/`/`logs/`/`node_modules`/`.venv`） |
| 首轮偏差 | 首轮用默认 `git archive` 打包：因本地 `core.autocrlf=true`，解包后运行文件为 CRLF（如 `index-BJ9eZcmT.js` 886436 B vs blob 883083 B），功能无影响但与仓库 blob 非字节一致 → 改用 `core.autocrlf=false` 重打 LF 包并重跑双端，最终运行文件与 blob **逐字节一致** |
| 执行 | `QC_GIT_COMMIT=c17bb990… QC_GIT_TAG=v7.58.0 bash ~/server_upgrade.sh /tmp/qc-update-7.58.0-lf.tar.gz 7.58.0 {ops,dev}`；备份 `pre-20261229-163909-ops`（944M）/ `pre-20261229-163931-dev`（624M） |
| 校验 | 双端 `/api/health`：`version=7.58.0 status=ok`、`self_check healthy=true ok=9 warn=1 fail=0`（与 7.57.5 基线一致）；首页注入 `v=7.58.0`；bundle `index-BJ9eZcmT.js` md5 `f0aebff5…` = git blob；`DEPLOY_MANIFEST.json` 双端一致；28 个关键文件（dist 全部资产 + 本轮改动前后端文件）与 git blob md5 diff=0；重启后 `ERROR/Traceback=CRITICAL` 计数 0；openapi 路由 381（7.57.5 为 376，+5 为本轮新增）；双端 `.env` 未被覆盖（mtime 保持 2026-11-03 / 2026-12-02） |
| 冒烟发现（如实，未修） | 未带 token 做 WS 握手：`await websocket.close(4401)` 发生在 `accept()` 之前，Starlette 回 **HTTP 403**，浏览器侧只会看到 `close 1006` 而非 4401 → 前端 `code === 4401/4403` 分支在真实浏览器不会命中（token 过期时表现为持续重连 + “连接已断开，正在重连…”）。建议后续版本改为「先 accept 再 close(4401)」或在握手前用 HTTP 401 区分，并补一条真实握手用例 |
| 清理 | 服务器 `/tmp` 两个制品包已删；归档目录 `quant-calendar-archive` 现 11G（含首轮 2 个冗余备份 `pre-20261229-163446-ops` / `pre-20261229-163511-dev`，保留待清理）；磁盘余 46G |

## 修订记录

| 版本 | 日期 | 说明 |
|---|---|---|
| v1.0 | 2026-12-29 | 初稿：根因复现 + 全站接入评估 |
| v1.1 | 2026-12-29 | 回写大师拍板结论（§8：D1–D6）；补充 D3 扶摇 API / akshare 核实备注；§0 结论同步 |
| v1.2 | 2026-12-29 | 实施与验收回写（§9）：被实测推翻假设 5 条、修复验证证据、遗留事项 |
| v1.3 | 2026-12-29 | 追加 §10 生产部署记录（双端 7.58.0、备份锚点、校验证据、冒烟发现） |
