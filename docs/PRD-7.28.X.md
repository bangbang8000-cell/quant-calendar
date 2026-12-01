# PRD v7.28.0：日历容器化与核心策略可信度

> 文档版本：1.0 ｜ 日期：2026-12-01 ｜ 状态：待评审
> 上游依据：《QuantCalendar 核心定位重评估报告（v4 定稿）》
> 版本主题：**把日历从"写死四个策略"改造为"策略无关容器"，并让四个基础策略的口径可解释、可追溯；本版本不接入任何新策略。**

---

## 1. 背景与目标

### 1.1 背景

产品核心是「四大策略 + N 个小策略」的选股池在日历中持续展示。当前实现把日历写死为恰好 4 个策略，导致：

1. 新增策略必须改 4 处代码（后端配置、overlay 映射、共识分母、前端名称表）；
2. 历史池与当日池来自两套链路，规模断崖（50 → 8/16/20）；
3. 核心数据存在约 3 个月空窗；
4. 四个基础策略中多个口径与名称不符，池不可自证。

### 1.2 本期目标

| 目标 | 说明 |
|---|---|
| G1 容器化 | 日历策略列表由注册表驱动，新增策略"配置即生效"，本期仍只启用 4 个 |
| G2 一致性 | 同一天只有一种口径；历史/当日来源、引擎版本、ST 口径可见 |
| G3 连续性 | 交易日缺口可检测、可提示、可修复 |
| G4 可信度 | 四策略口径修复 + 口径卡（universe/topN/因子/调仓/数据截止/版本） |
| G5 体验 | 日历/股票池核心页可用性；二级菜单 3 处微调 |

### 1.3 非目标（本期不做）

| 项 | 说明 |
|---|---|
| 接入新策略 N | 7.28 固定 4 个策略；容器预留能力，不启用 |
| 择时策略算法优化 | 7.29 专项（8 个择时策略评估与优化，参考 DSA） |
| 择时信号图层 | 仅预留接口，不实现 |
| 一级菜单调整 | 一级 7 项完全不动 |
| 全站视觉重构 | 仅核心页（日历/股票池/策略卡）打磨 |
| 策略研究页面重构 | 仅菜单合并，不改页面功能 |

---

## 2. 角色与用户故事

| 角色 | 用户故事 |
|---|---|
| 研究员 R | 作为研究员，我希望新增/下线策略只改配置不改代码，以便快速把成熟策略放进日历 |
| 决策者 D | 作为决策者，我希望打开日历就知道今天四个池各自多大、谁新进谁退出、四家共识是谁 |
| 决策者 D | 作为决策者，我希望知道这条池数据是哪天、哪个引擎版本、是否剔除 ST 生成的 |
| 运营 O | 作为运营，我希望日历缺口能被自动发现并提示，而不是靠用户翻到空白页 |
| 运营 O | 作为运营，我希望共识分母随"当日有效策略"变化，而不是永远除以 4 |
| 访客 G | 作为访客，我希望默认打开日历就能看到池，而不是先看配置页 |

---

## 3. 核心概念与数据契约

### 3.1 策略注册表条目（CalendarStrategy）

```json
{
  "id": "multi_factor",
  "aliases": ["multifactor"],
  "name": "多因子选股",
  "short_name": "多因子",
  "type": "pool",
  "status": "active",
  "calendar": {
    "visible": true,
    "order": 10,
    "color_token": "gold",
    "group": "core"
  },
  "pool": {
    "universe": "all",
    "top_n": 20,
    "rebalance": "daily",
    "factors": ["momentum", "quality", "value", "growth", "turnover"]
  },
  "source": {
    "engine": "strategy_sdk",
    "engine_version": "7.28.0",
    "provenance": "engine",
    "st_filtered": true,
    "as_of": "2026-12-01"
  }
}
```

**约束**：
- `id` 使用 SDK 规范 ID；`aliases` 兼容旧 ID（`multifactor`、`money_flow`）。
- `type ∈ {pool, signal}`；本期只实现 `pool`，`signal` 仅占位。
- `status ∈ {research, observing, active, retired}`；只有 `active` 进日历。
- `calendar.visible` 与治理状态 `show_in_calendar` 双向一致（治理状态为运行时开关）。

### 3.2 日历视图 payload 增量

在现有 day/week/month/year 响应上新增：

```json
{
  "provenance": {
    "multi_factor": {
      "provenance": "engine",
      "engine_version": "7.28.0",
      "st_filtered": true,
      "params_hash": "ab12cd",
      "as_of": "2026-12-01"
    }
  },
  "pool_size": 8,
  "in_pool_count": 8,
  "out_pool_count": 0,
  "consensus": {
    "denominator": 4,
    "active_strategies": ["multi_factor", "...", "..."],
    "inherited": ["capital_flow"],
    "missing": []
  },
  "data_gaps": [
    {"from": "2026-07-17", "to": "2026-10-12", "reason": "no_source_data"}
  ]
}
```

**语义修正**：
- `pool_size/in_pool_count` 只统计当日在池股票；`out_pool_count` 单独统计已出池，**不得混入 pool_size**。
- `consensus.denominator` = 当日 `active` 且非 `missing` 的策略数（不再固定 4）。
- `inherited` 中的策略不参与"今日共识"计算，但保留展示并标注"沿用上一交易日"。

### 3.3 口径卡（StrategyCard）

```json
{
  "id": "index_enhance",
  "universe": "全市场 5534 只",
  "top_n": 20,
  "rebalance": "每日收盘生成，次日 09:30 开盘成交",
  "factors": ["区间收益率动量", "估值(PE)"],
  "benchmark": "沪深300",
  "data_cutoff": "2026-11-28",
  "engine_version": "7.28.0",
  "known_limits": ["行业中性化按申万一级"],
  "invalidation": ["基准数据缺失时不出超额结论"],
  "updated_at": "2026-12-01 20:05"
}
```

---

## 4. 功能需求

### 4.1 A 组：日历容器化

| ID | 需求 | 优先级 | 验收标准 |
|---|---|---|---|
| FR-7.28-A1 | 新增统一策略注册表模块，合并 SDK 注册表、治理状态、变体定义，输出 `CalendarStrategy[]` | P0 | `GET /api/calendar/strategies` 返回注册表结构；4 个策略字段完整 |
| FR-7.28-A2 | `data_parser` 不再硬编码 `STRATEGY_CONFIG`，改由注册表构建解析配置 | P0 | 代码中不存在 4 项硬编码；单元测试注入第 5 个策略时可被解析 |
| FR-7.28-A3 | overlay 文件名解析改为注册表驱动（含别名），不再写死 4 个 stem | P0 | 新增任意 `{name}持仓.csv` 可被映射；未知 stem 记录 warning 而非静默忽略 |
| FR-7.28-A4 | 共识分母改为动态：`active` 且当日有数据的策略数 | P0 | 某策略缺失时分母递减；`inherited` 不计入今日共识 |
| FR-7.28-A5 | 前端策略标签/名称/颜色由 `/api/calendar/strategies` 驱动 | P0 | 删除 `calendar-page.js` 写死的 4 名称表；标签数量随接口变化 |
| FR-7.28-A6 | 标签超限处理：>6 个时折叠为「更多策略」，不隐藏核心 4 个 | P1 | 注入 7 个策略时出现「更多策略」，核心 4 个始终可见 |
| FR-7.28-A7 | 注册表支持 `status` 生命周期字段（research/observing/active/retired） | P1 | 非 active 策略不出现在日历；retired 历史可查 |
| FR-7.28-A8 | 预留 `type=signal` 分支（仅数据结构与接口占位） | P2 | 返回 400/忽略并记录，不影响 pool 渲染 |

### 4.2 B 组：核心数据一致性与连续性

| ID | 需求 | 优先级 | 验收标准 |
|---|---|---|---|
| FR-7.28-B1 | 每日池数据写入 provenance：来源（engine/external）、引擎版本、ST 口径、参数哈希、数据截止日 | P0 | 日视图/详情均可见；同日期只有一条 provenance |
| FR-7.28-B2 | 历史（qresult）与当日（engine）来源在 UI 明示；未确认同源时禁止混算共识 | P0 | 历史日显示「外部源历史」标签；跨源日期不计算"共识变化" |
| FR-7.28-B3 | 交易日缺口检测：对比交易日历，输出 `data_gaps` | P0 | 缺失区间出现在响应与页面提示；无缺口时为空数组 |
| FR-7.28-B4 | 缺口处理策略：可配置"提示/前向填充/回填"；默认提示，不伪造日期 | P0 | 默认不生成伪造日期；填充需显式开关并带 `backfilled` 标记 |
| FR-7.28-B5 | 日视图 `total/pool_size` 语义修正：在池与已出池分开 | P0 | 在池 8 只时 `pool_size=8`，不因已出池变 12 |
| FR-7.28-B6 | 每个日期记录生成元信息（引擎版本/参数哈希/生成时间） | P1 | 详情页可查；同日多次生成保留最后一次与时间 |
| FR-7.28-B7 | ST 文件选择结果显式化，回退非 ST 时告警 | P1 | 页面显示「已剔除 ST / 未剔除（回退）」 |
| FR-7.28-B8 | 数据缺口与来源异常统一进入通知铃铛，不在页面顶部加横幅 | P1 | 满足现有"提示入铃铛"约束；页面仅保留轻量状态条 |

### 4.3 C 组：四策略口径修复

| ID | 需求 | 优先级 | 验收标准 |
|---|---|---|---|
| FR-7.28-C1 | 多因子：生产 `universe=all`；若 `top_n > 有效样本`，自动收敛并提示 | P0 | 当日池 ≥20；治理状态异常被自动纠正或阻断并告警 |
| FR-7.28-C2 | 指数增强：动量改为区间收益率（或复合动量）；真正使用 benchmark；跟踪误差按实际计算 | P0 | 因子字段与口径卡一致；超额/跟踪误差有值且可复现 |
| FR-7.28-C3 | 行业轮动：接入真实行业分类（申万/同花顺）；行业动量改为行业指数/成分收益 | P0 | 行业数 ≥20；不再按代码前缀分 4 类 |
| FR-7.28-C4 | 资金流：净流入按成交额或流通市值归一 | P0 | 大小盘分布不再单边；口径卡写明归一方式 |
| FR-7.28-C5 | 参数—行为一致性：研究端未使用的参数（rebalance/timing/stop）要么实现、要么从 Schema 移除 | P1 | 任一参数在 UI 可调即必须影响结果；否则标记"仅实盘模板" |
| FR-7.28-C6 | 策略版本号随口径变更递增，并写入 provenance | P1 | 7.28 四策略版本号 ≠ 7.27 |
| FR-7.28-C7 | 修复前后对照：保留 7.27 最后一版池，供一版对照 | P1 | 可查询"口径变更前/后"两份池 |

### 4.4 D 组：口径卡与解释

| ID | 需求 | 优先级 | 验收标准 |
|---|---|---|---|
| FR-7.28-D1 | 每个策略生成口径卡（§3.3 字段） | P0 | 4 个策略全部有卡；字段缺失显示"未配置" |
| FR-7.28-D2 | 日历池标题、股票池页可打开口径卡 | P0 | ≤1 次点击可达 |
| FR-7.28-D3 | 新入/出池给出原因：新入选/跌出排名/数据缺失 | P1 | 每条新入/出池有 reason 枚举 |
| FR-7.28-D4 | 页脚展示数据截止日与生成时间 | P1 | 任一视图可见 |

### 4.5 E 组：二级菜单微调（一级不动）

| ID | 需求 | 优先级 | 验收标准 |
|---|---|---|---|
| FR-7.28-E1 | 「策略共识榜」从「策略概览」移至「量化日历」 | P0 | 一级不变；量化日历变为 3 项 |
| FR-7.28-E2 | 「回测记录」+「研究历史」合并为「研究记录」 | P0 | 策略研究 8→7；「更多 ▾」消失 |
| FR-7.28-E3 | 旧深链兼容：`#/strategies/consensus` → `#/calendar/consensus`；旧研究历史路由 → 研究记录 | P0 | 全量旧 hash 回归 404 = 0 |
| FR-7.28-E4 | 权限键随域迁移，访客/角色权限不丢失 | P0 | 迁移后各角色可见项与迁移前一致（共识榜除外） |
| FR-7.28-E5 | 默认落地页切换为「量化日历/日历视图」（可配置开关） | P1 | 新会话默认进入日历；开关可回退 |

### 4.6 F 组：核心页可用性

| ID | 需求 | 优先级 | 验收标准 |
|---|---|---|---|
| FR-7.28-F1 | 日历日视图：四池并列、池规模、新入/出池、继承/补齐/缺失状态一致 | P0 | 3 秒内可回答"池多大/谁进出/共识是谁" |
| FR-7.28-F2 | 股票池页：策略来源标签、筛选、个股池史 | P0 | 个股可看到在哪些策略、连续在池天数 |
| FR-7.28-F3 | 数据缺口提示：日期维度可见，点击定位缺失区间 | P0 | 缺口日不显示"新入池 0"误导信息 |
| FR-7.28-F4 | 加载/空/错三态统一 | P1 | 三态均有明确文案与操作 |

---

## 5. API 变更

| 接口 | 变更 | 兼容策略 |
|---|---|---|
| `GET /api/calendar/strategies` | 返回完整 `CalendarStrategy`（保留 `id/name`） | 新增字段，旧字段不变 |
| `GET /api/calendar/{date}` | 新增 `provenance/pool_size/consensus/data_gaps` | 新增字段，旧字段不变 |
| `GET /api/view/{type}/{date}` | 同上增量；`status` 过滤语义不变 | 新增字段 |
| `GET /api/calendar/{date}/compare` | 基于注册表动态策略，不写死 4 | 响应结构兼容 |
| `GET /api/calendar/{date}/consensus` | 分母动态；新增 `inherited/missing` | 旧字段保留 |
| `PUT /api/strategies/governance` | 支持变体/新策略（不再只保留 16 个内置） | 旧 payload 兼容 |

---

## 6. 数据与迁移

### 6.1 配置迁移

| 项 | 动作 |
|---|---|
| 策略注册表 | 新增 `data/strategy_registry.json` 或等价定义；内置 4 个默认写入 |
| 治理状态 | `strategy_governance.json` 增加 `schema_version`；`multi_factor.universe` 从 `default` 纠正为 `all` |
| 别名 | `multifactor→multi_factor`、`money_flow→capital_flow`、`industry_rotation→sector_rotation` |
| 展示名 | 统一为「多因子选股/行业轮动/指数增强/资金流选股」；短名用于标签 |

### 6.2 数据迁移

| 项 | 动作 |
|---|---|
| 历史 qresult | 保留，标注 `provenance=external`；不参与"共识变化"计算 |
| 当日 holdings | 写入 `provenance=engine` 与版本 |
| 缺口 | 生成 `data_gaps`；是否回填由开关控制，回填数据必须带 `backfilled=true` |
| 旧池对照 | 保存 7.27 最后一份池快照，供 FR-7.28-C7 对照 |

### 6.3 菜单迁移

- `NEW_NAV` 调整 3 项成员归属（共识榜、研究记录合并）。
- 更新 `MEMBER_LABELS`、i18n 文案。
- 更新解析 `NEW_NAV` 的测试锚点。

---

## 7. 非功能需求

| 项 | 要求 |
|---|---|
| 兼容性 | Ubuntu 生产环境；Windows 开发环境；路径大小写/编码兼容 |
| 性能 | `/api/view/day` P95 ≤ 400ms（缓存命中）；页面首屏 ≤ 2s |
| 稳定性 | 注册表读取失败时回退到内置 4 策略并告警，不得白屏 |
| 安全 | 注册表/治理写入仅管理员；访客只读 |
| 缓存 | 前端资源版本号更新；发布后清 Service Worker（沿用现有流程） |
| 可观测 | 新增指标：缺口天数、来源分布、共识分母、每策略池规模 |

---

## 8. 测试计划（概要）

| 层级 | 覆盖 |
|---|---|
| 单元 | 注册表构建、别名解析、overlay 映射、共识分母、provenance、缺口检测、pool_size 语义 |
| 集成 | `/api/calendar/strategies`、`/api/view/day`、`/consensus`、`/compare`；注入第 5 个策略的容器测试 |
| 回归 | 旧深链、权限矩阵、四策略包络（池规模/字段） |
| E2E | 日历标签动态渲染、菜单 3 处调整、默认落地页、缺口提示 |
| 视觉 | 日历/股票池日、周、月、年四视图；亮/暗；桌面/移动 |
| 门禁 | 禁止硬编码 4 的静态扫描（`STRATEGY_CONFIG`、`len(...)==4`、前端名称表） |

---

## 9. 验收指标

| 指标 | 目标 |
|---|---|
| 新增策略的代码改动 | 0 行（仅配置），集成测试证明 |
| 日历策略来源 | 100% 有 provenance |
| 缺口 | 100% 检测并提示；默认不伪造 |
| 共识分母 | 动态，等于当日有效策略数 |
| 四策略池 | 多因子 ≥20；其余在口径卡声明范围内 |
| 核心页问题 | 3 秒内可回答四个核心问题 |
| 菜单 | 一级 7 项不变；42→41；「更多」=0 |
| 旧深链 | 404 = 0 |

---

## 10. 发布与回滚

- 版本：`7.28.0`；GitLab 迭代流水线全绿后，GitHub `v7.28.0` 标签发布。
- 发布前：备份 `strategy_governance.json`、`qresult` 索引、`data/holdings`。
- 回滚：注册表开关切回 `legacy=4`；口径修复以策略版本号区分，可切回 7.27 参数集。
- 数据回滚：保留 7.27 池快照，可按日期恢复展示。

---

## 11. 风险

| 风险 | 影响 | 缓解 |
|---|---|---|
| 口径修复改变当日池 | 用户感知"策略变了" | 新旧对照一版 + 变更说明 + 版本号 |
| 历史回填改写日历 | 历史不可追溯 | 默认不回填；回填带标记 |
| 注册表驱动改动面大 | 回归风险 | 先做"注册表镜像 4 策略"再切换读路径 |
| 菜单迁移丢权限 | 角色可见性异常 | 权限键映射表 + 矩阵回归 |
| 择时策略误入日历 | 语义混乱 | 本期 `type=signal` 仅占位，不渲染 |

---

## 12. 交付物

| 交付 | 说明 |
|---|---|
| 策略注册表模块 + 数据文件 | A 组 |
| data_parser/views_aggregator 改造 | A/B 组 |
| 四策略口径修复 | C 组 |
| 口径卡与 provenance | B/D 组 |
| 前端日历/股票池适配 | E/F 组 |
| 菜单与深链迁移 | E 组 |
| 单元/集成/E2E/视觉用例 | §8 |
| 迁移脚本与回滚脚本 | §10 |

---

## 附录 A：现状 → 目标映射

| 现状 | 目标 |
|---|---|
| `data_parser.STRATEGY_CONFIG` 4 项硬编码 | 注册表驱动，4 项为默认数据 |
| `_overlay_sid` 只认 4 个 stem | 注册表 + 别名解析 |
| `len(STRATEGY_CONFIG)` 作共识分母 | 当日 active 有效策略数 |
| `calendar-page.js:299` 4 名称表 | 接口驱动 |
| 日视图 `total` 含出池 | `pool_size` 与 `out_pool_count` 分离 |
| 单一 holdings 矩阵 | 池型数据 + 预留信号型 |
| 无口径卡 | StrategyCard + provenance |

## 附录 B：关键文件

| 主题 | 文件 |
|---|---|
| 策略配置 | `backend/data_parser.py:21-42` |
| overlay 映射 | `backend/data_parser.py:115-130` |
| 共识计算 | `backend/data_parser.py:436-478` |
| 视图聚合 | `backend/views_aggregator.py:204-420` |
| 视图 API | `backend/api/v1/views.py:156-220` |
| 日历 API | `backend/api/v1/calendar.py:17-200` |
| 治理状态 | `backend/strategy_governance.py:41-98` |
| 前端日历 | `frontend/js/components/calendar-page.js:55-330` |
| 菜单真源 | `frontend/js/nav-merge-core.js:23-181` |
| 策略实现 | `backend/strategy_sdk/builtin/*.py` |
| 择时库 | `backend/timing/strategies.py`、`registry.py` |

---

## 附录 C：实施状态（v7.28.0）

| 组 | 状态 | 说明 |
|---|---|---|
| A 容器化 | 完成 | A1–A7 已完成；A8 `type=signal` 在 `/api/calendar/{date}` 显式 400 |
| B 一致性 | 完成 | provenance（engine/external、generated_at、ST 回退）、缺口检测/提示/铃铛、pool_size 语义 |
| C 口径 | 完成 | C1–C6 修复；C7 快照脚本 `scripts/snapshot_holdings.py` + `/api/calendar/{date}/snapshot` |
| D 口径卡 | 完成 | 口径卡 API + 日历/股票池入口抽屉；进出池 reason；页脚截止日 |
| E 菜单 | 完成 | 共识榜迁入日历、研究记录合并、旧深链 0 丢失、默认落地页开关 |
| F 核心页 | 完成 | 四池并列、来源/ST/版本标识、缺口日不显示"新入池 0"、口径卡入口 |
| E2E/视觉 | 人工核对 | 自动化 E2E/视觉基线由人工核对阶段执行（CI 不跑 e2e） |
| 发布 | 待执行 | MR → `master`、`v7.28.0` 标签、`deploy:manual` |
