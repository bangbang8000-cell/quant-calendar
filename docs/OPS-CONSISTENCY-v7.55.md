# 运维韧性只读核对记录 — v7.55（FR-755-O02 / O03）

> 本条为 **只读** 核对结论，不写远端、不改部署、不执行真实回滚演练（需大师授权）。
> 核对时间：2026-12-18；工作目录：`D:/MyCoding/QuantCalendar/quant-calendar-dev`

## 1. 部署清单 / 仓库 HEAD / /api/health 一致性（FR-755-O02）

**校验脚本**：`scripts/verify_deploy_manifest.py`（只读，退出码 0 一致 / 1 不一致 / 2 输入缺失或不可读）。

判定口径（三者一致）：
1. `DEPLOY_MANIFEST.json.git_commit` == `git -C <repo> rev-parse HEAD`
2. `DEPLOY_MANIFEST.json.version` == `backend/main_new.py::APP_VERSION` == `/api/health.version`

**当前本地事实（只读采集）**：

| 项 | 值 | 说明 |
|---|---|---|
| dev 仓 HEAD | `f01f75f56f9ac06a0ffa894aa4831e30dfe89cd6` | 当前开发仓实际 HEAD（提交 2026-12-18 10:59） |
| `APP_VERSION`（`backend/main_new.py:157`） | `7.49.0` | 版本单一来源；本轮未 bump |
| 本地 `DEPLOY_MANIFEST.json` | **不存在** | 本机是开发机、非部署目录；默认参数运行校验脚本会以退出码 2 给出 `[FAIL] 部署清单不存在` 明确结论 |

**结论**：
- 本地无法给出「三者一致」的 on-box 结论（本机无部署清单、无 `/api/health` 运行实例）——这是环境事实而非校验失败；
- 部署机（ops/dev）补齐方式：把 `--manifest <部署目录>/DEPLOY_MANIFEST.json` 与 `--repo <部署目录>/app`（或 `--health-url http://127.0.0.1:<port>/api/health`）传入脚本，退出码 0 即三者一致；
- **回滚锚点历史记载**：`docs/DEV&TEST-PLAN-7.42-7.49-*.md` / `docs/PRD-7.42-7.49-*.md` 记基线 `6a1b1ae5`，`PRD-7.50-7.57` §5.6 指出「本地 HEAD 实为 `1e910116`」；当前 dev 仓 HEAD 为 `f01f75f5`。属于不同时点的基线记录，**按授权边界不改历史锚点文档**；建议下次授权部署/回滚演练时以 `verify_deploy_manifest.py` 实测输出与新的 `DEPLOY_MANIFEST.json` 为唯一依据，统一锚点记录。
- **真实回滚演练**：未执行（需大师授权）；因此不生成 `docs/ROLLBACK-DRILL.md`，不宣称演练验收项。

## 2. `get_metrics()` error_rate 是否计入回调异常（FR-755-O03，只读结论）

- `backend/api/v1/system.py::get_metrics()` 的 `error_rate = 5xx请求数 / 总请求数`；数据来自 `record_request(status_code, elapsed_ms)`，仅由 HTTP 中间件在响应后调用（`backend/main_new.py:219-220`）。
- asyncio 事件循环回调异常（`_ProactorBasePipeTransport._call_connection_lost` 的 `ConnectionResetError [WinError 10054]`）不经过 HTTP 中间件，**不计入 `get_metrics().error_rate`**，也不计入 Prometheus `quant_error_rate`（`backend/metrics.py::_error_rate()` 同样只统计 `_statuses` 中 >=500 的 HTTP 状态码）。
- 结论有测试锁定：`tests/test_runtime_noise_755.py::test_get_metrics_error_rate_excludes_callback_exception`。
- 该噪声的降级处理：`backend/reliability/loop_noise.py`（loop exception handler → DEBUG；logging filter 丢弃同形记录），由 `reliability/checks.py::run_checks()` 启动时安装；真实错误仍走原 handler / 保留日志。

## 3. 首屏体积只读确认（FR-755-O03）

| 项 | 实测 | 预算 | 结论 |
|---|---|---|---|
| 首屏静态可达源码（`tests/test_bundle_budget_v534.py::_first_screen_source_files`） | **1,399,973 B**（107 文件） | 硬预算 1,400,000 B；WARN 线 1,395,000 B | 未退化（与改动前一致；处于 WARN 带但 < 硬预算） |
| `scripts/report_bundle_size.py` | dist 总量 2548.1KB，首屏业务 JS 866.9KB（gzip 239.1KB） | 阈值全过 | ✓ 全部体积阈值通过 |

本轮未改动 `frontend/*`（按授权边界），`tests/test_bundle_budget_v534.py` 7 passed。

## 4. 告警通道故障判定口径（FR-755-O01，供运维查用）

- 状态文件：`DATA_DIR/alert_channel_state.json`（`channel_state()` 只读快照）。
- 触发：单轮 `分级>0 且 送达=0` 连续 **3 轮** 或首轮零送达起持续 **24h**，任一满足 → `logger.critical` + `event_delivery_log` 记 `告警通道故障` 事件（channel=`alert_channel_fault`，`/api/alerts/history` 可查）。
- 成功送达一次即清零窗口。
- 每轮巡检 `cycle_id` 贯穿 `[heal]`、`[alerts]`、`scheduler` detail 日志，可 `grep cycle_id=<id>` 串联。
