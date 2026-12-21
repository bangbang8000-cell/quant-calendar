# 开发 & 测试计划 7.50–7.57 · 存量打磨与体验深化

- **状态**：**执行完毕 v0.2**（2026-12-19；2026-12-21 版本状态更新）。原 v0.1 待评审草稿经大师授权后由专家团按计划执行，八版 `v7.50`–`v7.57` 全部收官；实际执行记录见 §14，逐版验收见 `docs/ACCEPTANCE-v7.50.md` … `v7.57.md`。**2026-12-21 本地已 bump 至 7.57.0；未打 tag / 未触发 CI / 未发镜像 / 未部署 / 未改密 / 未补数**，待大师人工确认；**2026-12-21 已 bump 至 v7.57.5 发布候选**（v7.57.0–4 五个 tag 依次暴露锁漂移/E702/B113/全量 17 红/dist 漂移，大师裁定停打地鼠、集中清理后一次发；46 文件 471 passed，白屏修复后 M-01 全绿）。§14 各版行中的「未 bump/发版」为其执行当日状态；发版时序见 `docs/RELEASE-PLAN-v7.57.md` §8。
- **对应 PRD**：`docs/PRD-7.50-7.57-存量打磨与体验深化.md`（待评审 v0.1，33 条 FR）。**两份文档相互独立、各自可独立阅读**；本文只定义「怎么做、谁做、怎么验、多少工」，需求与判据以 PRD 为准。
- **基线真值**：`APP_VERSION = 7.49.0`；dev 仓 HEAD `f01f75f5` / ops 仓 HEAD `1e910116`；上一轮 7.42–7.49 已收官（CI #466/#467 全绿、gate:unit 5466 passed、覆盖率 78.33%）。
- **覆盖**：8 个中版本 `v7.50.0` → `v7.57.0`，每版补丁预算 `7.X.1`–`7.X.14`（`Y<15`）。
- **版本授权**：所有版本号为**规划标号**，非发版承诺；`bump_version` 实际执行与 tag / 镜像发布由大师拍板，学徒不擅自操作。
- **FYI**：任务与用例按 PRD 的 `FR-<轮次>-<模块><序号>` 编号派生；追溯矩阵见 §11。

---

## 0 执行原则与阶段门

1. **先红后绿**：每个 FR 先补失败用例，再改代码；判据来自 PRD §5，不由实现方自证。
2. **阶段门串行**：本版出口 P0 全绿才进下一版；去重后的全局 P0 集合（PRD §4，对应主理人底稿 F10 的 7 组）前置在 7.50–7.52，**任一未过，后续版本只可规划不可开工**。阶段间提交人工审核，不中途询问。
3. **单一来源**：新增阈值 / 开关 / 文案 / 令牌 / TTL 只在一处定义并登记 `DEV-HANDOVER.md`；文档手写版本标注按 FR-750-D01 消除。
4. **只 mock 外部边界**（网络 / 数据源 / 时钟），**禁止 mock 被测函数自身**（坑 10，v7.40 两次事故根因）。
5. **构建同步**：改 `frontend/js/*` 或模板 → 重建 `frontend/dist`；改 CSS → `build_css.py` 重建 `app.css`；`gate:dist-sync` 通过。
6. **证据纪律（核清≠落地）**：判据须「注入违规即红」或产出 DOM / 截图 / 日志实测，**禁止只做 grep 存在性检查**。上一轮 V01/V02/V04/U02/U04 是"核清"非"落地"，本轮续作不得重蹈。
7. **改导出跑全部引用方**：如动 `charts.js` 导出，必须跑 `test_performance.py`、`test_pro_charts_v532.py`（坑：v7.40.1 CI 438）。
8. **文档回写（工序 7）**：每版收尾回写 PRD FR 状态 / DEV-HANDOVER / CHANGELOG / 计划实测偏差，缺一视为版本未完成。
9. **测试报告可追溯**：本项目用 pytest，无 Robot `output.xml`。FR-753-T02 落地后，每次 `gate:unit` 产出含 6 项大写 metadata（`CASE_ID/RUN_ID/QA_PROJECT/DUT/LINK/SW_BUILD`）的 sidecar JSON + junitxml 双写，RUN_ID 唯一、禁写凭据；若引入 Robot 系 e2e，原始 `output.xml` 必填同 6 项。

### 阶段门总览（出口条件，全部满足才进下一版）

| 版 | 出口条件 |
|---|---|
| 7.50 | 告警送达 `sent>=1` 可取证；still 资产有责任标签；三处文档版本归零且 `bump_version --check` 过；请求级 P95 清单化且 warm≤2s；以上 P0 均"改坏即红" |
| 7.51 | overview 同参并发外部调用计数=1、warm P95≤800ms；preview 跨 user 不串缓存；三档等待 DOM/截图证据；phase 日志可定位；降级链总耗时≤1.5s |
| 7.52 | 模板↔setup 差集注入即红、41 组件自动发现；分层越界注入即红、豁免≤7；预算 WARN 线与懒加载断言在；指纹增量 allowlist 生效；C1 假路由被证伪 |
| 7.53 | 增量覆盖率接线且注入未覆盖行即红；metadata 缺字段即红；注入套件≥7 道；e2e ENV_FAIL/PRODUCT_FAIL 可判定；本地假红灯基线化 |
| 7.54 | 降级文案三要素齐全；四态文案零游离；14×4 无障碍矩阵全绿且注入即红；stale 字段对拍 true→false；空间审计/命令发现/移动冒烟按判据落地 |
| 7.55 | 告警通道故障事件可断言；manifest==HEAD==health 三者一致（不一致退出非0）；运行噪声降级且体积不退化 |
| 7.56 | AI 降级三字段齐全、两路径结构一致；`/metrics` 有 AI 请求级耗时 P95 |
| 7.57 | 第二弱口令暴露面有只读结论且日志无明文；七道流程文档回写齐全（FR-757-Q01） |

---

## 1 T0 前置准备（7.50 编码前必须完成）

| ID | 任务 | 产出 | 人日 |
|---|---|---|---|
| T-PF-0-1 | 固化基线：全量 `pytest -m "not e2e and not network"` + 17 门禁 + 五维审计日志 | `reports/baseline-750/` 三份日志，确认仅存量环境项 | 0.5 |
| T-PF-0-2 | 备份 `data/`、`frontend/js/`、`docs/`、`backend/` | `backups/v7.50-pf-pre/` | 0.2 |
| T-PF-0-3 | 确认测试 webhook 取证方式（O-Q1）：授权一枚测试 webhook 或采用 mock `FeishuPusher` 单测 | 取证方式决议记录 | 0.3 |
| T-PF-0-4 | 核清数据补数责任方与是否存在 12 月数据（O-Q4） | 数据源产出说明 / 补数立项申请（如需） | 0.5 |
| T-PF-0-5 | 建 WBS / TC / FR 追溯骨架（可被 pytest 收集的空用例） | 8 个新增测试文件骨架 | 0.3 |
| T-PF-0-6 | 确认双机构建链：`npm run build` + `build_css.py` + dist 无差异 | 构建日志 | 0.4 |

**T0 合计：2.2 人日**（计入 7.50 的 12–18 人日内）。
**出口**：基线三日志、备份、webhook 取证决议、数据核清、测试骨架、构建验证六项就绪。

> 命令存在性已由主理人 2026-12-18 实测（见主理人底稿 F11）：`local-ci-gate.sh`/`bump_version.py`/`five_dim_audit.py`/`check_diff_coverage.py`/`report_bundle_size.py`/`deploy-smoke.sh`/`gate-unit.sh`/`gate-dist-sync.sh`/`security-sast.sh`/`rollback.sh`/`rollback_drill.py`/`check-templates.js`/`audit_ui.py`/`gate-perf.sh` 均存在。
> **不得引用 `scripts/ci/gate-p95.sh`——该文件不存在**（上一轮计划文档 §10 的错误；实际 P95 门禁在 `tests/test_perf_hot_apis_611.py`，请求级 P95 用新建 `tests/test_perf_request_slo.py`）。

---

## 2 v7.50.0 · 可信度收口（P0×4）

### 2.1 任务分解（WBS）

| ID | 任务 | 文件 | 依赖 | 人日 | FR |
|---|---|---|---|---|---|
| T-750-O1 | 告警 webhook 配置源统一 + 空配置 fail-loud + 送达落库 | `backend/reliability/alerts.py`、适配层、`event_delivery_log`、单测 | T-PF-0-3 | 3.0 | O01 |
| T-750-O2 | still 资产独立告警 + 责任标签 + 连续 unresolved 升级 | `backend/reliability/{heal,alerts,checks}.py`、`tests/test_stale_zombie_750.py` | O1 | 2.0 | O02 |
| T-750-D1 | 三处文档版本标注归零 + 版本真值门禁 | `docs/CHANGELOG.md:8,13`、`docs/DEV-HANDOVER.md:5`、`tests/test_doc_version_truth.py` | — | 0.8 | D01 |
| T-750-E1 | 请求级 P95 门禁 + 慢路径清单（保留原 800ms） | `tests/test_perf_request_slo.py`、`docs/PERF-BASELINE.md` | T-PF-0-1 | 2.5 | E01 |
| T-750-Q6 | 本版验收 + 回写 | `docs/ACCEPTANCE-v7.50.md`、PRD FR 状态 | 全部 | 0.8 | — |

**7.50 合计：约 9.1 人日 + T0 2.2 = 11.3 人日**（PRD 估 12–18；略低 0.7–6.7，因告警/补数按授权后估时，若 webhook 取证受阻将上浮，如实记录）。

### 2.2 测试用例

| TC | 用例 | 预期 | 类型 | 证据形态 |
|---|---|---|---|---|
| TC-750-O-01 | 注入测试 webhook 后 `dispatch_health_cycle` | 首轮 `sent>=1`，日志"送达 N 条(N>=1)" | 接口 | 单测输出 + 日志片段 |
| TC-750-O-02 | 清空 webhook 负向用例 | 日志出现 WARNING"告警通道未配置"而非 INFO | 门禁 | 日志断言 |
| TC-750-O-03 | 送达记录可查 | `event_delivery_log`/`GET /api/alerts/history` 有记录 | 接口 | 响应样例 |
| TC-750-O-04 | still=1 升级断言 | `grade_health_cycle` 返回含"自愈未解决资产"标题，含资产名 | 单测 | pytest 输出 |
| TC-750-O-05 | 连续 N 轮 unresolved | 升级 critical | 单测 | pytest 输出 |
| TC-750-D-01 | `test_doc_version_truth` / `bump_version --check` | 无与 APP_VERSION 不一致的"当前开发版本"标注 | 门禁 | 命令输出 |
| TC-750-D-02 | 负向：改回 7.3.3 | 检查必须红 | 门禁 | 前后两次输出 |
| TC-750-E-01 | 请求级 P95 清单 | 三条慢端点纳入，warm≤2000ms | 性能 | `PERF-BASELINE.md` + 日志 |
| TC-750-E-02 | 注入 9s 无 degraded 样本 | 门禁红 | 门禁 | 前后两次输出 |
| **TC-750-Q-01** | **全量门禁 + 五维审计** | **17 门禁全过、五维 FAIL 0、P0 改坏即红** | **门禁** | **`reports/` 日志** |

### 2.3 出口标准
告警送达可取证且 fail-loud；still 资产有责任标签与升级路径；三处文档归零且版本门禁过；请求级 P95 清单化 warm≤2s；P0 全部"改坏即红"验证通过。

---

## 3 v7.51.0 · 性能与等待体验（P0×3）

### 3.1 任务分解

| ID | 任务 | 文件 | 依赖 | 人日 | FR |
|---|---|---|---|---|---|
| T-751-E1 | overview 聚合缓存 + 单飞（按 date） | `backend/api/v1/market.py`、`backend/cache.py`、`tests/test_overview_singleflight_751.py` | 7.50 出口 | 2.5 | E01 |
| T-751-E2 | preview 报价快照 + 负缓存（key 含 user） | `backend/api/v1/portfolio.py`、`tests/test_preview_cache_751.py` | — | 2.5 | E02 |
| T-751-U1 | 长等待三档反馈 + DOM 截图证据 | `frontend/js/*`、组件、`tests/e2e/*` | — | 3.0 | U01 |
| T-751-E3 | `[req]` phase / cache_hit 字段 + 脱敏 | `backend/main_new.py`、中间件、`tests/test_phase_log_751.py` | E1 | 1.0 | E03 |
| T-751-I1 | 降级链时限预算 + 负缓存 + 快速失败 | `backend/realtime_quotes.py`、`tests/test_degrade_budget_751.py` | E3 | 2.0 | I01 |
| T-751-Q6 | 验收 + 回写 | `docs/ACCEPTANCE-v7.51.md` | 全部 | 0.6 | — |

**7.51 合计：约 11.6 人日**（PRD 估 14–20；低 2.4–8.4，因缓存复用 `cache.py` 既有底座；若 correction 归因取证受阻、需压测则上浮，如实记录）。

### 3.2 测试用例

| TC | 用例 | 预期 | 类型 | 证据形态 |
|---|---|---|---|---|
| TC-751-E-01 | overview 并发 5 同参请求 | 外部数据源调用计数=1；warm P95≤800ms；`cache_hit` 字段存在 | 接口 | spy 计数 + 日志 time |
| TC-751-E-02 | 负向：去掉单飞 | 计数>1 必红 | 单测 | 前后两次输出 |
| TC-751-E-03 | preview 同 user 同 codes 两次 | `fetch_quotes` 调用=1；time≤2000ms(warm) | 接口 | spy 计数 + 日志 |
| TC-751-E-04 | **跨 user 同 codes** | **不得命中同一缓存（越权断言）** | 安全 | pytest 输出 |
| TC-751-E-05 | 降级时 T1_FORBIDDEN | 不被绕过；`degraded` 一致 | 安全 | pytest 输出 |
| TC-751-U-01 | mock 1s/4s/8s 三档延迟 | 4s 档 DOM 含秒数 + `aria-busy=true`；8s 档取消可点且无 pending | UI | DOM 断言 + `reports/ux-wait/` 截图 |
| TC-751-U-02 | 加载态高度 | `qc-state-panel` ≤150px | UI | 截图度量 |
| TC-751-E-06 | phase 日志定位 | correction 9s 能定位具体 phase；参数不落盘 | 日志 | 日志片段 + 脱敏断言 |
| TC-751-I-01 | 注入可控时钟，三级降级 | 总耗时≤1500ms；`budget_exceeded`；限流后 5min 不再调用；仍 200+degraded | 单测 | pytest 输出 |
| TC-751-I-02 | 降级语义回归 | T1_FORBIDDEN / 禁词 / AI 降级口径三处全绿 | 回归 | 门禁输出 |

### 3.3 出口标准
overview/preview 真慢路径消除（调用计数=1、warm≤2s）；无跨用户越权；三档等待有 DOM/截图证据；phase 可定位根因；降级链≤1.5s 且语义不变。

---

## 4 v7.52.0 · 前端架构护栏（P0×2）

### 4.1 任务分解

| ID | 任务 | 文件 | 依赖 | 人日 | FR |
|---|---|---|---|---|---|
| T-752-A1 | 模板↔setup 暴露面交叉校验脚本（自动发现组件） | `frontend/scripts/check-setup-exposure.js`（新建）、接入 `local-ci-gate.sh` | 7.51 出口 | 3.0 | A01 |
| T-752-A2 | 分层边界断言（冻结 5 处 + 守增量） | `tests/test_architecture_boundary.py`（新建）、`layer_exemptions.json` | — | 1.5 | A02 |
| T-752-A3 | 首屏预算 WARN 线 + 懒加载强制通道 | `tests/test_bundle_budget_v534.py` | — | 1.0 | A03 |
| T-752-A4 | 组件指纹增量登记 + allowlist | `tests/test_behavior_parity_630.py`、`component_allowlist.json` | — | 1.5 | A04 |
| T-752-D1 | 五维 C1 域清单自动发现 | `scripts/five_dim_audit.py:123-131`、`DEV-HANDOVER.md:417` | — | 1.5 | D01 |
| T-752-Q6 | 验收 + 回写 | `docs/ACCEPTANCE-v7.52.md` | 全部 | 0.6 | — |

**7.52 合计：约 9.1 人日**（PRD 估 10–15；低 0.9–5.9，因多为新增脚本/单测、复用既有门禁接入方式；41 组件全量纳入若暴露历史模板问题需额外修复，则上浮）。

### 4.2 测试用例

| TC | 用例 | 预期 | 类型 | 证据形态 |
|---|---|---|---|---|
| TC-752-A-01 | 注入"模板引用 missingVar 未 return" | 交叉校验门禁失败；移除后全绿 | 门禁 | 前后两次输出 |
| TC-752-A-02 | 自动发现组件数 | == behavior_parity 采集数（41）；`check-templates.js` failed=0 | 门禁 | 脚本输出 |
| TC-752-A-03 | 注入领域模块 `from api.v1 import market` | 分层测试红 | 单测 | 前后两次输出 |
| TC-752-A-04 | 豁免数断言 | ≤7 只降不升 | 单测 | 文件 + pytest |
| TC-752-A-05 | 预算 WARN 线 | 超 WARN 仍 PASS 但告警；预算 ≤1,400,000 | 门禁 | 门禁输出 |
| TC-752-A-06 | 新组件改静态 import | 懒加载断言红 | 门禁 | 前后两次输出 |
| TC-752-A-07 | 新增未登记组件 / 指纹 REGEN | allowlist 断言红；REGEN 分组 diff | 单测 | pytest 输出 |
| TC-752-D-01 | C1 假路由证伪 | 移除某域前端路由字面量，C1 从 pass 降 warn/fail | 单测 | pytest 输出 |
| **TC-752-Q-01** | **原 K 线接口零回归** | **字段与基线逐字节一致** | **回归** | **diff 输出** |

### 4.3 出口标准
模板↔setup 注入即红且 41 组件自动发现；分层越界注入即红且豁免≤7；预算 WARN 与懒加载通道在；指纹增量生效；C1 假路由被证伪；原接口零回归。

---

## 5 v7.53.0 · 测试可信化（P0×2）

### 5.1 任务分解

| ID | 任务 | 文件 | 依赖 | 人日 | FR |
|---|---|---|---|---|---|
| T-753-T1 | 增量覆盖率门禁接线（脚本已存在） | `scripts/ci/gate-unit.sh`、`scripts/local-ci-gate.sh`、CI `layer2-unit-tests` | 7.52 出口 | 1.0 | T01 |
| T-753-T2 | 报告 6 项 metadata + 校验门禁 | `tests/conftest.py`（钩子）、`scripts/ci/gate-report-metadata.sh`（新建） | — | 2.0 | T02 |
| T-753-T3 | 关键门禁注入即红套件（4→≥7 道） | `tests/test_gate_effectiveness.py`（新建）、`GATE-AUDIT.md` | — | 2.0 | T03 |
| T-753-T4 | e2e 环境可判定性 + health probe | `.github/workflows/ci.yml`、`tests/e2e/*` | 环境 | 1.5 | T04 |
| T-753-T5 | 本地 Windows 假红灯基线化 | `tests/conftest.py`、`docs/07_testing/local-known-failures.md` | — | 0.8 | T05 |
| T-753-T6 | flaky 可见化（pytest-rerunfailures） | `requirements-dev.*`、`pyproject.toml`、CI 工件 | — | 0.8 | T06 |
| T-753-Q6 | 验收 + 回写 | `docs/ACCEPTANCE-v7.53.md` | 全部 | 0.6 | — |

**7.53 合计：约 8.7 人日**（PRD 估 8–12；落在区间内）。

### 5.2 测试用例

| TC | 用例 | 预期 | 类型 | 证据形态 |
|---|---|---|---|---|
| TC-753-T-01 | diff 注入 1 行未覆盖代码 | 增量覆盖率 gate 红；撤销转绿 | 门禁 | 前后两次输出 |
| TC-753-T-02 | 报告字段核验 | 6 项大写字段齐全非空；RUN_ID 唯一；SW_BUILD=HEAD+版本；无凭据 | 证据 | sidecar JSON + junitxml |
| TC-753-T-03 | 删任一 metadata 字段 | `gate-report-metadata.sh` 红 | 门禁 | 前后两次输出 |
| TC-753-T-04 | 注入即红套件 | ≥7 道按"注入→红→恢复→绿"，不 mock 门禁自身 | 单测 | pytest 输出 |
| TC-753-T-05 | e2e 崩溃场景 | 报告标 `ENV_FAIL` 而非测试失败；health probe `BROWSER_OK=1` | e2e | job 日志 |
| TC-753-T-06 | 本地 vs CI 对照 | 本地仅 3 条带 `WIN-ENV` 理由 xfail；CI 无这 3 条 | 门禁 | 两次 pytest 输出 |
| TC-753-T-07 | flaky 重跑 | 出现重跑时 CI 有 `flaky-report.json`，字段与 T02 对齐 | 证据 | 工件片段 |

### 5.3 出口标准
增量覆盖率接线且注入即红；报告 metadata 缺字段即红；注入套件≥7 道；e2e 环境可判定；本地假红灯基线化；flaky 可见。

---

## 6 v7.54.0 · 体验一致性（P1/P2，无 P0）

### 6.1 任务分解

| ID | 任务 | 文件 | 依赖 | 人日 | FR |
|---|---|---|---|---|---|
| T-754-U1 | 降级 reason 文案表 + 三要素 | `frontend/js/core.js`、文案表、单测 | 7.53 出口 | 1.5 | U01 |
| T-754-U2 | 四态文案统一表（state-copy × 5 语） | `frontend/js/locales/*`、模板、门禁 | — | 2.0 | U02 |
| T-754-V1 | 14 套主题键盘可达 Node 探针 | `tests/test_a11y_keyboard_750.py`（新建） | — | 2.0 | V01 |
| T-754-D1 | stale/as_of/reason 对 API/UI 消费闭环 | 相关端点、`tests/test_stale_api_754.py` | 7.50 O02 | 2.0 | D01 |
| T-754-V2 | 空间效率静态审计入 CI | `tests/e2e/ui_layout_audit.py` 静态版、门禁 | — | 1.2 | V02 |
| T-754-U3 | 命令面板发现性（Ctrl+K 提示） | `frontend/js/app-logic/*`、DOM 门禁 | — | 0.8 | U03 |
| T-754-U4 | 移动端冒烟常态化（先 continue-on-error） | `.github/workflows/ci.yml`、`tests/e2e/mobile_smoke.py` | — | 1.0 | U04 |
| T-754-Q6 | 验收 + 截图 + 回写 | `docs/ACCEPTANCE-v7.54.md` | 全部 | 0.6 | — |

**7.54 合计：约 11.1 人日**（PRD 估 10–14；落在区间内）。

### 6.2 测试用例

| TC | 用例 | 预期 | 类型 | 证据形态 |
|---|---|---|---|---|
| TC-754-U-01 | mock 两级失败触发降级 | DOM 含 reason code + 来源 + 时间戳；5 端点文案逐字一致；无裸字符串 | UI | DOM 断言 + grep |
| TC-754-U-02 | 10 页四态文案扫描 | `state.*` 引用率 100%、零游离、5 语 key 一致 | 门禁 | 扫描输出 |
| TC-754-V-01 | 14×4 无障碍矩阵 | 全绿；注入移除 focus-visible 必红；不依赖 Chromium | 门禁 | pytest 输出 |
| TC-754-D-01 | stale 字段对拍 | 最近数据 10-20 时 API 含 `stale:true`+`as_of`；刷新后 true→false；择时缺失有空态 | 接口 | 响应样例对照 |
| TC-754-V-02 | 空间效率静态审计 | 拉伸率≤1.2、无效空白卡 0；注入 min-height:280px 必红 | 门禁 | `space-latest.json` |
| TC-754-U-03 | 命令发现性 | 搜索框 placeholder 含 Ctrl+K；门禁6全过；4 主路径截图 | UI | DOM 断言 + 截图 |
| TC-754-U-04 | 移动冒烟 | M-01~M-08 全 PASS；375px scrollWidth≤377、0 pageerror | e2e | job 日志 |

### 6.3 出口标准
降级三要素与四态文案统一；14×4 无障碍矩阵通过且注入即红；stale 字段可见且与 O02 共用契约；空间/命令/移动按判据落地。

---

## 7 v7.55.0 · 运维韧性（P1/P2，无 P0）

### 7.1 任务分解

| ID | 任务 | 文件 | 依赖 | 人日 | FR |
|---|---|---|---|---|---|
| T-755-O1 | 告警通道自身可观测 + cycle_id 关联 | `backend/reliability/alerts.py`、单测 | 7.54 出口 | 1.5 | O01 |
| T-755-O2 | 部署清单/回滚资产一致性 + qc-service.sh 入库 | `scripts/deploy/*`、只读校验脚本、清单文档 | — | 2.0 | O02 |
| T-755-O3 | 运行噪声收敛 + 体积守住（合并 E09+O14） | `backend/ai_eval/_history.py`、`backend/main_new.py`、单测 | — | 1.5 | O03 |
| T-755-Q6 | 验收 + 回写 | `docs/ACCEPTANCE-v7.55.md` | 全部 | 0.6 | — |

**7.55 合计：约 5.6 人日**（PRD 估 8–12；低 2.4–6.4，因真实回滚演练降级待授权、只做只读一致性校验；若大师授权演练则上浮）。

### 7.2 测试用例

| TC | 用例 | 预期 | 类型 | 证据形态 |
|---|---|---|---|---|
| TC-755-O-01 | mock"分级>0 且送达=0 持续" | 触发"告警通道故障"事件 | 单测 | pytest 输出 |
| TC-755-O-02 | 同轮巡检日志 cycle_id | findings→heal→alert→delivery 含相同 id 可 grep | 日志 | 日志片段 |
| TC-755-O-03 | manifest/HEAD/health 一致性 | 三者一致；不一致退出码非0 | 门禁 | 命令输出 |
| TC-755-O-04 | qc-service.sh 入库 | 仓库可见且有版本号 | 门禁 | 文件清单 |
| TC-755-O-05 | 运行噪声收敛 | get_metrics 是否计入 error_rate 有只读结论；该类 ERROR 消失/降 DEBUG；体积 <1,400,000 B | 日志+门禁 | 日志 + 体积门禁输出 |

> **真实回滚演练：需大师授权、不擅自动**。授权后判据=演练哈希一致+服务恢复 fail=0，记入 `docs/ROLLBACK-DRILL.md`。

### 7.3 出口标准
告警通道故障可断言且 cycle 可关联；部署清单三者一致；qc-service.sh 入库；运行噪声收敛且体积不退化。

---

## 8 v7.56.0 / v7.57.0 · 收尾两版

### 8.1 v7.56 智能化收尾（P0×0）

| ID | 任务 | 文件 | 依赖 | 人日 | FR |
|---|---|---|---|---|---|
| T-756-I1 | AI 降级口径与请求耗时联动 | `backend/metrics.py`、`tests/test_ai_metrics_756.py` | 7.55 出口 | 2.0 | I01 |
| T-756-Q6 | 验收 + 回写 | `docs/ACCEPTANCE-v7.56.md` | 全部 | 0.5 | — |

**7.56 合计：约 2.5 人日**（PRD 估 3–5；低 0.5–2.5，仅 1 条 FR；**建议大师并入 7.55 或作补丁**，不为凑版数注水）。

| TC | 用例 | 预期 | 证据形态 |
|---|---|---|---|
| TC-756-I-01 | AI 降级口径回归 | `test_ai_fallback_633.py` 六组全绿；三字段齐全 | pytest 输出 |
| TC-756-I-02 | 两路径结构对拍 | LLM 失败与内置评分输出结构一致（仅 fallback_reason 不同） | 对拍 diff |
| TC-756-I-03 | `/metrics` AI 请求级耗时 P95 | 指标可见 | `curl /metrics` 输出 |

### 8.2 v7.57 安全与收官（P0×1）

| ID | 任务 | 文件 | 依赖 | 人日 | FR |
|---|---|---|---|---|---|
| T-757-S1 | 第二弱口令暴露面评估（只读，不改密码） | `tests/test_keyview_exposure_757.py`、评估记录 | 7.56 出口 | 1.5 | S01 |
| T-757-Q1 | 七道流程文档回写 + 最终验收 | PRD / 五维评估 / 两计划 / 测试报告 / CHANGELOG / HANDOVER | 全部 | 1.5 | Q01 |
| T-757-Q7 | 最终全量门禁 + 双机冒烟 | `reports/final-757/` | 全部 | 0.8 | — |

**7.57 合计：约 3.8 人日**（PRD 估 3–6；落在区间内）。

| TC | 用例 | 预期 | 证据形态 |
|---|---|---|---|
| TC-757-S-01 | guest 触达密钥查看功能 | 未授权返回 401/403 | pytest 输出 |
| TC-757-S-02 | 日志脱敏 | 全文 grep 不到 webhook_url/口令明文 | 扫描输出 |
| TC-757-Q-01 | 七道文档齐全 | PRD/EVAL×5/DEV&TEST/测试报告/回写/验收全在 | 文件清单 |
| **TC-757-Q-02** | **双机冒烟版本一致** | **Windows 与 ubuntu health 同版本、openapi 路由数一致** | **两次 health 输出** |

> **改密：需大师授权、不擅自动**；本版只做只读评估。

---

## 9 验收命令集

```bash
# 全量门禁（每版出口必跑）
bash scripts/local-ci-gate.sh
python scripts/five_dim_audit.py --md docs/QUALITY-AUDIT-v7.X.md

# 版本一致性（含文档真值 FR-750-D01）
python scripts/bump_version.py --check

# 测试（CI 同口径）
PYTHONPATH= <venv>/python -m pytest tests/ -q -m "not e2e and not network"
PYTHONPATH= <venv>/python -m pytest tests/ -m e2e -q          # 环境就绪后
node frontend/scripts/check-templates.js
node frontend/scripts/check-setup-exposure.js    # 7.52 新建

# 本轮新增门禁/探针（新建项已标注）
python scripts/check_diff_coverage.py --cov coverage.json --diff-file changes.diff   # 7.53 接线
bash scripts/ci/gate-report-metadata.sh <report>                                    # 7.53 新建
pytest -q tests/test_perf_request_slo.py                                            # 7.50 新建
pytest -q tests/test_architecture_boundary.py                                       # 7.52 新建
pytest -q tests/test_gate_effectiveness.py                                          # 7.53 新建
pytest -q tests/test_a11y_keyboard_750.py                                           # 7.54 新建

# 前端构建
cd frontend && npm run build && cd .. && bash scripts/ci/gate-dist-sync.sh

# 性能 / 部署 / 运维
python scripts/report_bundle_size.py --gate
bash scripts/ci/gate-perf.sh
bash scripts/deploy-smoke.sh --base http://127.0.0.1:8000
curl -s http://127.0.0.1:8000/api/health

# 回滚真实性（需大师授权；未授权只跑只读一致性校验）
bash scripts/rollback.sh
python scripts/rollback_drill.py
```

> 所有命令的实际输出必须归档到 `reports/` 或 `docs/ACCEPTANCE-v7.X.md`，口头"跑过了"不作数。

---

## 10 依赖链与并行

- **串行硬链**：`T-PF-0-*` → `7.50 出口` → `7.51` → … → `7.57`（阶段门不可跳过；P0 未过不后延）。
- **版内可并行**：7.50 的 D1 与 O1/O2/E1 独立；7.51 的 U1 与 E1/E2/E3 独立；7.52 的 A2/A3/A4/D1 与 A1 独立；7.54 各 FR 相互独立；7.55 O3 与 O1/O2 独立。
- **关键路径**：7.50 的 O1（告警送达取证，依赖测试 webhook 授权 O-Q1）→ O2 → 阶段门；该路径延期会顺延全轮。
- **外部依赖**：测试 webhook（O-Q1）、数据补数责任方与 12 月数据（O-Q4）、WCAG 审计窗口（O-Q5）、浏览器 runner 环境（T-753-T4）、回滚演练授权窗口（T-755-O2）——需在 T0 或对应版本启动前确认。
- **边界防双改**（PRD §6.3）：告警归 ops、stale 消费归 backend/UI、慢请求"后端提速 vs 前端等待体验"判据分离，编排时不得把同一 FR 派给两个角色。

---

## 11 FR ↔ TC 追溯矩阵（完整编号，与 PRD §5 严格对齐）

| 版本 | FR 完整编号（PRD §5） | TC 前缀 | 覆盖 |
|---|---|---|---|
| 7.50 | FR-750-O01 / FR-750-O02 / FR-750-D01 / FR-750-E01 | TC-750-O-* / D-* / E-* | 4 FR → 10 TC |
| 7.51 | FR-751-E01 / FR-751-E02 / FR-751-U01 / FR-751-E03 / FR-751-I01 | TC-751-E-* / U-* / I-* | 5 FR → 10 TC |
| 7.52 | FR-752-A01 / FR-752-A02 / FR-752-A03 / FR-752-A04 / FR-752-D01 | TC-752-A-* / D-* | 5 FR → 9 TC |
| 7.53 | FR-753-T01 / FR-753-T02 / FR-753-T03 / FR-753-T04 / FR-753-T05 / FR-753-T06 | TC-753-T-* | 6 FR → 7 TC |
| 7.54 | FR-754-U01 / FR-754-U02 / FR-754-V01 / FR-754-D01 / FR-754-V02 / FR-754-U03 / FR-754-U04 | TC-754-U-* / V-* / D-* | 7 FR → 7 TC |
| 7.55 | FR-755-O01 / FR-755-O02 / FR-755-O03 | TC-755-O-* | 3 FR → 5 TC |
| 7.56 | FR-756-I01 | TC-756-I-* | 1 FR → 3 TC |
| 7.57 | FR-757-S01 / Q01 | TC-757-S-* / Q-* | 2 FR → 4 TC |
| **合计** | **33 FR** | **TC-750…757** | **33 FR → 55 TC** |

> 上表 WBS 章节中的 `O01`/`E01` 等为该版本内简称（如 7.50 的 `O01` = `FR-750-O01`），本矩阵给出完整编号锚点。
> 完整映射在验收时逐条落到 `docs/ACCEPTANCE-v7.X.md` 的 FR–TC 对照表；未覆盖 FR 不得宣称完成。

---

## 12 风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| 告警送达根因未最终定论（H1/H2/H3 强推断） | 修 webhook 仍可能因冷却期/双源继续送达 0 | 受控测试 webhook 或 mock 单测取证；修后连观 12 轮 sent>0→0 坐实冷却期（O-Q1） |
| correction 归因未证实（推断共享阻塞） | 改错端点逻辑 | 先上 phase 日志（E03）或压测证实，根因未证实前不改 correction 端点 |
| 请求级门禁 CI 抖动（限流/Proactor/上游延迟） | 门禁变随机红 | 只断言 warm 态 + 固定采集条件，冷/降级态单列 |
| preview 单飞 key 漏 user | 越权 | QA 跨用户断言（TC-751-E-04） |
| 41 组件全量纳入门禁致 CI 突变红 | 阻塞发布 | 先 WARN 一版再 FAIL（O-Q2） |
| C1 自动发现暴露真实缺口撞 15KB 余量 | 与"暂不分包"冲突 | PRD 预置取舍规则（O-Q8）；只登记"待接入"不硬补入口 |
| e2e 浏览器不可用 | 体验 FR 无证据 / 假红灯 | 新 FR 一律静态/Node 探针；浏览器项降补充证据；ENV_FAIL 分级 |
| 增量覆盖率阈值/metadata 口径未拍板 | T01/T02 判据无法定型 | O-Q3 拍板后再开工；默认建议 ≥70% + sidecar/junitxml 双写 |
| 补数责任方不明 | 数据落后持续存在 | O-Q4 定责任方；本轮只做可见可追，补数另立项 |
| 改密码 / 真实回滚演练 | 破坏性不可逆 | 标注"需大师授权、不擅自动"，仅只读评估与清单校验 |
| 文档数字/口径反复漂移 | 对外报告不可信 | 单一来源 + FR-750-D01 消除手写标注 + 每版工序7回写 |

---

## 13 待大师拍板（与 PRD §8 一致）

| # | 事项 | 计划侧影响 |
|---|---|---|
| O-Q1 | 测试 webhook 来源 / 是否用 mock 取证 | 决定 T0 与 T-750-O1 判据取证方式，阻塞 7.50 关键路径 |
| O-Q2 | 41 组件一次性纳入门禁还是先 WARN | 决定 T-752-A1 转 FAIL 的时点 |
| O-Q3 | 增量覆盖率阈值与报告格式 | 决定 T-753-T01/T02 达标线 |
| O-Q4 | 补数是否立项、责任管道 | 决定 T-PF-0-4 与 FR-754-D01 的责任边界 |
| O-Q5 | WCAG 审计窗口 | 决定 FR-754-V01 是否提 P0、是否提前排期 |
| O-Q6 | 分层反向依赖力度 | 决定 T-752-A2 是否扩展为全量下沉 |
| O-Q7 | 八版发版节奏 / 7.56 是否并入邻版 | 决定验收文档按版发还是成组发、是否撤销 7.56 |
| O-Q8 | 分包触发线 | 决定 T-752-A3 达标线与未来分包启动条件 |
| O-Q9 | 第二弱口令是否纳入本轮 | 决定 T-757-S1 是否只评估不改（建议） |

---

## 14 执行记录（工序 7 回写位）

> 本节省留空，**在大师正式授权并执行后**按真实数据回写：实际人日与偏差原因、失败用例与修复、门禁实测输出路径、未完成项与授权结论。**未授权前写任何「已完成」都视为违规**。

| 版 | 计划人日 | 实际人日 | 偏差原因 | 门禁实测 | 未完成 / 授权 |
|---|---|---|---|---|---|
| T0 | 2.2 | 部分执行（基线全量挂起已停，改用成员自验证+出口验证） | 本地全量测试 16min 挂起，CI 同口径 8min | 主理人独立出口 24 passed | 全量基线未跑完，如实记录 |
| 7.50 | 11.3 | 完成（4 条 P0 全达成） | 告警送达按 mock 取证、文档真值按动态引用、E01 阈值待 POC | 新增 24 passed；bump_version --check 5 源一致；负向注入 3 组改坏即红 | README:303 漂移登记 7.53；E01 超标交 7.51；未 bump/发版 |
| 7.51 | 11.6 | 完成（5 FR 全达成，含 1 集成缺陷修复） | 阈值待 POC、correction 根因未证实、守护线程超时不强杀 | 新增 31 passed；52 回归；模板编译 failed=0；4 负向改坏即红 | warm 值待部署取证；未 bump/发版 |
| 7.52 | 9.1 | 完成（5 FR 全达成，2 处基线偏差已裁定） | 42vs41 与 StatePanel 指纹均 7.51 遗留、本版校准；dist-sync 环境卡住用轻量检查替代 | 新增 36 passed；setup-exposure 42/41 WARN29 failed0；五维 100.0；2 条真负向改坏即红 | A01 29 条 WARN 留痕待 7.53 评估；未 bump/发版 |
| 7.53 | 8.7 | 完成（6 FR 全达成；纠正 16% 卡点误判） | T06 依赖本机验证非 CI；A01 29 WARN 未转 FAIL | 新增 19 passed+20 回归；真实 metadata gate 6 项 PASS；T01/T02 负向改坏即红 | T04 阻塞开关未动（待授权）；未 bump/发版 |
| 7.54 | 11.1 | 完成（7 FR 全达成；4 处跨版本回归/基线纠偏 + 1 次 flaky 观察） | 7.51 等待反馈被破坏、首屏超限 14,961B→1,399,973B、4 组件指纹漂移 REGEN、node_modules 版本漂移；WARN 线未达(余量 27B) | 新增 32 passed；跨版本 142 passed；模板 failed=0；3 组负向改坏即红；预算 7 passed | 浏览器实跑降级（Node 探针）；U04 保持 continue-on-error；未 bump/发版 |
| 7.55 | 5.6 | 完成（3 FR 全达成；两 ops 成员并行插曲已核对） | O02 on-box 实测不可得（用夹具）、真实回滚演练待授权、O03 app.log 实测未复现 | 新增 18 passed；跨版本 160 passed；版本/模板/预算门禁全过 | 真实回滚演练未授权；未 bump/发版 |
| 7.56 | 2.5 | 完成（1 FR 达成；主理人抓到测试双因污染并修正） | 四态矩阵用例失败（缓存短路 + 模型禁用持久化）、首屏预算口径不一致（1,373,977 vs 1,399,973 裁定以源码求和为准）、既有 `test_perf_request_slo.py` 解包方向写反（唯一例外授权修） | 新增 14 passed；跨版本 175 passed（24 文件）；slo 12 passed；ai_fallback_633 5 passed | AI 请求 P95 为进程内 deque（无跨进程抓取验证）；未连真实 LLM；未 bump/发版 |
| 7.57 | 3.8 | 完成（2 FR 达成；S01 判据② 有条件达成、R3 由主理人补登记闭环） | 判据② 非零命中（72 行启动横幅属既有接受）；无运行实例用真实依赖链 TestClient；计划拟定文件名 `test_keyview_exposure_757.py` 实落 `test_security_757.py`；改密未做待授权 | 新增 20 passed；安全三件套 109 passed；终局 28 文件 289 passed；版本/模板/预算门禁全过 | 改密/配强口令待大师授权；R1/R4/R5/R7 建议未实施；未 bump/发版 |
| **合计** | **65.9**（含 T0） | **八版执行完毕（33/33 FR 达成，9 条带降级/待授权标注）** | 详见 PRD §12.2 评估假设修订记录（13 条） | 逐版出口验证至少 289 passed 终局回归 | 全部破坏性动作未做，待大师确认 |

> **计划 ↔ PRD 人日偏差（如实上报）**：PRD §7 粗估 **68–112 人日**，本计划细化后合计 **65.9 人日**（T0 2.2 + 八版 63.7），**低于下限 2.1 人日**。原因是多个版本复用既有基线（缓存 `cache.py`、门禁接入方式、静态探针框架），且告警送达/补数/回滚演练按「授权后可取证/可降级」估时而非硬做。**若大师不授权相关项、或要求全量下沉/真实演练/本轮分包，总额将上浮回到区间内**。此为估算偏差，如实记录，不修改 PRD 原数字。

---

**文档结束｜v7.50–v7.57 执行完毕（v7.57.5 已发版上线，CI run 50766791463 success，双端 7.57.5 ok）｜待大师人工确认**
