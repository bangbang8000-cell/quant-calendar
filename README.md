<p align="center">
  <img src="frontend/logo.svg" alt="量化日历" width="88" height="88">
  <h1 align="center">量化日历</h1>
  <p align="center">
    <strong>Quant Calendar</strong> — 宏观周期 · 多因子选股 · AI 评估 · 短线复盘 · 研究底座，一个本地运行的 A 股量化工作台。
  </p>
  <p align="center">
    <a href="https://github.com/bangbang8000-cell/quant-calendar/releases"><img src="https://img.shields.io/github/v/release/bangbang8000-cell/quant-calendar?color=blue&label=release" alt="release"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="license"></a>
    <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="python">
    <img src="https://img.shields.io/badge/vue-3.x-42b883" alt="vue">
    <img src="https://img.shields.io/badge/tests-CI%20gate%3Aunit-success" alt="tests">
    <a href="https://github.com/bangbang8000-cell/quant-calendar/stargazers"><img src="https://img.shields.io/github/stars/bangbang8000-cell/quant-calendar?style=social" alt="stars"></a>
  </p>
</p>

<p align="center">
  <b>今天该看什么，做成一张日历。</b><br>
  宏观周期 · 多因子选股 · AI 评估 · 短线复盘 · 回测审计
</p>

<p align="center">
  <a href="#快速开始"><b>5 分钟本地跑起来</b></a> ·
  <a href="https://qm.qq.com/q/XidpQmNscg"><b>加入 QQ 交流群</b></a> ·
  <a href="https://github.com/bangbang8000-cell/quant-calendar/stargazers"><b>Star 本项目</b></a>
</p>

<p align="center">
  <img src="assets/screenshots/策略总览.png" width="32%" alt="策略总览">
  <img src="assets/screenshots/量化日历.png" width="32%" alt="量化日历">
  <img src="assets/screenshots/评估历史.png" width="32%" alt="AI 评估">
</p>

---

## 一句话

把「今天该看什么」做成一个日历：**宏观周期 → 策略选股 → AI 评估 → 短线复盘 → 研究验证**，全部本地跑、数据可追溯、口径写在页面上。

自 v6.7 起接入同花顺（Fuyao）数据平台，形成一条完整的数据产品线（v6.7 → v7.59），当前版本 **v7.59.0**（全站菜单加载速度优化：后端事件循环解耦 + 热点缓存并发化 + 过期后台刷新（SWR）+ 前端 N+1 收敛，39 个二级菜单逐页门禁 P95 11,894ms → 1,741ms，见 docs/PRD-v7.59-全站菜单加载速度优化.md）。

| 维度 | 现状 |
|---|---|
| 数据源 | 四源热备 `sxsc_tushare → tushare → akshare → fuyao`，任一家挂掉自动降级 |
| 数据底座 | 本地 DuckDB 全市场面板：**10,368,988 行 / 5,577 只 / 10 年日 K + 复权因子** |
| 行业覆盖 | 同花顺行业 **320/320 全覆盖**，5/20/60 日横截面相对强度 |
| 质量门禁 | 测试数以 **CI `gate:unit` 实测为准**（不在文档硬编码，避免版本间漂移）、GitLab CI 14/14 绿（GitHub Actions 发布流水线由 `v*` tag 触发）、ruff、体积预算、静默异常、PIT 防未来函数审计、零 Fuyao 演练 |

## QQ 交流群

量化日历交流1群（群号 **1139423175**）：https://qm.qq.com/q/XidpQmNscg

部署答疑、版本通知、策略讨论，群内提供只读体验账号。加群前请先 Star 本项目。

<p align="center">
  <img src="assets/qq-group.jpg" width="240" alt="量化日历交流1群 二维码">
</p>

---

## 功能地图

| 域 | 能力 | 入口 |
|---|---|---|
| 🧭 宏观研判 | 美林时钟五维度评分、周期四阶段判断、修正与快照 | 首页 / 宏观 |
| 📈 策略选股 | 动量 / 反转 / 质量 / 资金流四套策略、共识榜、入池出池统计 | 策略概览 |
| 🤖 AI 评估 | DeepSeek / OpenAI / 豆包等（OpenAI 兼容协议），技术指标自动注入，历史可追溯 | AI 评估 |
| 🗓️ 日历与行情 | 日/周/月/年视图、内置 K 线、多周期涨跌幅 | 量化日历 |
| 🕯️ K线形态与信号 | 经典形态 61 种（默认 8）、三级上下文过滤、主图标注；道氏 / ATR / 九转 / Ichimoku / 缺口 / MTF；RS 强度与趋势拐点；缠论 / 谐波 / SMC / VCP | 量化日历 · K线 |
| 🔥 短线复盘 | 三池（涨停/炸板/跌停）、涨停原因、连板梯队、连板天梯、情绪脉冲 | 短线复盘 |
| 🧪 研究看板 | 行业强度矩阵、龙虎榜资金拓扑、热榜共振、离线单文件导出 | 短线复盘 · 概览 |
| 🗄️ 数据底座 | DuckDB 面板、复权视图 `v_daily_qfq/v_daily_hfq`、增量同步、7 天备份 | `/api/dwh/*` |
| 🛡️ 质量与审计 | PIT 审计五项、口径禁称守护、零源演练 | `/api/research/pit-audit` |
| ⚙️ 系统 | 数据源管理（密钥只从环境变量读）、飞书推送、监控 `/metrics`、开放 API Key | 系统配置 |

---

## 界面预览

> 以下截图基于 **v7.22.0**、**亮色 · 紫色主题**，在 1440×900 实机采集；AI 截图取自一次评估成功后的结果页。

<details open>
<summary><b>策略总览</b> — 策略共识榜、新版股票行、个股详情</summary>
<p align="center"><img src="assets/screenshots/策略总览.png" alt="策略总览" width="90%"></p>
</details>

<details>
<summary><b>量化日历</b> — 日/周/月/年视图，入池出池与内置 K 线</summary>
<p align="center"><img src="assets/screenshots/量化日历.png" alt="量化日历" width="90%"></p>
</details>

<details>
<summary><b>择时信号矩阵</b> — 买入 / 加仓 / 持有 / 减仓 / 卖出文字信号</summary>
<p align="center"><img src="assets/screenshots/择时信号矩阵.png" alt="择时信号矩阵" width="90%"></p>
</details>

<details>
<summary><b>AI 评估</b> — 多模型串行评估，评分与五维报告</summary>
<p align="center"><img src="assets/screenshots/评估历史.png" alt="AI评估" width="90%"></p>
</details>

<details>
<summary><b>平台能力</b> — 核心功能一览与版本信息（v7.22.0）</summary>
<p align="center"><img src="assets/screenshots/系统配置.png" alt="平台能力" width="90%"></p>
</details>

---

## 快速开始

### Docker（推荐）

```bash
# 固定版本（推荐，便于回滚）
docker pull ghcr.io/bangbang8000-cell/quant-calendar:7.39.0
docker run -d --name quant-calendar -p 8000:8000 \
  -v "$PWD/data:/app/data" -v "$PWD/.env:/app/.env:ro" \
  ghcr.io/bangbang8000-cell/quant-calendar:7.39.0

# 跟随最新发行版
docker pull ghcr.io/bangbang8000-cell/quant-calendar:latest
```

> 镜像只对**关键版本**（`x.y.0`）在推送 tag 时自动构建，多架构推送至 GHCR；当前可用 `7.39.0`、`7.39`、`v7.39.0`、`latest`。小版本（如 `7.39.1`）仅打 tag，需要镜像时可在 Actions 手动触发 `Docker Build & Publish`（mode=build）。

### 源码安装

```bash
git clone https://github.com/bangbang8000-cell/quant-calendar.git
cd quant-calendar

# 依赖（只读部署可用 --target 装到工作区）
pip install -r requirements.lock

cp .env.example .env                       # 填 TUSHARE_TOKEN 等
python -m uvicorn backend.main_new:app --host 0.0.0.0 --port 8000
# 打开 http://127.0.0.1:8000
```

前端 `frontend/dist` 已入库，**部署不需要 Node**；修改前端后执行 `cd frontend && npx vite build`。

### 必配项

| 变量 | 用途 | 说明 |
|---|---|---|
| `TUSHARE_TOKEN` | 主数据源 | 必须真实值，否则行情/日线大面积降级 |
| `SXSC_TUSHARE_TOKEN` | 首选数据源 | 可选，缺失自动走 tushare |
| `FUYAO_API_KEY` | 同花顺数据平台 | **只从环境变量读取，不落配置文件**；缺失则周边能力自动回退 |
| `IWENCAI_API_KEY` | 涨停原因补充 | 可选（v6.8 起 Fuyao 优先、问财降级为补充） |
| `SECRET_REVEAL_PASSWORD` | 密钥查看 | 系统页查看完整 Key 时使用 |

首次登录请立即改密（弱口令会触发告警）。

---

## 架构

```mermaid
flowchart LR
  subgraph 数据层
    A1[sxsc_tushare] --> M[DataSourceManager<br/>四源热备]
    A2[tushare] --> M
    A3[akshare] --> M
    A4[Fuyao] --> M
    D[(DuckDB 面板<br/>v_daily / qfq / hfq)]
  end
  subgraph 服务层
    M --> T{T1/T2/T3 分层}
    T -->|T1 核心| C[日历/K线/策略/回测<br/>形态引擎·信号框架]
    T -->|T2 周边| P[三池/龙虎榜/热榜/异动/竞价]
    T -->|T3 加速| E[概念图谱/因子面板]
    D --> R[研究看板/回测实验室]
  end
  subgraph 前端
    UI[Vue 3 SPA<br/>dist 入库, 部署免 Node]
  end
  C --> UI
  P --> UI
  R --> UI
```

**数据分层是硬约束（不是建议）**：

- **T1 核心**（日历 / 日线与分钟线 / 策略 / 回测 / 每日指标）：**Fuyao 被显式禁止**，`T1_FORBIDDEN={'fuyao'}` 在路由处过滤，任何调用都不会把 Fuyao 排进 T1 链路。
- **T2 周边**（三池 / 龙虎榜 / 竞价 / 热榜 / 异动 / 新闻 / 概念 / 财务）：Fuyao 优先，本地源补齐，逐字段 `field_source` 溯源。
- **T3 加速**（概念图谱 / 因子面板）：只做加速，**永不是唯一路径**，不可用时回落逐票。

---

## 口径纪律

这是本项目刻意"不好看但诚实"的地方：

- **禁称词表**：`指数贡献 / 全市场晋级率 / 盘口成交 / 精确复权 / 买入信号 / 推荐买入 / 必涨` 一律拦截，导出物被守护拦下即失败（连"引用禁称解释禁称"都不允许）。
- **四要素尾注**：数据时间 / 来源 endpoint / 计算口径 / 非投资建议，缺一即不合格。
- **缺数不填 0**：字段缺失返回 `null` 并给出统计口径；空列表可能代表上游降级，会显式标注。
- **分位口径**：财务分位标注为「入参股票池样本内分位」，**不是全市场分位**。
- **回测不调参**：样本内外使用同一套参数，样本外衰减如实展示（v7.3 实测动量策略样本内 +0.19% → 样本外 −23.0%）。

---

## 质量与验证

| 门禁 | 内容 |
|---|---|
| 单元/集成测试 | `pytest -m "not e2e"` → 全绿为发版门槛；**具体用例数以 CI `gate:unit` 实测为准**（v7.42 起不再在文档硬编码） |
| 代码风格 | `ruff check`（新增文件 0 告警） |
| 结构门禁 | 单文件 ≤700 行、前端源码体积预算、静默异常分级 |
| 前端门禁 | 一致性 / 令牌无硬编码 / 未定义类 / 组件对拍快照 |
| 防未来函数 | `/api/research/pit-audit` 五项检查：库新鲜度 / 因子滞后 / 未来字段 / 入参日期 / 导出尾注 |
| 零源演练 | `scripts/drill_zero_fuyao.py`（关掉全部 Fuyao 能力域后逐端点验证：核心可用 + 周边诚实降级） |

```bash
# 常用命令
pytest -m "not e2e" -q          # 全量
ruff check backend/ frontend/   # 风格
python3 scripts/drill_zero_fuyao.py --base http://127.0.0.1:8000 --token <jwt>
```

---

## API 速览

| 端点 | 说明 |
|---|---|
| `GET /api/health` · `GET /metrics` | 健康检查 / Prometheus 指标 |
| `GET /api/market/kline/{ts_code}` | 日线/分钟线（T1，永不走 Fuyao） |
| `GET /api/shortterm/pools` · `/lhb` | 三池 / 龙虎榜（含 `meta.source` / `include_st` 口径） |
| `GET /api/shortterm/auction` · `/hot-list` · `/anomaly` | 竞价聚合 / 热榜 / 异动解读 |
| `GET /api/events/flash` | 市场快讯（标题 + 摘要 + 原文跳转） |
| `GET /api/research/industry-strength` | 行业强度矩阵（缓存优先，`?refresh=1` 刷新） |
| `GET /api/research/industry-export` | 单文件离线 HTML 报告 |
| `GET /api/research/sentiment-pulse` · `/lhb-topology` · `/attention-resonance` | 情绪脉冲 / 资金拓扑 / 热榜共振 |
| `GET /api/research/fin-quality` · `/pit-audit` · `/backtest-lab` | 财务分位 / 审计 / 回测 |
| `GET /api/market/patterns/{ts_code}` · `/catalog` · `/batch` | K 线经典形态（TA-Lib 61 种，`set=core\|all`，带三级上下文 `ctx_level`） |
| `GET /api/market/frames/{ts_code}` | 信号框架（`dow`/`atr`/`td`/`ichimoku`/`gap`，`?frameworks=` 选择） |
| `GET /api/market/strength/rs` · `/turn/{ts_code}` | RS 相对强度（价格比 / 横截面百分位）· 趋势拐点与参数敏感性 |
| `GET /api/market/research/{ts_code}` | 研究模式（波浪 / 威科夫 / 筹码 / VSA，默认关、不进选股） |
| `GET /api/dwh/status` · `POST /api/dwh/refresh` | DuckDB 面板状态 / 刷新（admin） |

完整 OpenAPI 在 `/docs`（可由配置关闭）。

---

## 仓库结构

```
quant-calendar/
├── README.md                  ← 本文件（概览 + 最近版本）
├── DEPLOYMENT.md              ← 部署手册
├── docs/
│   ├── CHANGELOG.md           ← 完整版本历史
│   ├── wiki/                  ← 项目 Wiki（Markdown，随仓库分发）
│   ├── ACCEPTANCE-v*.md       ← 各版本验收记录（含线上实测数据）
│   └── PRD-* / DEV*-PLAN-* / TEST-PLAN-* / EVAL-*
├── backend/                   ← FastAPI（Python 3.10+）
│   ├── main_new.py            ← 入口 + APP_VERSION 单一来源
│   ├── data_sources/          ← 四源管理（含 _fuyao 客户端）
│   ├── data_tier.py           ← T1/T2/T3 分层与仲裁
│   ├── dwh/                   ← DuckDB 面板（adapter 是唯一允许 import vendor 处）
│   ├── shortterm/             ← 短线复盘（三池/天梯/龙虎榜/情绪）
│   ├── patterns/            ← 形态引擎（catalog 单一事实源 / engine / context 三级过滤 / service 缓存）
│   ├── frames/              ← 信号框架（道氏·波动带·九转·Ichimoku·缺口·MTF·缠论·谐波·SMC·波浪·威科夫·筹码·VSA）
│   ├── strength/            ← RS 相对强度 / 自研趋势拐点
│   ├── screen/              ← 选股向形态（VCP 波动收缩）
│   ├── periods.py           ← 日线→周/月/季/年聚合（形态与框架共用）
│   ├── research 相关模块       ← 行业强度 / 导出 / 脉冲 / 拓扑 / 共振 / 财务 / 审计 / 回测
│   └── api/v1/                ← REST 路由
├── libs/marketdb/             ← vendor 官方 marketdb（附 VENDOR.md，含许可冲突记录）
├── frontend/                  ← Vue 3 SPA（Vite 构建，dist 入库）
│   └── js/pattern-marks.js    ← K 线形态标注层（箭头+缩写 / 同根合并 / 右上角胶囊面板）
├── scripts/                   ← 版本 bump / 演练 / Docker 清理等
├── tests/                     ← pytest 用例（数量以 CI gate:unit 实测为准）
└── data/                      ← 本地数据（.gitignore，含 dwh/ 面板与备份）
```

---

## 文档导航

| 想了解 | 去哪里 |
|---|---|
| **接手开发新功能（先读这个）** | **[docs/DEV-HANDOVER.md](docs/DEV-HANDOVER.md)** — 环境/分层/新增功能域 13 步/13 道门禁/9 个坑 |
| 安装、部署、备份、故障排查 | [DEPLOYMENT.md](DEPLOYMENT.md) · [Wiki: 运维与发布](docs/wiki/09-运维与发布.md) |
| 数据源怎么选、Fuyao 能做什么不能做什么 | [Wiki: 数据源与数据治理](docs/wiki/03-数据源与数据治理.md) |
| 短线复盘各指标怎么算 | [Wiki: 短线复盘](docs/wiki/04-短线复盘.md) |
| DuckDB 面板怎么建、怎么增量、怎么备份 | [Wiki: 数据底座](docs/wiki/06-数据底座DWH.md) |
| 回测为什么"不好看"、怎么验证没偷看未来 | [Wiki: 回测与审计](docs/wiki/07-回测与审计.md) |
| 页面/接口为什么快或慢、缓存怎么设计 | [Wiki: 性能与缓存](docs/wiki/11-性能与缓存.md) |
| GitHub Actions 红了怎么查、门禁有哪些 | [Wiki: CI 与门禁](docs/wiki/12-CI与门禁.md) |
| 完整版本历史 | [docs/CHANGELOG.md](docs/CHANGELOG.md) |
| 每个版本怎么验收的（含实测数据） | [docs/ACCEPTANCE-v7.39.md](docs/ACCEPTANCE-v7.39.md) 等 |
| UI 间距优化测试报告（R7） | [docs/TEST-REPORT-v7.38-UI-R7.md](docs/TEST-REPORT-v7.38-UI-R7.md) |

---

## 最近版本

| 版本 | 日期 | 摘要 |
|------|------|------|
| **v7.59.0** | 2026-12 | **当前开发版本** — 全站菜单加载速度优化（见 docs/PRD-v7.59-全站菜单加载速度优化.md） |
| **v7.58.2** | 2026-12 | WS 4401 握手鉴权修复（见 docs/PRD-v7.58.2-WS4401握手鉴权修复.md） |
| **v7.58.1** | 2026-12 | 重点跟踪行文字重叠修复 + 布局防再发守卫（见 docs/PRD-v7.58.1-重点跟踪行文字重叠修复.md） |
| **v7.58.0** | 2026-12 | 实时报价持久显示与全站行情接入（见 docs/PRD-v7.58-行情持久显示与全站实时接入.md） |
| **v7.57.5** | 2026-12 | v7.57.4 的发布阻断修复：补 `app-logic.js` 的 `degradedNotice` 解构（此前 createAppLogic ReferenceError 致整页白屏），按 `package-lock` 用 npm ci 重装 EP 2.14.5 并重建 dist（index-Ccz98XJY.js，两次构建哈希一致）。M-01 移动布局 5 项全绿、零 pageerror；剩余 8 项数据/手势失败属 `continue-on-error` 非阻塞。本地已 bump；未打 tag / 未部署。详见 `docs/RELEASE-PLAN-v7.57.md` §12 |
| **v7.57.4** | 2026-12 | 集中清理版：修完 CI 全量 5642 用例暴露的 17 项失败（前端令牌/五语/空态/体积 10 项、后端日志/静默异常 2 项、QA 语义/隔离/环境 5 项），A04 指纹按授权重建 4 组件，dist 重建。主理人合并复核 46 文件 471 passed；五维 100.0 PASS。本地已 bump；未打 tag / 未部署 / 未改密 / 未补数。详见 `docs/RELEASE-PLAN-v7.57.md` §11 |
| **v7.57.3** | 2026-12 | v7.57.2 的补丁：消除 SAST B113 误报（`realtime_quotes.py` 的 timeout 三元表达式先赋给 `req_timeout` 再传入，语义不变，SAST 基线未改）。CI run 50742834347 实证。本地已 bump；未打 tag / 未部署 / 未改密 / 未补数。详见 `docs/RELEASE-PLAN-v7.57.md` §10 |
| **v7.57.2** | 2026-12 | v7.57.1 的补丁：拆开 `portfolio.py` 五处 E702 分号连写（CI run 50740066778 硬失败实证），等价元组写法保持语义并把文件压回 699 行过五维 E1 门禁。ruff backend/ 0 error、五维 100.0 PASS、28 文件 289 passed。本地已 bump；未打 tag / 未部署 / 未改密 / 未补数。详见 `docs/RELEASE-PLAN-v7.57.md` §9 |
| **v7.57.1** | 2026-12 | v7.57.0 的补丁：撤回未固化的 `pytest-rerunfailures` 声明，修 CI `gate-lock-drift.sh` 包名漂移（v7.57.0 CI run 50737412633 实证）；保留 flaky-report 降级路径。本地已 bump；未打 tag / 未部署 / 未改密 / 未补数。详见 `docs/RELEASE-PLAN-v7.57.md` §8 |
| **v7.57.0** | 2026-12 | 存量打磨与体验深化（一次发版覆盖规划 v7.50–v7.57）：33 条 FR 全部落定（9 条带降级/待授权标注）、终局 28 文件回归 289 passed、模板编译 checked=9 failed=0、首屏 1,399,973 B / 107 文件（余量 27 B）。本地已 bump；未打 tag / 未触发 CI / 未发镜像 / 未部署 / 未改密 / 未补数。见 `docs/PRD-7.50-7.57-存量打磨与体验深化.md` §12 与 `docs/DEV&TEST-PLAN-7.50-7.57-存量打磨与体验深化.md` §14 |
| **v7.49.0** | 2026-12 | 存量打磨收官（一次发版覆盖 7.42–7.49 规划）：**口径归零**：README/AGENTS 版本统一 7.40.1→后续、测试数三处矛盾统一为「CI gate:unit 实测为准」、首屏预算真值 1,400,000B（删过时 1.70MB）；**首启零 ERROR**：AI 配置/评估历史/指数缓存三处缺失不再打 ERROR（JSON 损坏仍报）；**安全**：GitLab 口令外置到 gitignore 专用文件、源码无明文（不改密）；**质量门禁**：新增顶层导入越界门禁（防 v7.40 frames 事故）、反 self-mock 守卫、门禁有效性审计；**离线可判定测试**：VCP 样本内外一致性、季/年线聚合口径、首启/口径/口令/导入/视觉/体验/AI/运维共 47 条新用例全绿；**运维文档**：PERF-BASELINE / GATE-AUDIT / SLO / DORA / RUNBOOK。按授权书面降级：全市场灌数/预计算/SMC 人工一致性/九转对拍、分包、e2e 实跑、回滚演练（不造假数据）。弱口令沿用既有告警（大师决定不动）。见 `docs/PRD-7.42-7.49-存量打磨与体验演进.md` / `docs/DEV&TEST-PLAN-7.42-7.49-存量打磨与体验演进.md` §15 |
| **v7.40.1** | 2026-12 | 7.40.X 迭代（见 docs/PRD-7.40.X.md） |
| **v7.40.1** | 2026-12 | 修「K 线形态标注不显示」：v7.40.0 的标注层零件齐全但**没有任何调用方触发取数**，后端算好 38 个事件、前端 events 恒为空，`if (_marks.length)` 直接跳过，图上永远无标注，面板也只在有数据时才建。现收敛为 `pattern-marks.mount()`（建面板 → 取数 → 按 `series.id=qcPatternMarks` 注入），由 `renderKlineChart` 在每次 `setOption` 之后调用（notMerge 会清旧 series，必须重挂），`detail.js` 传 `tsCode`。补 2 条测试锁住链路（已验证移除调用即变红）；含请求缓存与 limit 对齐 K 线根数 |
| **v7.40.0** | 2026-12 | K 线形态与信号框架（R1-R5）：TA-Lib 61 形态引擎 + 三级上下文过滤（位置 ±1.5ATR / 趋势 MA20>MA120+斜率 / 量能 1.5×均量）+ 预计算缓存 + 主图标注（▲▼+2 字缩写、极值外扩、同根合并、实心=三级全过、右上角胶囊面板）；道氏 HH/HL、ATR-Keltner-Donchian-ADX、神奇九转 Setup9/Countdown13、Ichimoku（位移+26 越界不渲染）、缺口四分类与回补统计、MTF 共振；RS 价格比+横截面百分位、自研趋势拐点；缠论（分型→笔→中枢）、谐波、SMC（OB/FVG/BOS-CHoCH）、VCP 筛选；波浪/威科夫/筹码/VSA 研究模式（默认关、不进选股）。新增 76 条测试 + 4 个门禁（未来函数/口径对拍/文案/视觉），流水线 435 全绿。未完成项如实标注：全市场灌数、预计算脚本、VCP 样本外回测、SMC 人工一致性、九转对拍（[PRD](docs/PRD-7.40-7.44-形态与信号框架中长期迭代.md) / [评估](docs/EVAL-7.40-K线形态与理论框架集成评估.md)） |
| **v7.39.0** | 2026-12 | 界面与功能 13 项：akshare 指数接口兼容、AI 校验明细、美林预测段、择时矩阵/日期列表缓存、行情卡 6+4 重排与空值修复、四卡/字号/主题色/热度卡/连板色/计数 chip 统一。当时 5337 用例通过（历史值，当前数以 CI `gate:unit` 实测为准），镜像 `ghcr.io/bangbang8000-cell/quant-calendar:7.39.0`（[验收记录](docs/ACCEPTANCE-v7.39.md)） |
| **v7.38** | 2026-12 | 全站间距与留白规范化（表格、复盘卡、矩阵 chips），美林时钟四卡与详情弹框重排 |
| **v7.33.0** | 2026-12 | 回测口径统一（卖出后满仓修复、费用/滑点归一、共用绩效引擎），雷达新增「近12个月效能」 |
| **v7.31.0** | 2026-12 | 可信度重建（11 项口径修复）、7 个契约组件与双轨主题、DSR/PBO 审计 |
| **v7.26.0** | 2026-11 | 多策略对比、研究域骨架与样式门禁、回测三入口收敛 |
| **v7.19.0** | 2026-11 | 按域懒加载 + 骨架屏、建仓模块、美林时钟四象限、错误分级 |
| **v7.14.0** | 2026-11 | 研究模块十项改进（研究窗口、因子 IC、回测下拉、历史导航等） |
| **v7.3.0** | 2026-11 | 财务质量分位、防未来函数审计五项、回测实验室（lag=1 + 双边成本） |
| **v7.0.0** | 2026-11 | DuckDB 数据底座（1036 万行）、概念图谱、DWH 接口 |

更早版本见 [docs/CHANGELOG.md](docs/CHANGELOG.md)。

---

## 后续方向

- 组件与体积治理：继续拆分详情弹窗等大模块（`v7.40-T1` 已登记）
- 数据源与缓存可观测性：缓存命中率、降级链路在页面上可见
- 部署运维：容器一键升级/回滚与健康检查演练

> 具体排期与验收口径以 `docs/` 下的 PRD 与开发计划为准。

---

## 免责声明

本工具仅用于数据分析和研究参考，**不构成任何投资建议**。所有选股结果、评分、回测与 AI 结论均基于历史数据的统计分析，不代表对未来收益的预测或保证。历史回测不代表未来表现。股市有风险，投资需谨慎，使用者应独立判断并自行承担投资风险。

---

## 贡献

欢迎 Issue / PR。请先读 [DEPLOYMENT.md](DEPLOYMENT.md) 与 [docs/wiki/08-开发与测试.md](docs/wiki/08-开发与测试.md)（含 TDD 节奏与门禁清单）。PR 要求：

- 不包含任何硬编码密钥（含测试夹具）
- 新增能力带测试，全量 `pytest -m "not e2e"` 必须 0 failed
- 涉及口径的文案必须过 `disclosure_terms` 守护

---

## 许可

MIT License — 详见 [LICENSE](LICENSE)。
`libs/marketdb/` 为第三方 vendor 代码，其许可与升级流程见 [libs/marketdb/VENDOR.md](libs/marketdb/VENDOR.md)。

---

## Star History

<a href="https://star-history.com/#bangbang8000-cell/quant-calendar&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=bangbang8000-cell/quant-calendar&type=Date&theme=dark" />
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=bangbang8000-cell/quant-calendar&type=Date" />
    <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=bangbang8000-cell/quant-calendar&type=Date" />
  </picture>
</a>

---

<p align="center">
  <sub>数据可以不好看，但必须是真的 · Made for A-share quantitative investors</sub>
</p>
