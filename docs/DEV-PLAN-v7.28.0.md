# 开发计划 v7.28.0：日历容器化与核心策略可信度

> 依据：`PRD-v7.28.0-日历容器化与核心策略可信度.md`
> 分支：`feat/7.28-calendar-container`
> 交付方式：GitLab CI（feat 分支自动触发），正式发布走 `v7.28.0` 标签

---

## 1. 范围与原则

| 项 | 约定 |
|---|---|
| 本期交付 | A 容器化、B 一致性与连续性、C 四策略口径、D 口径卡、E 菜单 3 处微调、F 核心页可用性 |
| 本期不做 | 新策略 N 接入、择时算法优化、一级菜单调整、全站视觉重构 |
| 核心原则 | 先"注册表镜像 4 策略"跑通，再切换读路径；任何时刻可回退到旧解析 |
| 版本 | 开发期保持 `7.27.0`；发布前统一升至 `7.28.0`（`gate:version` 仅标签触发） |

---

## 2. 架构改造总览

### 2.1 改造前

```text
data_parser.STRATEGY_CONFIG（写死 4 项）
   ├─ 文件解析（写死 4 组文件名）
   ├─ overlay 映射（写死 4 个 stem）
   ├─ 共识分母 = len(STRATEGY_CONFIG) = 4
   └─ /api/calendar/strategies 返回 4 项
frontend/calendar-page.js（写死 4 个名称）
```

### 2.2 改造后

```text
calendar_registry（策略注册表，唯一事实来源）
   ├─ 内置 4 条（id/aliases/name/type/status/calendar/pool/source）
   ├─ 可选 data/calendar_strategies.json 覆盖
   ├─ resolve_parser_id(stem|alias) → 规范 id
   └─ list_calendar_strategies() → 日历可见策略
        ↓
data_parser（由注册表构建解析配置、overlay 映射）
        ↓
views_aggregator（动态共识分母、pool_size 语义、provenance、data_gaps）
        ↓
/api/calendar/*（增量字段）
        ↓
calendar-page.js（接口驱动标签/名称/颜色/卡）
```

---

## 3. 任务分解

### Stage 0：基线与保护（P0）

| ID | 任务 | 文件 | 验收 |
|---|---|---|---|
| T0-1 | 记录 7.27 最后一版四池快照，供口径对照 | `data/holdings/2026-12-01/*` → `data/snapshots/7.27-final/` | 快照可读、日期完整 |
| T0-2 | 建立"禁止硬编码 4"的 grep 基线（现允许清单） | `scripts/gitlab/gate-calendar-container.sh`（新增） | 脚本能列出当前违规点 |
| T0-3 | 备份治理状态与菜单配置 | `strategy_governance.json`、`nav-merge-core.js` | 备份文件存在 |

### Stage 1：策略注册表（P0）

| ID | 任务 | 文件 | 验收 |
|---|---|---|---|
| T1-1 | 新增 `calendar_registry.py`：数据类 + 4 条内置定义 + 别名 | `backend/calendar_registry.py` | 单测：4 条、别名解析正确 |
| T1-2 | 支持 `data/calendar_strategies.json` 覆盖（缺失则用内置） | 同上 | 覆盖/缺省/非法 JSON 三态测试 |
| T1-3 | `list_calendar_strategies(visible_only)`、`get_strategy(id)`、`resolve_parser_id(stem)` | 同上 | 未知 id 返回 None 并告警 |
| T1-4 | 定义 `CalendarStrategy` / `StrategyCard` / `Provenance` schema 常量 | 同上 | 字段与 PRD §3 一致 |
| T1-5 | 新增 `tests/test_calendar_registry.py` | tests | 覆盖别名、生命周期、排序、颜色令牌 |

### Stage 2：解析层容器化（P0）

| ID | 任务 | 文件 | 验收 |
|---|---|---|---|
| T2-1 | `STRATEGY_CONFIG` 改为由注册表构建（保留变量名兼容） | `backend/data_parser.py:21-42` | 4 项内容与旧版等价 |
| T2-2 | `_overlay_sid` 改用 `resolve_parser_id`，支持别名与未知告警 | `data_parser.py:115-130` | 注入第 5 个策略可映射 |
| T2-3 | 文件解析规则通用化：`{name}持仓[-剔除ST].csv` | `data_parser.py:53-112` | 新旧文件名均可读 |
| T2-4 | 共识分母动态：当日有效策略（有数据且非 inherited） | `data_parser.py:436-478` | 缺一策略时分母=3 |
| T2-5 | 共识返回 `inherited/missing` 列表 | 同上 | 继承日不参与今日共识 |
| T2-6 | provenance 注入：来源/引擎版本/ST 口径/参数哈希/截止日 | `data_parser.py`、`strategy_governance.py` | 4 策略均有值 |
| T2-7 | 缺口检测：基于 `trading_calendar` 计算 `data_gaps` | `data_parser.py` 或 `views_aggregator.py` | 用固定夹具验证 07-17~10-12 缺口 |

### Stage 3：视图与 API（P0）

| ID | 任务 | 文件 | 验收 |
|---|---|---|---|
| T3-1 | `pool_size/in_pool_count/out_pool_count` 语义修正 | `backend/views_aggregator.py:204-420` | 在池 8 只时 pool_size=8 |
| T3-2 | day/week/month/year 响应补 `provenance/consensus/data_gaps` | `views_aggregator.py` | 四视图字段一致 |
| T3-3 | `/api/calendar/strategies` 返回完整注册表结构 | `backend/api/v1/calendar.py:26-34` | 旧字段 `id/name` 保留 |
| T3-4 | `/compare` 改为注册表驱动 | `calendar.py:193-200`、`data_parser.compare` | 不再写死 4 |
| T3-5 | 响应兼容：旧前端不因新增字段报错 | 全接口 | 旧版页面可正常渲染 |

### Stage 4：四策略口径修复（P0/P1）

| ID | 任务 | 文件 | 依赖/回退 |
|---|---|---|---|
| T4-1 | 多因子：`universe=default` 且 `top_n>池大小` 时自动切 `all` 并告警 | `strategy_governance.py:110-146` | 无外部依赖 |
| T4-2 | 指数增强：动量改区间收益率；PB 入分；benchmark 可配置 | `builtin/index_enhance.py` | 基准收益缺失时只输出相对强弱，不输出超额 |
| T4-3 | 行业轮动：真实行业映射（stock_info/行业接口），行业动量改收益率 | `builtin/sector_rotation.py`、`portfolio.py` | 映射缺失时回退"未分类"并告警，不再按代码前缀 |
| T4-4 | 资金流：净流入/成交额 或 /流通市值 归一 | `builtin/capital_flow.py` | 字段缺失时按原口径并标注 |
| T4-5 | 参数—行为一致性：未实现参数从 Schema 移除或标"仅实盘模板" | `strategy_sdk/base.py`、`multi_factor.py` | 影响前端参数表单文案 |
| T4-6 | 策略版本号递增并写入 provenance | 各策略类 `version` | 与 7.27 可区分 |

> C2/C3 涉及行业与基准数据，开发顺序放在 T2/T3 之后；若数据不可得，按 PRD 的"降级并标注"执行，不得静默。

### Stage 5：前端（P0/P1）

| ID | 任务 | 文件 | 验收 |
|---|---|---|---|
| T5-1 | 策略标签/名称/颜色改由 `/api/calendar/strategies` 驱动 | `frontend/js/components/calendar-page.js:299`、`:55-190` | 删除 4 名称表；注入 5 个策略可渲染 |
| T5-2 | 标签溢出「更多策略」 | 同上 + `top-tabs` 复用 | 7 个策略时核心 4 个常显 |
| T5-3 | 来源/ST/版本标识 | 日历页、股票池页 | 历史日显示"外部源" |
| T5-4 | 缺口提示与定位 | 日历页 | 缺口日不显示"新入池 0" |
| T5-5 | 口径卡抽屉 | 日历页/股票池页 | ≤1 次点击打开 |
| T5-6 | 菜单 3 处微调 + 深链重定向 | `nav-merge-core.js`、`app-logic/shell.js` | 一级不变；42→41；旧 hash 404=0 |
| T5-7 | 默认落地页切日历（开关 `qc_default_page`） | shell/偏好 | 可回退 |

### Stage 6：测试与门禁（P0）

| ID | 任务 | 文件 | 验收 |
|---|---|---|---|
| T6-1 | 单元：注册表、别名、共识、provenance、缺口、pool_size | `tests/test_calendar_registry.py` 等 | 全绿 |
| T6-2 | 集成：strategies/view/consensus/compare | `tests/test_calendar_container_api.py` | 注入第 5 策略零代码改动 |
| T6-3 | 回归：菜单、权限、深链 | 现有 nav/rbac 用例更新 | 全绿 |
| T6-4 | 新增门禁脚本并接入 GitLab | `scripts/gitlab/gate-calendar-container.sh`、`.gitlab-ci.yml` | 违规即失败 |
| T6-5 | 体积/版本/覆盖率门禁 | 现有脚本 | 全绿 |

### Stage 7：迁移与发布（P0）

| ID | 任务 | 验收 |
|---|---|---|
| T7-1 | 治理状态迁移：`multi_factor.universe` 纠正、schema_version | 迁移脚本幂等 |
| T7-2 | 别名/展示名统一 | 前后端一致 |
| T7-3 | 旧深链/权限映射 | 404=0，角色可见性一致 |
| T7-4 | 版本升 7.28.0 + CHANGELOG | `gate:version` 通过 |
| T7-5 | 打 `v7.28.0` 标签，GitHub 仅发布 | 标签流水线全绿 |

---

## 4. 实施顺序

```text
Stage 0 → Stage 1 → Stage 2 → Stage 3 →（Stage 4 与 Stage 5 可并行）→ Stage 6 → Stage 7
                 └─ Stage 4 的 T4-2/T4-3 依赖行业/基准数据，最晚启动
```

**并行建议**：
- 后端容器化（1-3）与前端读取接口（5-1/5-2）可按接口契约并行；
- 策略口径（4）独立于容器化，可单独提测；
- 菜单（5-6）改动小，放到最后合并，减少冲突。

---

## 5. 分支与提交流程

| 项 | 约定 |
|---|---|
| 分支 | `feat/7.28-calendar-container`（从 `master` 切出） |
| 提交粒度 | 每个 Stage 至少 1 个提交；提交信息含 `feat|fix|test|ci(7.28): ...` |
| 触发 | push 到 `feat/*` 自动触发 GitLab 流水线（`.gitlab-ci.yml` workflow 规则） |
| 合并 | MR → `master`；MR 也触发流水线 |
| 发布 | `master` 打 `v7.28.0` 标签 → `gate:version` + `build:package`；`deploy:manual` 人工 |
| 禁止 | 开发期不推 `master` 直发；不使用 `[skip ci]`（会阻断 GitLab 验证） |

---

## 6. Definition of Done

> 实施状态（v7.28.0）：Stage 0–6 已完成；Stage 7 的迁移脚本/版本号/文档已完成，
> MR 合并与 `v7.28.0` 标签发布待人工核对后执行。E2E/视觉为人工核对项。

- [ ] 日历策略列表来自注册表，注入第 5 个策略无需改代码（集成测试证明）
- [ ] `data_parser`、`calendar-page.js` 中不存在写死 4 策略的名称/分母
- [ ] 共识分母动态；inherited/missing 可见
- [ ] 每个策略有 provenance 与口径卡
- [ ] 缺口可检测并提示；默认不伪造日期
- [ ] 四策略口径修复完成，版本号递增
- [ ] 菜单一级 7 项不变，42→41，旧深链 404=0
- [ ] 单元/集成/E2E/视觉用例全绿；GitLab 流水线全绿
- [ ] 版本一致性（本地/群晖/GitLab）通过

---

## 7. 风险与回退

| 风险 | 回退 |
|---|---|
| 注册表切换导致解析异常 | 注册表提供 `legacy_mode=true`，回退到旧 `STRATEGY_CONFIG` |
| 口径修复改变当日池 | 保留 7.27 快照；策略版本号区分；可切回旧参数 |
| 行业/基准数据缺失 | 降级为"相对强弱 + 标注"；不输出超额结论 |
| 菜单迁移丢权限 | 权限键映射表 + 回滚脚本 |
| 前端标签动态化引入渲染错位 | 保留 4 列布局兜底，>4 才启用折叠 |

---

## 8. GitLab 流水线执行

1. 切分支：`git checkout -b feat/7.28-calendar-container`
2. 分阶段提交并推送：`git push gitlab feat/7.28-calendar-container`
3. 流水线作业：`bootstrap → security → gate:* → build:dist-sync`
4. 失败处理：先看 `gate:unit` / `gate:coverage-modules` / `gate:split-parity` / `gate:rbac`，逐项修复后重推
5. 发布：合并 `master` → 升版本 → 打 `v7.28.0` 标签 → `build:package` → 人工 `deploy:manual`
