# 服务等级目标（SLO）— v7.49 / FR-PF-O02

> 状态：v7.49 建立（2026-12-17）。本项目是**本地/内网运行的 A 股量化工作台**，非公网 SaaS；SLO 按内网工具口径设定，不照搬公网 99.99%。

## 1 可用性 SLO

| 指标 | 目标 | 测量 | 数据源 |
|---|---|---|---|
| `/api/health` 可用率 | ≥ 99%（按每日探测） | 探测成功 / 总探测 | `deploy-smoke.sh --base` 定时结果 |
| health `fail` 项 | **= 0**（硬门槛） | `run_checks` 输出 | `/api/health` `ok/warn/fail` |
| health `warn` 项 | 目标 0；当前 1（弱口令，见 §3） | 同上 | 同上 |

## 2 错误预算

- 月度错误预算 = (1 − 0.99) × 月度探测次数。
- 触发：单日 fail>0 即告警；连续 2 日 fail>0 或月度预算耗尽 → 停止功能迭代，优先修复。
- 告警载体：飞书 Webhook（`FEISHU_WEBHOOK_URL`，可选）+ 日志结构化事件。

## 3 当前偏差（如实记录，不粉饰）

| 项 | 现状 | 处置 |
|---|---|---|
| health warn=1 | 默认弱口令 `guest/guest`（`DEV-HANDOVER.md:585`） | **改密属大师拍板的不可逆操作**，学徒不擅改；在当前 SLO 中标为「已知接受风险」，待大师授权后归零 |
| `pipeline_status.py` 口令历史 | 曾进仓库历史 | v7.42 已源码外置到 `scripts/gitlab/.pipeline.env`（gitignore）；历史不回溯改密 |

## 4 与门禁的关系

- SLO 的 fail 项对应 `checks.run_checks`（`backend/main_new.py:142`），发布前 health fail=0 是硬门槛。
- DORA 变更失败率见 `docs/DORA.md`。
