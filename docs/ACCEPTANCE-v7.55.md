# 验收 v7.55.0 · 运维韧性

- **状态**：执行记录（工序 6-7 实况）。基线 7.49.0；本版为规划标号 v7.55.0 的开发成果，**未 bump/发版/打 tag**。
- **日期**：2026-12-18
- **FR 范围**：FR-755-O01（P1）/ O02（P1）/ O03（P2）—— 3 条

## 1 交付清单

| FR | 实现 | 测试 | 证据 |
|---|---|---|---|
| O01 告警通道自观测 + cycle_id | `backend/reliability/alerts.py`（212→348 行：`cycle_id`、通道故障判定+事件、`channel_state`/`reset_channel_state`、阈值 `ALERT_CHANNEL_FAILURE_ROUNDS=3` / `ALERT_CHANNEL_FAILURE_SECONDS=24*3600`）、`heal.py`（432→443：run_cycle 生成/透传 cycle_id）、`scheduler/_core_health.py`（290：detail 带 cycle_id） | `tests/test_alert_channel_755.py`（5 例） | `run-755-ops.log` |
| O02 部署清单/回滚资产一致性 | `scripts/verify_deploy_manifest.py`（新建，只读，退出码 0/1/2）、`scripts/qc-service.sh`（新建，入库版本化，`QC_SERVICE_VERSION="1.0.0"`）、`docs/OPS-CONSISTENCY-v7.55.md`（只读核对结论） | `tests/test_deploy_manifest_755.py`（6 例） | 同上 |
| O03 运行噪声收敛 + 体积守住 | `backend/reliability/loop_noise.py`（新建 118 行：Proactor 10054 loop handler + logging filter）、`checks.py`（启动安装）、`ai_eval/_history.py`（277 行：get_auto_config 缺文件单行 WARNING 无堆栈，损坏仍保留 exception） | `tests/test_runtime_noise_755.py`（7 例） | 同上 |

## 2 先红后绿 + 负向"改坏即红"

- RED（改前）：`pytest tests/test_*755*.py` → **16 failed, 2 passed**（2 passed 为既有行为锁定：损坏 JSON 保留 exception、历史缺失文件无 ERROR）
- GREEN（改后）：**18 passed**（10.83s）
- 负向注入：
  - INJ-1（O01 24h 阈值改坏：`ALERT_CHANNEL_FAILURE_SECONDS = 10**9`）→ `test_channel_fault_after_24h_zero_delivery` FAILED（1 failed, 3 passed）→ 还原后绿
  - 其余注入（轮次阈值 / cycle_id 透传 / O02 三方一致 / O03 缺文件/Proactor/install）由 7.55 测试自身断言覆盖（其中对 `alerts.py` 的临时注入已逐字还原：实测 `ALERT_CHANNEL_FAILURE_ROUNDS = 3`、`ALERT_CHANNEL_FAILURE_SECONDS = 24 * 3600`，无 INJECTED 残留）

## 3 主理人独立出口验证（2026-12-18）

```
# 7.55 新增测试
$ pytest tests/test_alert_channel_755.py tests/test_deploy_manifest_755.py tests/test_runtime_noise_755.py -q
18 passed in 35.51s

# 7.50–7.55 全量跨版本回归（23 个测试文件）
160 passed in 115.70s

# 门禁
bump_version.py --check → 5 类来源一致（APP_VERSION 7.49.0）
check-templates.js → checked=9 failed=0
首屏预算 → 107 文件 / 1,399,973 B（未变，<1,400,000）
```

## 4 判据逐条落定

| FR | 判据 | 结果 |
|---|---|---|
| O01 | ①mock「分级>0 且送达=0 持续」触发「告警通道故障」事件；②同轮日志含相同 `cycle_id` 可 grep 关联 | 达成（连续 3 轮 或 首轮零送达起 24h 任一满足 → `告警通道故障` 事件：`logger.critical` + `event_delivery_log` channel=alert_channel_fault；成功送达一次清零窗口；`run_cycle` 生成并返回 cycle_id，[heal]/[alerts]/scheduler detail 均带） |
| O02 | ①只读脚本输出 manifest.git_commit↔HEAD↔/api/health version，一致退出 0、不一致非 0；②qc-service.sh 在仓库可见有版本号 | 达成（`verify_deploy_manifest.py`：一致 exit 0 / 不一致 exit 1 / 缺文件 exit 2；`scripts/qc-service.sh` 入库，`QC_SERVICE_VERSION="1.0.0"`，`--version` 可执行、`bash -n` 通过） |
| O03 | ①`get_metrics()` 是否计入回调异常有只读结论；②该类 ERROR 消失/降 DEBUG 且不影响真实错误；③首屏 <1,400,000 B | 达成（**结论：error_rate 只统计 HTTP 5xx（中间件 record_request），事件循环回调异常不经中间件，不计入**；loop handler 降 DEBUG + ProactorNoiseFilter 丢弃同形记录，真实错误仍原 handler；`get_auto_config` 缺文件单行 WARNING 无堆栈；预算 1,399,973 B 未变） |

## 5 遗留 / 降级（如实）

1. **O02 on-box 实测不可得**：本机是开发机，无 `DEPLOY_MANIFEST.json`、无运行中 `/api/health` 实例，默认参数运行返回 exit 2「部署清单不存在」；一致/不一致判定用临时 git 仓库 + 清单/health 快照夹具实跑（6 例）。未连接远端、未改远端 `~/bin/qc-service.sh`。
2. **真实回滚演练未执行（需大师授权）**：未生成 `docs/ROLLBACK-DRILL.md`、未执行 rollback.sh；历史回滚锚点记载（6a1b1ae5 等）按边界不改，只在 `docs/OPS-CONSISTENCY-v7.55.md` 给只读核对结论（dev HEAD=f01f75f5…，APP_VERSION=7.49.0）。
3. **O03 的 app.log 实测未复现**：本机无运行服务/无该类真实日志，结论由 loop handler + logging filter 单测 + get_metrics 只读口径锁定；生产 app.log 实测需下次运行观察。
4. **执行插曲**：7.55 期间原 ops-engineer 与后起的 ops-engineer-2 曾并行处理同一任务（ops-engineer-2 仅对 `tests/test_alert_channel_755.py` 的 `_fault_events` 做可选 cycle_id 作用域加固，未覆盖他人内容；其临时注入改坏 `alerts.py` 后已逐字还原，主理人 grep 复核无常量残留）。最终以现盘为准：18 passed + 160 passed。

## 6 出口结论

3 条 FR 全部达成，主理人独立复验 **18 passed（本版）+ 160 passed（跨版本回归）+ 门禁全过（版本/模板/预算）**，**7.55 出口通过，可进入 7.56**。未发版/未 bump/未打 tag/未改密/未部署/未重启/未补数。
