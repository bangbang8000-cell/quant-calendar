# 开发计划 — 界面与功能 13 项（v7.39 / UI-FUNC）

- 版本：v7.39-UI-FUNC
- 日期：2026-12-11
- 关联：[PRD-v7.39-UI-FUNC.md](PRD-v7.39-UI-FUNC.md)、[TEST-PLAN-v7.39-UI-FUNC.md](TEST-PLAN-v7.39-UI-FUNC.md)、[RESEARCH-REPORT-v7.39-UI-FUNC.md](RESEARCH-REPORT-v7.39-UI-FUNC.md)
- 原则：先修缺陷（A）→ 再改性能与布局（B）→ 最后统一视觉（C）；每批可独立上线、可独立回退

---

## 1. 代码定位总表

| # | 需求 | 前端位置 | 后端/数据位置 |
|---|---|---|---|
| 1 | 概览四卡折行 | `strategies/view-part1.js:75-80`；`themes-market.css:355-365`；`components.css:609-630` | — |
| 2 | 美林预测段 | `strategies/view-part1.js:312-337`；`strategies-page.js:428-494、581-589`；`layout.css:1028-1033` | `merrill_clock/_core.py:14-176`（不改）、`merrill_history.py:381-476` |
| 3 | 择时缓存 | `components/overlay-radar.js:575-619` | `api/v1/timing_api.py:338-470`、`config.py:16-60` |
| 4 | 主题色一行 | `system/view-part2.js:280-289`；`themes-market.css:316-352` | — |
| 5 | akshare 兼容 | — | `data_sources/_manager_fetch.py:153、215`；`data_sources/_manager.py:356`；`requirements.txt` |
| 6 | 热度卡半宽 | `system/view-part2b.js:293-317`；`layout.css:250-295` | — |
| 7 | AI 校验明细 | `system/view-part1.js:382-385` | `fact_check.py:253-279`（字段已有，不改） |
| 8 | 执行看板字号 | `strategies/view-part2.js:269-365`；`themes-market.css:615-628` | — |
| 9 | 短线左栏加速 | `components/shortterm-page.js:56-66、727`；`components/shortterm/logic-cache.js:31-45` | `api/v1/shortterm.py:152-179、370-384、444-456` |
| 10 | 连板梯队配色 | `components/shortterm-page.js:431-470` | `api/v1/shortterm.py`（数据不变） |
| 11 | 日历计数 chip | `components/calendar-page.js:92-95`；`themes-market.css:249-274`；`themes-components.css:347-365` | — |
| 13 | 详情弹窗行情卡 | `dialogs/stock-detail.js:125-181`；`dialogs/index-detail.js:35-77`；`themes-market.css:52-65`；`themes-features.css:427`；`app-logic/detail.js:14-25` | `api/v1/calendar.py:232-248`；`stock_info.py:172-204`；`api/v1/market_extras.py:88-124`；`market_quote_summary.py:156-217` |

---

## 2. 技术方案

### 2.1 FR-01 概览四卡（`themes-market.css`）

现状：`repeat(auto-fit, minmax(148px, 168px)); justify-content: start`，卡宽被锁死 168px，706px 内容区 4 列时每列约 164px，提示折行。

```css
/* v7.39 (FR-01): 内容驱动列宽 + 断点回退, 消除 168px 上限与右侧留白 */
.dashboard-grid {
    grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    justify-content: stretch;
}
@media (max-width: 1100px) {
    .dashboard-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
```

模板（`view-part1.js`）四张卡提示文案缩短，并在 `components.css` 追加：

```css
.qc-stat__hint {
    display: block;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
```

断点换算：侧栏展开时内容宽 ≈ 视口 − 280px，故 PRD 的「内容区 800px」≈ 视口 1080px，媒体查询取 `max-width: 1100px`；验收仍以内容宽为准（用 DevTools 量 `.dashboard-grid` 的宽度）。

注意：`.dashboard-grid` 同时被执行看板复用（`view-part2.js:284、318`），改动后执行看板四卡也会变成弹性宽；这是期望行为（等高、铺满），需在执行看板截图中一并复核。

### 2.2 FR-02 美林预测段（模板 + 计算 + CSS）

现状：预测段已用 5px 斜纹（`strategies-page.js:581-589`），但 `.mc-seg.is-ghost` 仅降字重（`layout.css:1032`），且段内没有「预测」字样；`_mcBand` 追加的下一阶段名称形如「复苏期 (预测)」，在带内与实色段肉眼接近。

改动三点：

1. **斜纹加强 + 段内标识**（`mcSegStyle`）：

```js
if (g.ghost) {
  return { left: g.left + '%', width: g.width + '%', color: 'var(--text-secondary)',
           borderLeft: '3px dashed ' + c,
           background: 'repeating-linear-gradient(45deg, ' + _segFill(c) + ' 0, '
             + _segFill(c) + ' 6px, var(--surface-card) 6px, var(--surface-card) 12px)' };
}
```

模板（`view-part1.js:326-331`）在段内增加标识：

```html
<span v-if="g.ghost && g.width > 8" class="mc-seg-badge">预测</span>
<span class="mc-seg-name" v-if="g.width > 9">{{ g.name }}</span>
```

```css
.mc-seg.is-ghost { font-weight: var(--font-normal); }
.mc-seg.is-ghost .mc-seg-name { color: var(--text-secondary); }
.mc-seg-badge {
  flex: none; padding: 0 4px; border-radius: var(--qc-radius-small);
  font-size: var(--qc-font-size-xs); font-weight: var(--font-medium);
  background: var(--qc-muted); color: var(--text-secondary);
}
```

2. **live 段同源**：`mcCurrentBand`（`strategies-page.js:487-494`）在调用 `_mcBand` 前，把当前周期里 `is_current` 阶段的 `stage` 强制对齐 `merrillData.stage`；若时间轴当前阶段与实时阶段不同，返回 `syncWarning: true`，模板在 `.mc-band-title` 右侧渲染「数据未同步」chip（`title` 说明两者名称）。

3. **措辞统一**：`mcSegTitle()` 对 ghost 段前缀「预测 · 概率 xx%」；`viewport` 的 hint 文案保持「实色=已发生 · 斜纹=预测」。

**不改**：`merrill_clock/_core.py` 的 `determine_stage`、`hysteresis`、时间驱动切换；`merrill_history.build_timeline` 只消费不改写。回归需对固定指标样本做 golden 对比。

### 2.3 FR-03 择时矩阵缓存（新增通用 TTL 缓存）

新增 `backend/ttl_cache.py`（约 40 行，供 FR-03 与 FR-09 复用）：

```python
"""进程内 TTL 缓存 (单进程 uvicorn; 多 worker 下各自独立, 命中率下降但不影响正确性)"""
class TTLCache:
    def get(self, key):        # 命中且未过期返回值, 否则 None
    def set(self, key, val, ttl_seconds): ...
    def invalidate(self, prefix=''): ...
    def reset(self): ...
```

`timing_api.py`：

- 缓存键：`sha256(json.dumps({'symbols': sorted(symbols), 'sids': sorted(sids),
  'use_prev': use_prev, 'params': params}, sort_keys=True))`。
- TTL：`settings.TIMING_CACHE_TTL_HOURS`（`config.py` 新增，默认 `24`，`0` 关闭）。
- 请求体新增 `force_refresh: bool`；命中时直接返回缓存结果并附加：
  `{"cached": true, "cached_at": "...", "ttl_hours": 24}`。
- 结果写缓存时同样附加 `cached: false`，保证前端字段始终存在。

`overlay-radar.js`：

- `loadMatrix` 增加 `force` 参数；工具栏加「重算」按钮调用 `loadMatrix(true)`。
- 矩阵头部展示 `cached ? '缓存于 ' + relTime(cached_at) : '实时计算'`。
- 不改变 `matrixSource` 两种取数路径。

### 2.4 FR-04 主题色（`themes-market.css` + 模板微调）

```css
.theme-list { grid-template-columns: repeat(6, minmax(0, 1fr)); gap: var(--qc-space-3); }
.theme-item { padding: var(--qc-space-1); }
.theme-color {
    width: 24px; height: 24px; border-radius: 50%;
    margin: 0 auto var(--qc-space-1);
}
.theme-item.active { border-color: transparent; transform: none; }
.theme-item.active .theme-color {
    box-shadow: 0 0 0 2px var(--surface-card), 0 0 0 4px var(--primary-color);
}
@media (max-width: 768px) { .theme-list { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
```

模板（`view-part2.js:281-289`）结构不变（色块 + 名称 + 「当前」），仅去掉 `.theme-item.active` 的缩放依赖。

### 2.5 FR-05 akshare 指数接口兼容

新增 `backend/data_sources/_index_daily.py`：

```python
def fetch_index_daily(symbol):
    """symbol 形如 'sh000001'。优先新接口, 回退旧接口, 统一列名。"""
    ak = _ak()
    fn = getattr(ak, 'index_zh_daily_sina', None)
    if fn is not None:
        df = fn(symbol=symbol)
    else:
        legacy = getattr(ak, 'stock_zh_index_daily', None)
        if legacy is None:
            raise RuntimeError('akshare 无可用指数日线接口 (version=%s)' % getattr(ak, '__version__', '?'))
        df = legacy(symbol=symbol)
    return _normalize(df)   # date/open/high/low/close/volume → trade_date/open/high/low/close/vol
```

- 三处调用点（`_manager_fetch.py:153、215`；`_manager.py:356`）替换为 `fetch_index_daily(symbol)`，删除直调。
- `requirements.txt` 中 `akshare>=1.20.44`；`_health.py` 自检读取 `akshare.__version__`，低于 1.20.44 时给出「建议升级」而非失败。
- 旧接口列名与新接口差异在 `_normalize` 内映射（`date→trade_date`、`volume→vol`）。

### 2.6 FR-06 页面热度半宽

模板：把 `view-part2b.js:293-317` 的 `<div class="usage-card-extra usage-card">` 移动到 `</div><!-- /usage-card-grid -->`（L291）之前，成为网格第 5 个单元。

```css
/* 删除全宽语义 */
.usage-card-grid + .usage-card-extra { margin-top: 0; }
.usage-card-extra { grid-column: auto; }
@media (max-width: 1024px) { .usage-card-extra { grid-column: 1 / -1; } }
```

半宽下排行条数由模板 `slice(0, 10)` 改 `slice(0, 6)`，并给列表容器加 `max-height: 220px; overflow-y: auto`；单列断点恢复 10 条（用 CSS 无法切条数，改为 `slice(0, 10)` 交给滚动裁剪，避免模板与断点耦合）。

### 2.7 FR-07 AI 校验失败明细三列

`system/view-part1.js:382-385` 表格增加两列：

```html
<el-table-column type="index" label="#" width="56" />
<el-table-column label="股票" min-width="150">
  <template #default="{ row }">
    {{ row.stock_name || row.name || '—' }}<span v-if="row.stock_code" class="text-xs-tertiary">{{ row.stock_code }}</span>
  </template>
</el-table-column>
<el-table-column label="日期" width="110">
  <template #default="{ row }">{{ row.date || '—' }}</template>
</el-table-column>
<el-table-column prop="number" label="未匹配数值" />
```

后端字段已存在（`fact_check.py:253-279` 的 `failures` 含 `stock_code/stock_name/date/number`），不改。

### 2.8 FR-08 执行看板字号四级

在 `themes-market.css` 执行看板作用域（父容器加 `qc-exec-board` 类）内：

```css
.qc-exec-board { font-size: var(--qc-font-size-sm); }
.qc-exec-board .strategy-name { font-size: var(--qc-font-size-base); font-weight: var(--font-medium); }
.qc-exec-board .strategy-count { font-size: var(--qc-font-size-sm); font-weight: var(--font-semibold);
                                  font-variant-numeric: tabular-nums; }
.qc-exec-board .text-xs-tertiary { font-size: var(--qc-font-size-xs); font-weight: var(--font-normal); }
.qc-exec-board .card-title { font-size: var(--qc-font-size-base); font-weight: var(--font-semibold); }
```

模板只在 `view-part2.js:270` 的根 div 增加 `qc-exec-board` 类，不改内容。

### 2.9 FR-09 短线左栏列表加速

实测调用链是 `shortterm-page.js:58-66` → `GET /api/shortterm/dates/summary`，**不是** `/review/dates`（后者仅历史检索用）。后端 `shortterm.py:152-179` 对 `list_dates()` 前 15 天逐日 `_cached_bundle` + `load_pool(d,'zt')`。

改动：

1. 新增列表级缓存（复用 `ttl_cache.TTLCache`）：
   键 `dates_summary|{limit}|{latest_date}`，TTL 300s；响应加 `cached: bool`。
   这是主要优化手段：逐日 `_cached_bundle` + `load_pool(d,'zt')` 的循环每 5 分钟只跑一次。
2. 可选进一步优化：在 `_overview_bundle` 返回值中附带 `zt_count`（它已经 `load_pool(date,'zt')` 计算 ladder），`dates/summary` 直接复用，省掉每轮多一次池读取；若改动 `_overview_bundle` 影响面偏大，可推迟到后续版本。
3. 失效点：`POST /capture`（L182）与 `POST /review`（L444）成功后 `invalidate('dates_summary')`。
4. 前端 `logic-cache.js` 的 `cacheTtl(url)` 对 `/api/shortterm/dates/summary` 返回 300s（其余保持现状），`loadDateList(force)` 在「重新生成复盘」后传 `true`。
5. 加载态：左栏在 `dateListLoading` 时渲染 8 条骨架行，避免空列表闪烁。

### 2.10 FR-10 连板梯队语义色

`shortterm-page.js:431-470` 的柱色映射由 `var(--chart-split)` / `var(--color-accent)` 改为按连板高度取色：

```js
const LADDER_TONES = {
  1: 'var(--state-info-tint)', 2: 'var(--state-warning-tint)',
  3: 'var(--state-danger-tint)', high: 'var(--color-accent)'
};
// 未选中: color-mix(in srgb, tone 55%, var(--surface-card)); 选中: tone
```

全部使用既有语义令牌（`--state-*-tint`、`--color-accent`），不新增 `--chart-series-*` 等新令牌，也不写裸 hex。图例同步同一映射；无数据柱保持 `--border-light`。

### 2.11 FR-11 日历计数 chip 统一

统一到同一条规则（`themes-market.css` 追加，`themes-components.css` 移动端覆盖同值）：

```css
.status-tab .count,
.strategy-count {
    font-size: var(--qc-role-caption-size);
    font-weight: var(--qc-font-weight-semibold);
    font-variant-numeric: tabular-nums;
    line-height: 1.4;
    padding: 0 var(--qc-space-1);
    border-radius: var(--qc-radius-small);
}
```

差异只保留 `background`/`color`（新入池=上涨色、已出池=下跌色、策略计数=主色）。移动端 `themes-components.css:354` 的 `font-size: var(--qc-font-size-sm) !important` 改为同一 caption 令牌，去掉 `!important` 依赖。

### 2.12 FR-13 详情弹窗行情卡（重点）

#### 2.12.1 模板重构（`stock-detail.js:125-181`）

```
第一行「今日」（6 张）
  1 最新价      值：close；副行：pct_chg（涨跌色）
  2 最高·最低   high / low
  3 成交量·成交额 vol（万手）+ amount（亿）
  4 换手率·振幅 turnover_rate + amplitude（三值齐全才算）
  5 总市值      total_mv_text（仅个股）
  6 MA20偏离    ma20 值 + 偏离率
第二行「区间涨跌」（4 张）
  近一周 / 近一月 / 近一季 / 近一年（changes_text 有值才渲染该卡）
```

计算属性集中到 `app-logic/detail.js`（新增 `stockQuoteCards` computed），模板只做渲染，避免 13 处内联表达式：

```js
const stockQuoteCards = computed(() => {
  const d = stockDetail.value?.daily_data || {};
  const q = stockQuoteSummary.value || {};
  const cards = [];
  const num = (v) => (v === null || v === undefined || v === '' ? null : Number(v));
  // 每张卡返回 { key, label, value, sub, tone } 或 null
  ...
  return cards.filter(Boolean);
});
```

空态判定：`stockDetail.value?.daily_data` 为空对象/`null` 时，模板渲染单条空态条：

```html
<div v-if="quoteUnavailable" class="quote-empty">
  当日行情不可用（{{ selectedDate }} · {{ quoteUnavailableReason }}）
</div>
```

`quoteUnavailableReason` 由前端按场景给出：非交易日 / 停牌或无成交 / 数据源超时（后端 `daily_data=null` 时无法区分时统一「非交易日或数据源超时」）。

#### 2.12.2 栅格与密度（`themes-market.css:52-65`）

```css
.quote-grid {
    display: grid; gap: var(--qc-space-2);
    grid-template-columns: repeat(6, minmax(0, 1fr));
}
@media (max-width: 720px) { .quote-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
@media (max-width: 520px) { .quote-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.quote-grid .stat-box { padding: var(--qc-space-2); }
.quote-grid .stat-value { line-height: 1.15; }
.quote-grid .stat-sub { font-size: var(--qc-role-caption-size); color: var(--text-secondary); }
```

`.grid-auto` 保留给其它区块，不再被行情区使用。

#### 2.12.3 换手率回填（后端）

`calendar.py:240-246` 在拿到 `daily_data` 后补一次 `daily_basic`：

```python
if daily_data is not None and daily_data.get('turnover_rate') is None:
    try:
        db = await asyncio.to_thread(data_source_manager.get_daily_basic, stock_code)
        if db and db.get('turnover_rate') is not None:
            daily_data['turnover_rate'] = db['turnover_rate']
            daily_data['total_mv'] = daily_data.get('total_mv') or db.get('total_mv')
    except Exception:
        pass  # 回填失败不阻断详情
```

同时删除 `stock_info.get_daily_data` 请求字段里无效的 `turnover_rate`（`stock_info.py:189`），避免误导。

#### 2.12.4 指数弹窗栅格（`index-detail.js` + `themes-features.css:427`）

`.stats-grid` 改为 `repeat(4, minmax(0, 1fr)); justify-content: stretch; gap: var(--qc-space-3)`；「总市值」卡在模板直接删除（L56-63），不再渲染「—」。成交量/成交额保持 `v-if="indexDetail.vol/amount"`。

---

## 3. 契约与配置变更

| 类型 | 变更 | 兼容性 |
|---|---|---|
| API 响应 | `/api/timing/matrix` 新增 `cached/cached_at/ttl_hours` | 只增不改 |
| API 请求 | `/api/timing/matrix` 新增可选 `force_refresh` | 缺省 false |
| API 响应 | `/api/shortterm/dates/summary` 新增 `cached` | 只增不改 |
| API 数据 | `/api/calendar/stock/{code}` 的 `daily_data.turnover_rate` 可能非空 | 字段本已存在，仅补值 |
| 配置 | `config.py` 新增 `TIMING_CACHE_TTL_HOURS: int = 24`（`.env` 可覆盖，0 关闭） | 默认值不改变行为 |
| 依赖 | `akshare>=1.20.44`（保留旧接口回退） | 旧版本仍可运行 |
| CSS | 新增 `.quote-grid`、`.mc-seg-badge`、`.qc-exec-board`、`.quote-empty` | 不删除既有类 |
| 前端计算 | 新增 `stockQuoteCards`、`mcCurrentBand.syncWarning` | 无外部契约变化 |

---

## 4. 实施顺序（批次内按依赖排列）

### 批次 A — 功能缺陷（P0）

1. **FR-05 akshare 兼容**：新增封装 → 替换 3 处 → 单测三分支 → 数据源自检提示。
2. **FR-07 AI 校验明细**：前端加两列 → 空值兜底 → 截图核对。
3. **FR-02 美林预测段**：先跑 golden（`determine_stage` 输入输出不变）→ 再改 `_mcBand`/`mcSegStyle`/模板/CSS → 截图对比。

### 批次 B — 性能与布局（P1）

4. **FR-03 择时缓存**：`ttl_cache.py` → `config.py` → 矩阵读写缓存 → 前端缓存标识与重算。
5. **FR-09 短线左栏**：列表级缓存 + `zt_count` 复用 + 失效点 → 前端 TTL 与骨架。
6. **FR-01 概览四卡**：栅格 + 文案 + 省略号 → 五档宽度自测。
7. **FR-13 行情卡**：`stockQuoteCards` → 模板 6+4 → 栅格 → 换手率回填 → 振幅/配色/占位符 → 指数弹窗。
8. **FR-08 执行看板字号**：作用域类 + 四级字号 → 截图核对。

### 批次 C — 视觉统一（P2）

9. **FR-04 主题色**：6 列圆点 + 选中环 + 移动端 3 列。
10. **FR-06 热度卡**：并入网格 + 半宽截断 + 单列回退。
11. **FR-10 连板梯队**：色阶映射 + 图例。
12. **FR-11 计数 chip**：统一字号/字重/等宽数字 + 移动端覆盖同值。

### 批次 D — 回归与发布

13. 全量非 e2e 测试、设计系统门禁、版本 bump 到 `7.39.0`、CHANGELOG、验收记录、截图归档。

---

## 5. 自测与门禁

```bash
# 前端样式编译（每次改 CSS 必跑）
python3 scripts/build_css.py

# 设计系统门禁
bash scripts/gate-version.sh v7.39.0

# 后端定向测试
python3 -m pytest tests/test_v66_quote_fmt.py tests/test_data_sources.py tests/test_merrill_clock.py -q
python3 -m pytest tests/test_v739_ui_func.py -q          # 本批新增

# 静态审计（裸 hex / !important / 内联样式预算）
python3 scripts/audit_ui.py --check
```

---

## 6. 回退方案

| 变更 | 回退方式 | 影响面 |
|---|---|---|
| 择时缓存 | `TIMING_CACHE_TTL_HOURS=0` 重启，行为回到实时计算 | 无数据影响 |
| akshare 封装 | 封装层保留旧接口分支；必要时 git revert 单文件 | 指数日线取数 |
| 行情卡重排 | 模板与 `stockQuoteCards` 同批回退；CSS 类无外部依赖 | 详情弹窗 |
| 美林预测段 | 只改前端展示；回退后阶段判定不受影响 | 策略总览展示 |
| 视觉统一（C 批） | 纯 CSS，可单独回退 | 无功能影响 |

---

## 7. 交付清单

**后端**
- 新增 `backend/ttl_cache.py`、`backend/data_sources/_index_daily.py`
- 修改 `backend/config.py`、`backend/api/v1/timing_api.py`、`backend/api/v1/shortterm.py`、`backend/api/v1/calendar.py`、`backend/stock_info.py`、`backend/data_sources/_manager.py`、`backend/data_sources/_manager_fetch.py`、`backend/data_sources/_health.py`、`requirements.txt`

**前端**
- 修改 `frontend/js/components/strategies/view-part1.js`、`strategies/view-part2.js`、`strategies-page.js`、`components/system/view-part1.js`、`components/system/view-part2.js`、`components/system/view-part2b.js`、`components/overlay-radar.js`、`components/shortterm-page.js`、`components/shortterm/logic-cache.js`、`components/calendar-page.js`、`components/dialogs/stock-detail.js`、`components/dialogs/index-detail.js`、`js/app-logic/detail.js`
- 修改 `frontend/css/themes-market.css`、`themes-features.css`、`themes-components.css`、`layout.css`、`components.css`
- 重新生成 `frontend/css/app.css`

**文档**
- CHANGELOG、验收记录、本三份计划
