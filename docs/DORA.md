# DORA 四指标 — v7.49 / FR-PF-O01

> 状态：v7.49 建立（2026-12-17）。四指标按本项目实际工具链定义口径，**指标数据由 CI 与部署日志记录，不在文档硬编码数值**（避免 v7.42 修掉的测试数漂移问题）。

| 指标 | 本项目定义 | 数据来源 |
|---|---|---|
| 部署频率 | 成功部署到 ops（8000）的次数 / 周 | 部署日志 `logs/start-*.log` + git 提交线 |
| 变更前置时间 | 从 commit 到该 commit 部署成功的时长 | `pipeline_status.py` 的 pipeline created_at + 部署时间 |
| 变更失败率 | 导致回滚或 health fail>0 的部署数 / 总部署数 | `scripts/rollback.sh` 调用记录 + health 日志 |
| 服务恢复时间 | 从故障发现到 health 恢复 fail=0 的时长 | `docs/RUNBOOK.md` 处置记录 + health 日志 |

## 采集方式（可复现）

```bash
# 部署频率 / 变更失败率：从 git 与回滚脚本日志统计
git log --since='7 days ago' --oneline | wc -l
# 变更前置时间：流水线状态（含各 job 时长）
python scripts/gitlab/pipeline_status.py --id <pipeline_id>
# 恢复时间：health 状态
curl -s http://127.0.0.1:8000/api/health
```

> 本项目为本地/内网工具，DORA 指标用于**自查趋势**，不对外承诺 SLA。对外口径由大师拍板。
