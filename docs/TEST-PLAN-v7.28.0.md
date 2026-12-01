# 测试计划 v7.28.0：日历容器化与核心策略可信度

> 依据：`PRD-v7.28.0-日历容器化与核心策略可信度.md`、`开发计划-v7.28.0.md`
> 测试对象：日历容器、核心一致性、四策略口径、口径卡、菜单微调、核心页
> 执行入口：`.venv/Scripts/python.exe -m pytest`（Windows）/ `scripts/gitlab/gate-*.sh`（Linux CI）

---

## 1. 测试目标

| 目标 | 判定 |
|---|---|
| 容器可扩展 | 注入第 5 个策略只需配置，日历/共识/对比全部生效 |
| 口径可追溯 | 每个日期、每个策略都有 provenance；历史/当日来源可区分 |
| 数据连续 | 交易日缺口 100% 被检测；默认不伪造 |
| 池语义正确 | `pool_size` 不含已出池；共识分母动态 |
| 策略可信 | 四策略口径与口径卡一致；版本号递增 |
| 菜单安全 | 一级不变、二级 42→41、旧深链 404=0 |
| 无回归 | 既有 4938 用例全绿（基线） |

---

## 2. 环境与数据

| 项 | 约定 |
|---|---|
| 解释器 | `.venv/Scripts/python.exe`（禁止全局 Python） |
| 前端 | `frontend` 构建（Vite）+ 静态资源版本号 |
| 数据 | `quant-calendar-ops` 快照（只读）；测试夹具独立 |
| 交易日历 | `data/trading_calendar/{YYYY}.json`；缺失时用固定夹具 |
| 浏览器 | Playwright（Chromium），桌面 1440×900 / 移动 390×844 |
| 主题 | light / dark-pro 两套 |

### 2.1 夹具

| 夹具 | 内容 | 用途 |
|---|---|---|
| F1 `registry_5th` | 注册表注入一个虚拟 `test_strategy`（pool 型） | 容器的零代码扩展证明 |
| F2 `gap_fixture` | 可用日期缺 2026-07-17~10-12 | 缺口检测 |
| F3 `provenance_fixture` | 同日期 engine/external 两种来源 | 来源标注与混算阻断 |
| F4 `inherited_fixture` | 当日无数据、沿用上一交易日 | 共识分母与"新入池"语义 |
| F5 `menu_fixture` | 旧深链集合（strategies/consensus、research/history） | 重定向与权限 |

---

## 3. 测试层级与范围

| 层级 | 范围 | 工具 |
|---|---|---|
| 单元 | 注册表、别名、共识、provenance、缺口、pool_size、策略因子 | pytest |
| 集成 | API 响应契约、视图聚合、overlay、对比 | pytest + TestClient |
| E2E | 日历标签、菜单、深链、默认页、缺口提示 | Playwright |
| 视觉 | 日历四视图、股票池、口径卡（亮/暗、桌面/移动） | Playwright 截图（基线） |
| 门禁 | 硬编码扫描、体积、覆盖率、版本、RBAC、PIT、性能 | GitLab jobs |

---

## 4. 需求—用例矩阵

| FR | 用例 ID | 说明 |
|---|---|---|
| A1/A3 | U-REG-01~05 | 注册表构建、别名、未知 id、覆盖、排序 |
| A2 | U-PARSE-01~03 | 由注册表构建解析配置；删除硬编码后等价 |
| A3 | U-OVL-01~04 | overlay 文件名/别名/未知 stem/ST 变体 |
| A4 | U-CON-01~04 | 分母动态、inherited 排除、missing 标记 |
| A5 | E2E-TAB-01~03 | 标签由接口驱动；4/5/7 个策略渲染 |
| A6 | E2E-TAB-04 | 「更多策略」折叠，核心 4 个常显 |
| A7 | U-REG-06 | 非 active 不进日历；retired 历史可查 |
| B1 | U-PRV-01~03 | provenance 字段完整、同日唯一 |
| B2 | U-PRV-04 / E2E-PRV-01 | 外部源标注；跨源不混算共识 |
| B3 | U-GAP-01~03 | 缺口检测、无缺口空数组、跨年 |
| B4 | U-GAP-04 | 默认不填充；填充带 backfilled |
| B5 | U-SIZE-01~03 | pool_size 不含出池；8 只时=8 |
| B6 | U-META-01 | 生成元信息可查 |
| B7 | U-ST-01~02 | ST 文件优先、回退告警 |
| B8 | E2E-NOTIFY-01 | 缺口进通知铃铛，页面无顶部横幅 |
| C1 | U-STRAT-01 | universe 守卫：default + top_n>池 → all |
| C2 | U-STRAT-02~03 | 指数增强收益动量、基准缺失降级 |
| C3 | U-STRAT-04~05 | 行业映射、行业收益率动量 |
| C4 | U-STRAT-06 | 资金流归一化 |
| C5 | U-STRAT-07 | 参数 Schema 与实际行为一致 |
| C6 | U-STRAT-08 | 版本号递增并写入 provenance |
| C7 | U-STRAT-09 | 7.27 快照可对照 |
| D1/D2 | E2E-CARD-01~02 | 口径卡字段、入口 ≤1 次点击 |
| D3/D4 | E2E-EXP-01~02 | 新入/出池原因；数据截止展示 |
| E1/E2 | U-NAV-01~02 | 42→41、研究域 ≤7 |
| E3 | E2E-NAV-01~03 | 旧深链重定向 404=0 |
| E4 | U-RBAC-01 | 角色可见性不变 |
| E5 | E2E-DEFAULT-01 | 默认落地日历，可回退 |
| F1 | E2E-CAL-01~04 | 四视图、池规模、进出池、继承状态 |
| F2 | E2E-POOL-01~02 | 策略来源、个股池史 |
| F3 | E2E-GAP-01 | 缺口日不显示"新入池 0" |
| F4 | E2E-STATE-01 | 空/错/载三态 |

---

## 5. 单元测试清单

| 文件 | 覆盖 |
|---|---|
| `tests/test_calendar_registry.py` | 4 条内置、别名、覆盖、生命周期、排序、颜色令牌 |
| `tests/test_calendar_parser_container.py` | 解析配置构建、通用文件规则、等价性 |
| `tests/test_calendar_overlay_resolver.py` | overlay stem/别名/未知/ST |
| `tests/test_calendar_consensus_dynamic.py` | 分母、inherited、missing |
| `tests/test_calendar_provenance.py` | 字段、同日唯一、跨源阻断 |
| `tests/test_calendar_gap.py` | 缺口、无缺口、跨年、填充标记 |
| `tests/test_calendar_pool_size.py` | in/out/pool_size 语义 |
| `tests/test_strategy_universe_guard.py` | 多因子守卫 |
| `tests/test_index_enhance_momentum.py` | 收益率动量、基准降级 |
| `tests/test_sector_rotation_industry.py` | 行业映射、收益率动量 |
| `tests/test_capital_flow_normalize.py` | 归一化口径 |
| `tests/test_param_behavior_consistency.py` | Schema 与实际行为 |

> 命名可按现有测试组织调整，但每个文件必须有明确断言，不允许只做"能导入"。

---

## 6. 集成测试清单

| 用例 | 断言 |
|---|---|
| I-API-01 `/api/calendar/strategies` | 4 项；含 aliases/calendar/pool/source；旧字段保留 |
| I-API-02 注入 F1 第 5 策略 | 接口返回 5 项；可见性/排序正确 |
| I-API-03 `/api/view/day/{date}` | 含 provenance/consensus/data_gaps/pool_size |
| I-API-04 缺口日期 | `data_gaps` 命中 F2；页面不误报新入池 |
| I-API-05 `/consensus` | 分母=当日有效策略数；inherited 不计入 |
| I-API-06 `/compare` | 动态策略集合，不写死 4 |
| I-API-07 权限 | 管理员/访客/普通用户三视角可见性 |
| I-API-08 迁移 | 治理状态 `universe` 纠正幂等；旧 payload 兼容 |

---

## 7. E2E 与视觉

| 用例 | 步骤 | 断言 |
|---|---|---|
| E2E-CAL-01 | 打开日历 → 日视图 | 四池标签、池规模、进出池可见 |
| E2E-CAL-02 | 切周/月/年 | 数据一致、无布局跳动 |
| E2E-CAL-03 | 缺口日 | 显示缺口提示，不显示"新入池 0" |
| E2E-TAB-01 | F1 第 5 策略 | 出现第 5 个标签；核心 4 个仍可见 |
| E2E-CARD-01 | 点击池标题 | 口径卡字段完整 |
| E2E-NAV-01 | 访问旧深链 | 正确重定向，404=0 |
| E2E-NAV-02 | 菜单检查 | 一级 7 项不变；策略研究 7 项；量化日历 3 项 |
| E2E-DEFAULT-01 | 新会话 | 默认落地日历；开关可回退 |
| 视觉基线 | 日历日/周/月/年 × 亮/暗 × 桌面/移动 | 人工评审通过后锁定基线 |

---

## 8. 门禁与 CI 映射

| 门禁 | 脚本 | 触发 | 通过标准 |
|---|---|---|---|
| 单元 | `scripts/gitlab/gate-unit.sh` | feat/MR/master | 全绿 |
| 覆盖率 | `gate-coverage-modules.sh` | feat/MR/master | 不下降 |
| 拆分一致性 | `gate-split-parity.sh` | 同上 | 通过 |
| RBAC | `gate-rbac.sh` | 同上 | 通过 |
| PIT | `gate-pit.sh` | 同上 | 通过 |
| 性能 | `gate-perf.sh` | 同上 | P95 达标 |
| **容器硬编码** | `gate-calendar-container.sh`（新增） | 同上 | 0 违规 |
| 体积 | `build:dist-sync` 内 | 同上 | 预算内 |
| 版本 | `gate-version.sh` | `v*` 标签 | 一致 |

### 8.1 新增硬编码门禁规则

禁止出现：
- `STRATEGY_CONFIG = {` 中直接写 4 条策略常量；
- `len(STRATEGY_CONFIG)` 作为共识分母；
- `calendar-page.js` 中出现 4 个策略名称映射表；
- `data_parser` 中 4 组固定文件名列表（应来自注册表）。

允许：
- `calendar_registry.py` 的内置定义（唯一允许处）；
- 测试夹具中的显式 4 条。

---

## 9. 回归清单

| 区域 | 用例 |
|---|---|
| 日历四视图 | day/week/month/year |
| 股票池 | 筛选、详情、池史 |
| 自定义勾选 | 合并进视图不丢失 |
| 策略对比 | 动态策略集合 |
| 菜单 | 7 个一级、41 个二级、深链 |
| 权限 | 访客/普通/管理员 |
| 通知 | 缺口/来源异常入铃铛 |
| 缓存 | 发布后清 SW、版本参数更新 |

---

## 10. 数据与迁移测试

| 用例 | 断言 |
|---|---|
| M-01 治理迁移 | `multi_factor.universe=all`；幂等 |
| M-02 别名 | 新旧 ID 均能解析 |
| M-03 快照 | 7.27 四池可读取、可对照 |
| M-04 回滚 | `legacy_mode=true` 恢复旧解析 |
| M-05 版本 | `7.28.0` 在所有版本文件中一致 |

---

## 11. 准入与退出标准

**准入**：
- PRD/开发计划评审通过；
- 测试夹具与基线数据就绪；
- GitLab 分支可触发流水线。

**退出**：
- 单元/集成/E2E 全绿；
- 新增门禁 0 违规；
- 视觉基线评审通过；
- 版本一致性三处（本地/群晖/GitLab）通过；
- 7.27 快照对照报告完成。

---

## 12. 缺陷分级

| 级别 | 定义 | 处理 |
|---|---|---|
| P0 | 池数据错误、共识错误、日历白屏 | 阻断发布 |
| P1 | 来源/缺口标识缺失、菜单 404 | 发布前修复 |
| P2 | 文案、布局、非核心页 | 可延后 |
| P3 | 建议类 | 记录 |

---

## 13. 交付物

| 交付 | 说明 |
|---|---|
| 测试用例清单 | 本文件 §4-§7 |
| 自动化用例 | `tests/test_calendar_*.py`、`tests/test_strategy_*.py` |
| 门禁脚本 | `scripts/gitlab/gate-calendar-container.sh` |
| 测试报告 | 流水线结果 + 缺口/来源对照结论 |
| 视觉基线 | 日历/股票池截图集（人工核对阶段产出） |

---

## 14. 实施状态（v7.28.0）

- 单元/集成/回归：已完成并纳入 CI（`gate:unit` / `gate:coverage-modules`）。
- 新增门禁：`gate:calendar-container` 0 违规。
- 缺口/来源/快照：`tests/test_calendar_*.py`、`tests/test_calendar_health.py` 覆盖。
- E2E/视觉：CI 不执行，留待人工核对（§7 用例清单可直接照做）。
- 已知环境差异：Windows 本地 `test_p2_v712.py` 两个用例因跨盘符临时目录失败，Linux CI 通过。
