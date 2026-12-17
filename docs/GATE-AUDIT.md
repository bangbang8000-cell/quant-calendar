# 门禁有效性审计（v7.42 / FR-PF-T05）

> 状态：v7.42 审计（2026-12-17）。方法：按项目「改坏即红」文化，抽查门禁是否真能拦住回归，而非只统计「跑过」。
> 背景：v7.40 两次事故（frames 越界导入、形态标注不显示）都是 CI 全绿但线上坏——门禁存在≠门禁有效。

## 1 已验证「改坏即红」的门禁

| 门禁 | 有效性证据 | 来源 |
|---|---|---|
| 形态标注接线 | 移除 `attachPatternLayer` 调用 → `test_kline_actually_triggers_pattern_layer` 立即红；恢复即绿 | memory/2026-12-14 §v7.40.1 |
| frames 真实加载路径 | 临时改回 `from ..periods` → daily/weekly 用例立即红并复现 `degraded` reason；恢复 4 绿 | memory/2026-12-14 §部署冒烟 |
| 顶层导入一致性（本版新增） | `test_import_style_742.py::test_gate_catches_injected_violation` 注入 `from ..periods` → 命中；当前源码 0 命中 | 本次实测 |
| 反 self-mock（本版新增） | `test_no_self_mock_742.py` 锁住「不得 mock frames.service._load 自身」+ 接线测试仍在 | 本次实测 |

## 2 静态核清（债表过时，代码已修）

| 门禁/债 | 核清结论 |
|---|---|
| 五维 C1 字符串包含误报 | **已修**（v7.12）：`five_dim_audit.py:114-210` 已是结构化比对；债表已更正 |
| 模块大小 allowlist 双源 | **已修**（v7.31.2）：`scripts/module_size_allowlist.py` 单一来源 |
| backtest.py 798 / factor_ic.py 707 待拆 | **前提消失**：实测 516 / 464 行，均 ≤700 |

## 3 门禁清单（17 道，来自 DEV-HANDOVER §4）

见 `docs/DEV-HANDOVER.md:381-403`。本版未删改任何既有门禁判据；新增 2 道（顶层导入一致性、反 self-mock）以测试文件形式纳入 `gate:unit`。

## 4 降级项

| FR | 结论 | 理由 |
|---|---|---|
| FR-PF-T03 契约测试新增 | 不新增 | 现有 `test_behavior_parity_630`（组件指纹）+ 各 API 契约测试 + `/docs` OpenAPI 已覆盖；通用路由↔前端对拍易误报，收益低于维护成本 |
| FR-PF-T04 e2e 补跑 | 降级 | 需浏览器环境；CI Linux 未配；`-m e2e` 4 条 deselected 保持，记录为覆盖缺口 |
| 逐门禁「改坏即红」全量审计 | 部分完成 | 17 道逐一注入回归成本极高；本版抽查 4 道高风险门禁（§1），其余以静态核清（§2）代替 |

## 5 结论

门禁体系可信度：**高**（关键路径门禁经「改坏即红」验证）；缺口集中在 e2e 覆盖（环境依赖，已降级记录）。
