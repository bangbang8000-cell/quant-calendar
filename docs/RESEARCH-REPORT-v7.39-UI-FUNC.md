# 调研与改进报告 — 界面与功能 13 项（v7.39）

- 报告日期：2026-12-11
- 调研范围：概览、美林时钟、择时雷达、主题色、数据源、用量统计、AI 事实校验、执行看板、短线复盘、涨停复盘、量化日历、股票/指数详情弹窗
- 调研方式：代码走查（文件+行号）、既有截图证据（`docs/ui-audit/r4-after/`）、接口与数据链路分析、本地 8000 接口实测
- 结论：13 项均可落地；其中 3 项属功能缺陷（P0），5 项属性能/布局体验（P1），5 项属视觉统一（P2）
- 本轮只出报告，不改代码
- 后续文档：[PRD-v7.39-UI-FUNC.md](PRD-v7.39-UI-FUNC.md)、[DEV-PLAN-v7.39-UI-FUNC.md](DEV-PLAN-v7.39-UI-FUNC.md)、[TEST-PLAN-v7.39-UI-FUNC.md](TEST-PLAN-v7.39-UI-FUNC.md)

---

## 0. 优先级总览

| 编号 | 事项 | 类型 | 优先级 | 结论 |
|---|---|---|---|---|
| 1 | 概览四卡文字换行 | 布局 | P1 | 可行，改栅格断点+文案 |
| 2 | 美林「当前周期」与「本轮演进」矛盾 | 正确性/展示 | **P0** | 需先对齐数据源，再统一展示 |
| 3 | 择时雷达计算缓存（24h 可配置） | 性能 | P1 | 可行，后端 TTL 缓存 |
| 4 | 主题色色块过大 | 视觉 | P2 | 可行，48px 块 → 24px 圆点 |
| 5 | akshare `stock_zh_index_daily` 报错 | 功能缺陷 | **P0** | 可行，兼容封装+测试 |
| 6 | 用量统计热度卡全宽 | 布局 | P2 | 可行，改半宽配对 |
| 7 | AI 校验失败明细内容为空 | 功能缺陷 | **P0** | 数据已有，前端未渲染 |
| 8 | 执行看板字号混杂 | 视觉 | P1 | 可行，统一字号层级 |
| 9 | 短线左栏列表加载慢 | 性能 | P1 | 可行，索引缓存 |
| 10 | 连板梯队图灰色 | 视觉 | P2 | 可行，改语义色阶 |
| 11 | 日历状态文字与策略计数器风格不一 | 视觉 | P2 | 可行，统一 chip 规格 |
| 12 | 统一调研、评估、计划 | 管理 | — | 见第 3 节 |
| 13 | 详情弹窗「今日行情与均线」卡片稀疏、存在空卡 | 布局/数据 | P1 | 合并卡片+固定列数；换手率需补数据源 |

---

## 1. 逐项问题说明

### 1. 概览四张统计卡文字换行

**现象**：内容区约 706px 时，四张卡横排，每卡约 160–170px，「已覆盖的交易日数量」「今日在池标的数量」等 10 字提示被迫折行。

**证据**
- 模板：[strategies/view-part1.js](../frontend/js/components/strategies/view-part1.js#L75-L80)，四卡同属 `.dashboard-grid`。
- 样式：[components.css](../frontend/css/components.css#L609-L630)，`.dashboard-grid .stat-card` 使用 `padding: var(--qc-card-pad)`、标签字号 `--qc-role-caption-size`（12px），未设置 `white-space`。
- 截图：[01-strategies-overview.png](ui-audit/r4-after/01-strategies-overview.png)（1600 宽下不换行，说明是窄内容区触发）。

**根因**：固定 4 列 `minmax(0,1fr)`，卡宽随容器缩小；提示文案 10 字 + 卡内边距 + 图标占位后宽度不足，且无换行保护。

**改进方案（推荐 B）**
- A：文案缩短为「已覆盖交易日」「累计覆盖标的」「启用策略数」「今日在池标的」。
- B：栅格改为 `repeat(auto-fit, minmax(190px, 1fr))`，内容区 < 800px 自动 2×2，≥ 800px 保持 4 列；`.qc-stat__hint { white-space: nowrap; text-overflow: ellipsis; overflow: hidden }`。
- C（可选）：数值与标签改为上下两行的紧凑密度，卡内 padding 16 → 14。

**验收**：1280 / 1024 / 800 / 706 四档内容宽度下，四卡提示均不折行；2×2 回退时卡高一致。

---

### 2. 美林时钟「当前周期（衰退）」与「本轮演进（复苏期）」矛盾（P0）

**现象**：顶部当前阶段显示「衰退期」，同一页「本轮演进」带中出现「复苏期」，用户感知为自相矛盾。

**证据与判定链路**
- 当前阶段：`GET /api/market/merrill-clock` → [market.py](../backend/api/v1/market.py#L29-L38) → `determine_stage()`。
- 判定顺序：[merrill_clock/_core.py](../backend/merrill_clock/_core.py#L14-L176)
  1. 多维度评分 → `_determine_stage_from_scores()` 得到 `stage`；
  2. **时间驱动切换**：阶段进度 ≥95% 且边界距离 <0.3σ 时，强制切到 `historical_stats.next_stage`（衰退的 next 即复苏），`switch_trigger='time_driven'`；
  3. **滞回**：`hysteresis.decide()` 可保持上一阶段或延迟确认；
  4. 最终 `stage` 写入 `history.current_stage` 与 `current_stage_start`。
- 本轮演进：模板 [strategies/view-part1.js](../frontend/js/components/strategies/view-part1.js#L312-L332) 使用 `mcCurrentBand.segs`，数据由前端 [merrill.js](../frontend/js/merrill.js) 基于 `merrillSnapshots` / `merrillTimeline` 计算；渲染中同时包含 `is-ghost`（斜纹=预测）段。
- 已知设计：`recession` 的 `next_stage` 为 `recovery`（[_constants.py](../backend/merrill_clock/_constants.py#L158-L200)），即“复苏”会作为**预测段**出现在演进带。

**根因判断（按可能性排序）**
1. **展示语义**：演进带把“已发生”与“预测”首尾相接，预测段（复苏）视觉权重接近实色，标题「本轮演进」易被理解为已发生；这是最可能的“假矛盾”。
2. **数据源不同步**：当前阶段取实时 `determine_stage()`，演进带取快照/时间轴；若快照未刷新或阶段刚由时间驱动/滞回切换，live 段可能仍是旧阶段（复苏）而顶部已是衰退。
3. **切换时序**：时间驱动切换后 `history.current_stage` 更新，但 `mcCurrentBand` 依赖的 `merrillSnapshots` 尚未写入本次结果，导致一屏内两个来源不一致。

**核查方法（实现前必做）**
- 同一次响应内对齐：`stage`、`timing.duration_months`、`transitions[0].to_stage`、`next_stage_prediction.stage`、最近 3 条快照的 `stage`。
- 若 `stage=recession` 且 live 段 `recovery.ghost=true` → 属展示问题（1）。
- 若 live 段 `recovery.ghost=false` → 属数据不同步（2/3），需修数据。

**改进方案**
- **单一事实源**：演进带 live 段强制取接口返回的 `stage` 与 `current_stage_start`，不再由快照推导；快照只用于「评估轨迹」。
- **预测显式化**：预测段固定斜纹 + 文案「预测」；标题改为「本轮演进（实色已发生 · 斜纹预测）」，并在预测段 tooltip 标注“尚未发生”。
- **一致性校验**：后端在响应中附 `stage_as_of`、`stage_source`（score/time_driven/hysteresis），前端当 `live_stage != stage` 时不渲染 live 段并提示“阶段同步中”。
- **回归**：新增契约测试，断言 `timing` 与 `stage` 同源；前端单测断言 live 段 stage 等于接口 stage。

**验收**：任意一次评估，顶部阶段、演进带实色末段、切换记录 `to_stage` 三者一致；预测段必须带 `ghost` 标记与“预测”文案；不允许出现两个不同的“当前阶段”。

---

### 3. 择时雷达计算缓存（建议 24h，可配置）

**证据**
- 接口：[timing_api.py](../backend/api/v1/timing_api.py#L338-L470)，`/api/timing/matrix` 每次请求实时读取行情、逐标的计算信号，未使用缓存。
- 前端：[overlay-radar.js](../frontend/js/components/overlay-radar.js#L604-L610) 每次进入/刷新都发起 POST。
- 现状：LRU/Redis 均未接入该链路；美林模块已有内存 TTL 缓存（[merrill_clock/_indicators.py](../backend/merrill_clock/_indicators.py#L282-L362)），可复用其模式。

**方案**
- 后端增加 TTL 缓存装饰器：key = `matrix:{user_scope}:{symbols_hash}:{as_of_date}:{params_hash}`，默认 TTL 24h，配置项 `timing_cache_ttl_hours`（0=关闭）。
- 存储：进程内 dict + 磁盘 JSON（`data/cache/timing/`），跨重启保留；文件 mtime 判断过期。
- 失效：手动「刷新」按钮带 `force=true`；交易日 15:30 后首个请求自动失效；symbols 变化生成新 key。
- 响应增加 `cached: true/false`、`cache_age_seconds`，前端在图表角标显示“缓存 · 2 小时前”。

**验收**：二次请求 P95 从实时计算降至 <200ms；缓存命中时返回 `cached=true`；`force=true` 可绕过；TTL 配置生效。

---

### 4. 主题色配置色块过大

**证据**
- 模板：[system/view-part2.js](../frontend/js/components/system/view-part2.js#L280-L289)，`.theme-list` 下每个 `.theme-item` 含 100% 宽色块 + 名称。
- 样式：[themes-market.css](../frontend/css/themes-market.css#L316-L352)，`.theme-list` 为 4 列网格，`.theme-color { width:100%; height:48px }`，每块约 150×48px，7 档占两行。

**方案**
- 改为一行圆点：`.theme-list { display:flex; flex-wrap:wrap; gap:12px }`；`.theme-color { width:24px; height:24px; border-radius:50% }`；`.theme-item { padding:4px; border-radius:50% }`。
- 名称移入 `title`/`aria-label`，选中态用 2px 外环 + 勾选图标；保留 `当前` 文案作为读屏文本（`.visually-hidden`）。
- 7 档一行可容纳（7×24 + 6×12 ≈ 240px），窄屏自动换行。

**验收**：桌面一行显示 7 个 24px 圆点；选中环清晰；键盘 Tab 可达；色块不再出现大矩形。

---

### 5. akshare `stock_zh_index_daily` 报错（P0）

**现象**：数据源测试返回 `stock_zh_index_daily 已在 1.20.44 更名为 index_zh_daily_sina`。

**证据**
- 调用点：[data_sources/_manager.py](../backend/data_sources/_manager.py#L356)、[data_sources/_manager_fetch.py](../backend/data_sources/_manager_fetch.py#L153)、[_manager_fetch.py#L215](../backend/data_sources/_manager_fetch.py#L215)。
- 测试 mock：[tests/test_data_sources_fetch.py](../tests/test_data_sources_fetch.py#L69)。

**方案**
- 新增封装 `_index_daily_sina(symbol)`：
  1. 优先 `ak.index_zh_daily_sina(symbol=...)`；
  2. 捕获 `AttributeError`（旧版本无新接口）回退 `ak.stock_zh_index_daily`；
  3. 统一列名（`date/open/high/low/close/volume`），兼容返回列差异。
- 3 处调用统一走封装；测试同时覆盖“新接口存在/仅旧接口”两分支。
- `requirements` 保持 `akshare` 版本下限，不锁死；在启动自检输出版本号。

**验收**：数据源「全部测试」akshare 返回成功；一线/上证指数拉取列结构一致；`pytest tests/test_data_sources_fetch.py` 通过。

---

### 6. 用量统计「页面热度」改半宽

**证据**
- 模板：[system/view-part2.js](../frontend/js/components/system/view-part2.js#L293-L317)，`.usage-card-extra` 全宽卡片，内含 7 行排行。
- 截图：[06-ops-usage.png](ui-audit/r4-after/06-ops-usage.png)，热度卡整行宽，右侧无内容，空白明显。

**方案**
- 将「资源监控」「AI 用量」「页面热度」放入 `.qc-settings-grid`：前两张各 `is-half`，热度卡 `is-half` 与「模型调用分布」并排；或热度卡半宽、右侧新增「近 30 天趋势」半宽卡。
- 排行条长度按半宽重算（百分比不变），保留近 7/14/30 天切换。

**验收**：桌面两张半宽卡并排（各约 662px）；热度卡不再通栏；窄屏单列。

---

### 7. AI 校验失败明细内容为空（P0）

**现象**：失败明细表只有「#」和「未匹配数值」两列，用户不知道是哪只股票、哪一天、原文是什么。

**证据**
- 前端：[system/view-part1.js](../frontend/js/components/system/view-part1.js#L377-L385) 仅渲染 `type="index"` 与 `prop="number"`。
- 后端：[fact_check.py](../backend/fact_check.py#L253-L279) 的 `failures` 已含 `stock_code`、`stock_name`、`date`、`number`，但前端未使用；且未附原文片段。

**方案**
- 最小修复（前端）：新增「股票」「日期」两列，使用已有字段；`number` 列加等宽字体。
- 完整体验（后端+前端）：`check_consistency` 的 failure 增加 `context`（包含该数字的原文句子，截断 80 字）与 `expected`（数据卡中的对应值/缺失），前端加「原文片段」「数据卡对照」列；表格 `max-height=360` 保持，支持展开行看全文。
- 空态保留现有文案。

**验收**：失败明细至少显示 股票/日期/数值/原文；无失败时文案不变；接口字段向后兼容。

---

### 8. 执行看板字号混杂

**证据**：模板 [strategies/view-part2.js](../frontend/js/components/strategies/view-part2.js#L270-L420) 同时使用：
- `qc-stat__value`（28px 级）、`card-title`（14px）、`strategy-name`（13px 级）、`text-sm-tertiary`（12px）、`text-xs-tertiary`（11px）、`text-10-tertiary`（10px，分组标题内）。
- 同一行内“任务名 / 计数 / 最近时间 / 状态”分别用 13/11/12/11px，视觉层级不稳定。

**方案（统一为 4 级）**
| 层级 | 用途 | 规格 |
|---|---|---|
| L1 数值 | 统计卡大数 | 28px / 600 / tabular |
| L2 标题 | 卡标题、任务名 | 14px / 600 |
| L3 正文 | 计数、日期、状态 | 12px / 400–500 |
| L4 辅助 | 时间戳、说明 | 11px / 400，仅用于非关键信息 |

- 删除 `text-10-tertiary` 在正文中的使用；状态用色彩区分而非字号。
- 执行历史表的行高与表头字号对齐 R7 规范（表头 12px、正文 12px）。

**验收**：该页可见字号仅 28/14/12/11 四档；同一行内不超过两档；无明显 10px 文本。

---

### 9. 短线复盘左栏列表加载慢

**证据**
- 接口：[shortterm.py](../backend/api/v1/shortterm.py#L468-L474)，`GET /shortterm/review/dates` 对每个日期执行 `store.load_pool(d,'review')`，逐日读文件再过滤，O(天数) 次磁盘 IO，无缓存。
- 前端：进入二级页即请求该接口，未做会话级缓存。

**方案**
- 后端：进程内 TTL 60s 缓存日期列表；启动后首次扫描生成 `review_dates.json` 索引（日期+文件 mtime），后续按索引返回；新复盘落盘时主动失效。
- 前端：`sessionStorage` 缓存 5 分钟，页面切换直接渲染骨架+缓存，后台静默刷新。
- 可选：接口支持 `limit` 与 `before` 游标，左栏只取最近 60 天。

**验收**：二次进入左栏 <300ms（本地）；新增复盘后 1 分钟内可见；日期完整性与落盘一致。

---

### 10. 连板梯队分布图使用灰色

**证据**
- [shortterm-page.js](../frontend/js/components/shortterm-page.js#L431-L470)：柱色 `sel && 命中 ? var(--color-accent) : var(--chart-split)`，**未选中时全部为灰色** `--chart-split`。
- 截图：[03-shortterm-ztpool.png](ui-audit/r4-after/03-shortterm-ztpool.png)。

**方案**
- 未选中：按板数使用主色梯度（如 `--qc-primary-300/400/500/600`，板数越高越深）；
- 选中：`--color-accent` + 其余柱降为 40% 透明度；
- 柱顶数值标签用 `--text-primary`，不使用灰色；
- 保持 `echartsTheme.registerChart` 重绘机制。

**验收**：默认状态无灰色柱；档位越高颜色越深；点击筛选高亮正常；暗色主题对比度达标。

---

### 11. 日历列表状态文字与策略计数器风格不一致

**证据**
- 状态：`calendar-page.js` 的 `.status-tab` / `.count`，以及列表行 `show-strategy-count`（[calendar-page.js#L174](../frontend/js/components/calendar-page.js#L174)）。
- 计数器样式：[themes-market.css#L625](../frontend/css/themes-market.css#L625) `.strategy-count`，与状态标签字体/字重/内边距不同。
- 截图：[02-calendar-pool.png](ui-audit/r4-after/02-calendar-pool.png)。

**方案**
- 统一 chip 规格：`font-size: 11px; font-weight: 600; line-height: 16px; padding: 2px 8px; border-radius: 9999px;`
- 状态（新入池/当前持仓/已出池）与策略计数共用 `.qc-chip` 基类，仅 `color/background` 不同；
- 数字用 `tabular-nums`，与计数器对齐。

**验收**：同一行内两类标签字号/字重/高度一致；仅颜色区分；暗色与浅色均清晰。

---

### 13. 详情弹窗「今日行情与均线」小卡片稀疏、部分卡片无内容（P1）

**现象**
- 股票详情弹窗该区块最多渲染 **13 张** `.stat-box`，在 800px 弹窗（内容宽 760px）下排成 **6 / 6 / 1** 三行 —— 最后一行只有「MA20偏离」孤零零一张，右侧 5 格留白；整块占高约 230px。
- 内嵌双栏右栏（约 560–600px 内容宽）时降为 4 列 → **4 行**，占高约 300px，用户感知"稀疏且吃掉高度"。
- 部分卡片只有占位符或空白：**换手率恒为「—」**；指数弹窗的**总市值恒为「—」**；非交易日/停牌/数据源超时时，基础 7 张卡同时为「—」。

**证据（代码 + 行号）**
- 模板：[stock-detail.js](../frontend/js/components/dialogs/stock-detail.js#L125-L181)。`sectionQuote` 标题下为 `.grid-auto`，含 7 张固定卡（收盘 / 涨跌幅 / 最高最低 / 成交量 / 换手率 / 振幅 / MA20偏离）+ 1 张 `v-if="stockQuoteSummary"` 总市值卡 + 5 张区间涨跌卡（当日/近一周/近一月/近一季/近一年）。
- 栅格：[themes-market.css](../frontend/css/themes-market.css#L53-L57) `grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 12px`；卡片 [themes-market.css](../frontend/css/themes-market.css#L58-L63) `padding: 12px`、两行文字，单卡实测约 66px。
- 宽度：[themes-market.css](../frontend/css/themes-market.css#L52) `.detail-content { padding: 20px }` + [themes.css](../frontend/css/themes.css#L835-L837) `.el-dialog__body { padding: 0 !important }` → 800px 弹窗内容宽 760px；`minmax(110px)` 下 7 列需 842px，故固定 6 列。
- 数据链路：[calendar.py](../backend/api/v1/calendar.py#L232-L248) `GET /api/calendar/stock/{code}` → [stock_info.py](../backend/stock_info.py#L189) 的 tushare `daily` 字段清单是 `ts_code,trade_date,open,high,low,close,pre_close,vol,amount,change,pct_chg,turnover_rate`。
- 接口实测（本地 8000，`600519.SH`，2026-12-10）：`daily_data` 返回 `open/high/low/close/pre_close/vol/amount/change/pct_chg`，**没有 `turnover_rate` 键** → 换手率卡恒为「—」。
- 接口实测（`/api/market/quote-summary/600519.SH`）：`changes` 与 `changes_text` 五项齐全（+0.17% / +2.73% / +6.01% / +18.71% / +8.75%），说明区间卡本身有数据；指数 `000001.SH` 返回 `total_mv_text: "指数不适用"`。
- 指数弹窗：[index-detail.js](../frontend/js/components/dialogs/index-detail.js#L35-L77) 用 `.stats-grid`；[themes-features.css](../frontend/css/themes-features.css#L427) `repeat(auto-fit, minmax(148px, 220px)); justify-content: start; gap: 16px` → 800px 宽下 4 列，5 张基础卡排成 **4 + 1**（末行孤卡），下方 5 张区间涨跌卡同样 **4 + 1**；`max 220px` 上限又使宽屏时列宽被锁死、剩余空间靠 `justify-content:start` 全部堆到右侧。

**根因**
1. **列数由宽度决定而卡数不整除**：`auto-fit + minmax(110px,1fr)` 使 13 张卡落到 6 列，必然出现「末行孤卡 + 大块空白」；容器越窄行数越多，高度线性膨胀。
2. **按字段而不是按语义排版**：「当日」与「涨跌幅」重复；成交量/成交额、换手率/振幅天然成对却被拆成独立卡；总市值、区间涨跌混在同一栅格里。
3. **换手率数据源错配（确定性缺陷）**：字段声明里有 `turnover_rate`，但 tushare `daily` 接口不返回该字段（属 `daily_basic`），后端也没有回填，前端因此永远显示「—」。
4. **空值没有统一策略**：数据缺失时仍渲染卡片、只写「—」（MA20偏离甚至写 `--`），于是出现"有卡无内容"；`daily_data` 整体为 `None`（非交易日/停牌/超时）时 7 张卡会同时变空。
5. **假数字**：振幅用 `(high - low) / pre_close`，当 `high/low` 为 `null` 而 `pre_close` 有值时，JS 把 `null` 当 0，显示 `0.00%` 而非「—」。
6. **空值套色**：`pct_chg == null` 时 `null >= 0` 为 true，占位符被渲染成上涨色。
7. **不适用 ≠ 缺失**：指数场景「总市值」概念上不存在，却被当成一个"空值卡片"占位（`v7.36` 已改成「—」+原因，但卡位仍占）。

**改进方案**

方案 A（推荐：按语义合并 + 固定列数）
- 第一行「今日」6 张：最新价（值 + 涨跌幅同卡）/ 最高·最低 / 成交量·成交额 / 换手率·振幅 / 总市值 / MA20偏离（或 MA20 值 + 偏离率同卡）。
- 第二行「区间涨跌」4 张：近一周 / 近一月 / 近一季 / 近一年；**删除与「涨跌幅」重复的「当日」**，该组加一个 12px 的组内小标题（或 `grid-column: 1 / -1` 的分隔标签）。
- 列数固定、按断点切换：≥720px `repeat(6, minmax(0, 1fr))`；520–720px `repeat(4, …)`；<520px `repeat(2, …)`。每行整除 → 无孤卡，13 张降为 10 张、3 行降为 2 行。
- 卡片内边距 12px → `var(--qc-space-2)`，数值行 `line-height: 1.15`，整块高度 ≤ 170px。

方案 B（保守：只改 CSS）
- `.grid-auto` 下限 110 → 150px、`gap: 12px → 8px`、`.stat-box` padding 12 → 8/10px；配合"不可用即隐藏"，可把 800px 下压到 2 行，但 13 张仍可能出现孤卡，属于治标。

空值与数据修复（两方案共用）
- 卡片级不可用即隐藏：`v-if` 判断"有值"而非"有对象"；`daily_data` 整体为空时改渲染单条空态条「当日行情不可用（日期 / 原因：非交易日或数据源超时）」，不再铺 7 个「—」。
- 指数总市值卡直接不渲染（`is_index` 时隐藏），不适用不当空值。
- 换手率：后端 `/api/calendar/stock/{code}` 附带 `daily_basic` 的 `turnover_rate`（`data_source_manager.get_daily_basic` 已在用），失败则该卡隐藏；同时清理 `stock_info.get_daily_data` 里无效的 `turnover_rate` 字段声明。
- 振幅三值齐全才计算；`--` 统一为 `—`；`null` 不套涨跌色。
- 指数弹窗 `.stats-grid` 同步改为固定列（`repeat(4, minmax(0,1fr))`）并去掉 220px 上限与 `justify-content:start`，让 5 张卡排满 4+1 时不出现半行空档（或合并为 4 张，直接整除）。

**验收**
- 800px 弹窗：行情区 ≤ 2 行、无孤行孤卡，整块高度 ≤ 170px；内嵌右栏（≈600px）≤ 3 行。
- 全区域无 `--`；不可用指标不出空卡；指数弹窗不出现「总市值」卡。
- 换手率在正常交易日有数值（`600519.SH` 实测有值）；非交易日/停牌显示统一空态条。
- 重复指标只出现一次（「当日」与「涨跌幅」不并存）。
- 浅色/深色 + 桌面/内嵌双栏/移动三档截图抽查；回归 `test_market_quote_summary`，新增 `test_stock_detail_quote_cards`（卡数、空值隐藏、换手率回填）。

---

## 2. 改进计划（按批次，不含时间估计）

**批次 A — 功能缺陷（P0）**
1. akshare 兼容封装 + 3 处调用替换 + 单测双分支；`requirements` 下限提到 1.20.44，低于该版本走旧接口名回退并在数据源自检提示升级。
2. AI 校验失败明细：前端补股票/日期/数值三列（不新增原文片段，零后端改动）。
3. 美林一致性：先做 API 字段对齐核查，再统一 live 段数据源；「本轮演进」预测段改斜纹/虚线并强制标注「预测」。

**批次 B — 性能与布局（P1）**
4. 择时雷达 TTL 缓存（**全用户共享**，24h 可配置，自选股不缓存）+ 前端缓存标识。
5. 短线左栏日期索引缓存 + 前端会话缓存。
6. 概览四卡 `auto-fit minmax(190px,1fr)` + 文案缩短。
7. 详情弹窗行情卡：按语义合并为 6+4 两行、固定列数断点；空值「不可用即隐藏」+ 统一空态条；换手率改由 `daily_basic` 回填；振幅/配色/占位符修正；指数弹窗栅格同步。
8. 执行看板字号四级收敛。

**批次 C — 视觉统一（P2）**
9. 主题色 24px 圆点一行。
10. 用量统计热度卡半宽。
11. 连板梯队主色梯度。
12. 日历状态/计数 chip 统一。

**批次 D — 回归与验收**
- 新增/更新测试：`test_data_sources_fetch`、`test_merrill_consistency`、`test_timing_cache`、`test_shortterm_review_dates_cache`、`test_ui_spacing`、`test_stock_detail_quote_cards`。
- 截图复核：概览、美林、择时、设置主题色、用量、AI 校验、执行看板、短线、涨停、日历、股票详情弹窗、指数详情弹窗共 12 处（桌面+内嵌双栏+移动+暗色抽查）。
- 全量非 e2e + 设计系统门禁 + CI。

---

## 3. 决策结论（2026-12-11 已确认，按此执行）

| # | 决策项 | 结论 |
|---|---|---|
| 1 | 美林「本轮演进」预测段 | **保留完整周期带**：已发生阶段实色、未发生阶段斜纹/虚线并强制标注「预测」；阶段判定逻辑不动，只统一展示与数据源 |
| 2 | 缓存范围 | **全用户共享**（默认 24h TTL，可配置）；自选股等个性化列表不缓存 |
| 3 | AI 校验失败明细 | **只展示股票 / 日期 / 数值**，仅改前端渲染，零后端风险、零额外存储 |
| 4 | akshare 兼容 | **下限提升到 1.20.44** + 保留旧版接口名回退分支，两条分支均有单测 |
| 5 | 行情卡重排 | **合并为 6+4 两行**：「最新价」卡内含涨跌幅，删除重复的「当日」；今日 6 张 + 区间 4 张，列数按断点 6/4/2 固定 |
| 6 | 行情卡空值 | **不可用即隐藏**；`daily_data` 整体缺失时只渲染一条空态条（日期 + 原因），不铺多个「—」 |

> 原待确认问题的取舍说明：第 1 项选择保留预测段（而非只显示已发生阶段），因此「本轮演进」需承担“预测”标注职责；第 4 项选择双分支兼容，部署环境低于 1.20.44 时仍可启动，但会在数据源自检里提示升级。

---

## 4. 风险与边界

- 美林属决策展示，任何口径调整都必须保持“阶段判定逻辑不变”，只统一展示与数据源，避免影响已有信号。
- 缓存必须可手动失效，避免收盘后仍显示旧矩阵。
- akshare 兼容层需覆盖返回列差异，不能在无网络环境下阻塞启动。
- 视觉调整仅限样式与文案，不改数据结构与 API 契约（AI 校验新增字段、行情卡 `turnover_rate` 回填除外，且向后兼容）。
- 行情卡「不可用即隐藏」必须保证卡片数量不会因数据源抖动在不同页面间跳变幅度过大；以 `daily_data` 是否整体可用作为唯一分界（要么全展示，要么整块空态条）。
