# 验收 v7.54.0 · 体验一致性

- **状态**：执行记录（工序 6-7 实况）。基线 7.49.0；本版为规划标号 v7.54.0 的开发成果，**未 bump/发版/打 tag**。
- **日期**：2026-12-18
- **FR 范围**：FR-754-U01 / U02 / V01 / V02 / U03 / U04（6 条前端，P1/P2）+ FR-754-D01（后端，P1）共 7 条

## 1 交付清单

| FR | 实现 | 测试 | 证据 |
|---|---|---|---|
| U01 降级 reason 可见 | `frontend/js/degraded-copy.js`（文案表）、`core.js`/`watchlist/realtime.js`/`merrill.js`/`portfolio.js` 接文案表；`REALTIME_DEGRADED_TEXT` 改运行期读取 | `tests/test_degraded_copy_754.py`（6 例） | `run-754-ui.log` |
| U02 四态文案统一表 | `frontend/js/state-copy.js`（5 态×5 语单一来源）、删页面级 xxxErrorText/researchEmptyText | `tests/test_state_copy_754.py`（5 例） | 同上 |
| V01 14 套主题键盘可达 | `tests/test_a11y_keyboard_750.py` + `tests/a11y_keyboard_probe.js`（Node 探针，无浏览器） | 4 例 | 同上 |
| V02 空间效率静态审计 | `tests/test_ui_space_audit_754.py` + `tests/space_probe.js`；输出 `reports/ui-audit/space-latest.json` | 3 例 | 同上 |
| U03 命令面板发现性 | 搜索框 placeholder/aria-label 含 Ctrl+K；runCommand 分支 | `tests/test_command_discoverability_754.py`（5 例） | 同上 |
| U04 移动端冒烟常态化 | `.github/workflows/ci.yml` 新增 mobile-smoke job（M-01~M-08，continue-on-error: true） | `tests/test_ci_mobile_smoke_754.py`（3 例） | 同上 |
| D01 数据新鲜度 API 闭环 | `backend/reliability/heal.py`（`stale_contract`/`timing_signal_contract`/`api_freshness_payload`）、`api/v1/views.py`、`api/v1/focus.py` 透传 `freshness` | `tests/test_stale_api_754.py`（6 例） | `run-754-backend.log` |

> D01 契约与 7.50 O02 同源（`status_summary`/`latest_date`/`stale_zombie_report` reason 逐字复用），字段：`freshness.holdings.{stale,as_of,reason}`、`freshness.timing_signal.{stale,as_of,reason,empty,code}`。

## 2 先红后绿 + 负向"改坏即红"

- 后端 D01：RED 6 failed（KeyError 'freshness' ×5 + AttributeError stale_contract ×1）→ GREEN **6 passed**；对拍 diff：`before={'stale': True, 'as_of': '2026-10-20', 'reason': ...}` → `after={'stale': False, 'as_of': '2026-12-18', 'reason': None}`。
- 前端 U/V：RED 20 failed/5 passed → GREEN 26 passed；负向注入实跑：
  - 移除 `focus-visible` → 1 failed/3 passed（a11y）
  - 注入 `min-height:280px` → 1 failed/2 passed（`space-latest.json` stretch 1.4）
  - 删 `state.degraded.title` → 1 failed/4 passed

## 3 主理人独立出口验证（2026-12-18）

```
# 7.54 全部新增测试
tests/test_stale_api_754.py 6 + test_a11y_keyboard_750.py 4 + test_ui_space_audit_754.py 3
+ test_command_discoverability_754.py 5 + test_ci_mobile_smoke_754.py 3
+ test_degraded_copy_754.py 6 + test_state_copy_754.py 5 = 32 passed

# 7.50–7.54 全量跨版本回归（20 个测试文件）
142 passed in 36.80s

# 模板编译 / 版本门禁
node frontend/scripts/check-templates.js → checked=9 failed=0
bump_version.py --check → 5 类来源一致（APP_VERSION 7.49.0）
```

## 4 判据逐条落定

| FR | 判据 | 结果 |
|---|---|---|
| U01 | reason/来源/截至时间三要素 / 5 端点文案逐字一致 / 无裸字符串 | 达成（5 语表 + 机器码，DOM 三要素断言；freshness 字段对齐） |
| U02 | 5 态×5 语单一表 / 10 页扫描 100% / 零游离 / REGEN 过 | 达成（页面级覆盖删除；golden 重建经留痕） |
| V01 | 14×4 矩阵全绿 / 注入移除 focus-visible 必红 / 不依赖 Chromium | 达成（outline 非 none、焦点环 ≥3.1:1、目标 ≥24px、sticky 56px 不遮挡） |
| V02 | `space-latest.json` 拉伸率≤1.2、无效空白卡 0 / 280px 注入必红 | 达成（stretch 0.36、blank 0/282） |
| U03 | DOM 断言含 Ctrl+K / 门禁 6 全过 / 4 主路径抽查 | 达成 |
| U04 | CI 有 mobile-smoke job / 保持 continue-on-error / 观察两版 | 达成（job 已加，开关未去——转阻塞需授权） |
| D01 | stale:true+as_of / 对拍 true→false / 择时缺失空态 | 达成（`TIMING_SIGNAL_MISSING` code + empty 字段） |

## 5 本轮跨版本回归 / 基线纠偏（主理人独立验证抓到，如实记录）

1. **7.51 等待反馈被破坏（4+1 FAILED）**：7.54 改 state-panel 后 7.51 `test_wait_feedback_751.py` 探针 HTML 渲成 `<!---->`（空注释），主理人跨版本回归抓到 → 已修复，9 passed 恢复。
2. **首屏预算超限**：7.54 初版把首屏源码推到 **1,414,961 B**（超 14,961 B，门禁红）→ 按 FR-752-A03 懒加载纪律收口：`state-copy.js`/`degraded-copy.js` 改嵌套动态 import()、locale 五语包恢复不抄 key、core/realtime/lifecycle 改运行期懒读、去掉 4 组件冗余 `:desc` 默认属性（默认描述由 state-panel-core 解析，非误删）→ 终态 **1,399,973 B / 107 文件**（预算 1,400,000，**余量 27 B**），实施路径 1,414,961 → 1,404,480 → 1,400,736 → 1,399,973。
3. **4 组件指纹漂移**：压预算改动 AiPage/ResearchPage/ShorttermPage/SystemPage 模板后 golden 未同步 → 按 A04 流程 `QC_PARITY_REGEN=1` 重建这 4 项（留痕原因：7.54 预算收尾），复跑 22 passed。
4. **一次观察到可疑 flaky**：某次 20 文件合跑中 `test_gate_effectiveness.py::test_t02_delete_any_field_red_then_green` 失败一次；单独跑 1 passed、整体重跑 142 passed 未复现。**如实登记为观察项，未定性为缺陷**；如再复现需查命名冲突/临时目录。
5. **node_modules 版本漂移**：SSR 探针出现空渲染，定位为 node_modules 内 vue / @vue/server-renderer / @vue/compiler-dom 版本不一致（3.5.48 vs 3.5.42），成员临时对齐到 3.5.42；未改 package.json/package-lock 版本声明（环境债，登记后续统一）。

## 6 遗留 / 降级（如实）

- **首屏 WARN 线 1,395,000 未达**：终态 1,399,973 仍在 WARN 线上方 4,973 B，余量仅 27 B。已留痕「下次加任何首屏静态代码前必须先走懒加载」，分包触发线（余量<5KB）持续生效。
- **浏览器实跑降级**：V01 键盘可达 / V02 空间审计 / U04 移动冒烟以 Node 探针 + 静态 DOM 断言验收（Chromium 环境不可用）；未做真实浏览器截图；U04 job 保持 continue-on-error。
- **D01 对拍用临时数据目录**：以 `freshness.record_update` 真写临时 DATA_DIR 模拟刷新，未做线上真实刷新（禁止补数/重启）。
- 未发版/未 bump/未打 tag/未改密/未部署/未重启/未补数。

## 7 出口结论

7 条 FR 全部达成，主理人独立复验 **32 passed（本版新增）+ 142 passed（跨版本回归）+ 模板编译 failed=0 + 版本门禁通过**，**7.54 出口通过，可进入 7.55**。
