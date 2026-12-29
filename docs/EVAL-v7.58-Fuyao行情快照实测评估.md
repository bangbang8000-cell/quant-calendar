# EVAL — 同花顺扶摇（Fuyao）行情快照能力评估（v7.58 FR-758-D03 边界）

| 项 | 内容 |
|---|---|
| 日期 | 2026-12-29 |
| 触发 | 大师拍板 D3：涨速来源按「服务端 1 分钟涨速 → 评估同花顺扶摇 API 是否有该能力 → 再看 akshare」推进 |
| 结论 | **本期不接入 Fuyao**：① 公开文档的行情快照无「涨速 / 量比」字段；② 项目数据分层契约 `T1_CORE` 明文禁止 Fuyao 进入 `realtime_quote`；③ 本机未配置 Key，时延/配额未实测。服务端 1 分钟涨速改由共享行情层用腾讯直连快照自算（已落地） |

## 1. 已核实事实

### 1.1 扶摇行情快照（公开文档字段清单）

端点：`GET /api/a-share/prices/snapshot`（Base `https://fuyao.aicubes.cn`，`X-api-key` 鉴权）

| 字段 | 说明 |
|---|---|
| `thscode` / `ticker` | 带后缀 / 纯代码 |
| `last_price` | 最新成交价 |
| `price_change` / `price_change_ratio_pct` | 涨跌额 / 涨跌幅(%) |
| `open_price` / `high_price` / `low_price` / `prev_price` | 开/高/低/昨收 |
| `volume` / `turnover` | 成交量(股) / 成交额 |
| `timestamp` | 数据就绪时间(毫秒) |

- 支持 `thscodes` 批量或 `limit/offset` 全市场分页；**响应不含中文名**（需另调 tickers 接口）。
- **没有「涨速」字段，也没有「量比」字段**。
- 来源：扶摇公开文档镜像 `docs/api/endpoints-prices.md`（GitHub 镜像，检索日期 2026-12-29）；官方文档站 `fuyao.aicubes.cn/docs` 需同花顺账号登录，完整页以官方为准。

### 1.2 项目内契约（已核实）

- `backend/data_tier.py`：`T1_CORE` 含 `realtime_quote`；`T1_FORBIDDEN = {'fuyao'}` — **自选实时属 T1 核心，Fuyao 硬禁入**（PRD FR-6.7.8 / D21）。不修改该契约就不得在 `realtime_quotes.py` / `quote_hub.py` 引入 Fuyao（已有测试守护：`tests/test_quote_hub_v758.py::test_fuyao_forbidden_in_t1_and_absent_from_realtime`）。
- `backend/data_sources/_fuyao.py`：能力开关仅 `prices / valuation / special / news / concept / dwh`，无实时报价/涨速专用能力。

### 1.3 未实测项（如实标注）

| 项 | 状态 | 原因 |
|---|---|---|
| 快照时延（P50/P95） | **未实测** | 本机 `.env` 未配置 `FUYAO_API_KEY` / `HITHINK_FINANCE_API_KEY`，无凭据无法调用 |
| 配额消耗 | 未实测（配置默认 `daily_limit: 3000`） | 同上 |
| 上游刷新粒度（`timestamp` 更新频率） | 未实测 | 同上 |

## 2. 结论与建议

1. **涨速不依赖 Fuyao**：由 `quote_hub.RiseSpeedTracker` 用已接入的腾讯快照 `(quote_ts, price)` 按 60s 窗口自算 1 分钟涨速（统一口径，不采信任何上游自带涨速字段），已实现并有单测。
2. **若未来要用 Fuyao 做第二源**：
   - 先由大师批准放开 T1 禁入条款（修改 `data_tier.py` 与 FR-6.7.8/D21），并配置 Key；
   - 补做实测：批量 50 只快照 P95 时延（目标 ≤1.5s，对齐降级预算）、`timestamp` 刷新粒度（≤5s 才有意义）、日配额 3000 次能否覆盖 5s 节拍（单日 11,520 次会超 → 只能做回退/按需源）；
   - 届时涨速仍由服务端统一 60s 窗口计算（不直接采信上游字段）。
3. **akshare**：`stock_zh_a_spot_em` 有量比/涨速列，但全市场快照成本高、限流冷却 300s，仅保留为回退源；其涨速字段口径未对齐 1 分钟，本期**不采信**。
