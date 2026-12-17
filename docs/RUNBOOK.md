# 运维手册 Runbook — v7.49 / FR-PF-O03

> 来源：本项目真实踩坑记录（`docs/DEV-HANDOVER.md` §坑1-11、`.workbuddy/memory/2026-12-14.md` / `2026-12-17.md`）。
> 覆盖四场景：端口占用 / CI 红 / 部署后功能没变 / 接口降级。逐步可执行。

## 场景 1：端口 8000/8001 被占用

**症状**：启动报 `startup_guard bind() 失败` 或服务起不来。
**排查**：
```bash
# Windows: 查端口占用
netstat -ano | findstr :8000
# ubuntu: 按端口定位 PID（最稳，别用 pgrep -f 相对路径——会匹配到 bash 自己）
ss -ltnp | awk '$4 ~ /:8000$/'
```
**处置**：停掉占用进程；本地 8001 可能被 WSL 里 `robot-autotest-deploy` 占用（非 QC，memory 已确认）。用 `qc-service.sh <dev|ops> restart` 标准化重启。

## 场景 2：GitLab CI 红

**先看 stage**：bootstrap / security / gate:unit / build 哪一段红。常见根因（memory 实测）：

| 红因 | 典型报错 | 修法 |
|---|---|---|
| lock 包名大小写 | `TA-Lib` ≠ uv 归一化 `ta-lib`，gate-lock-drift 红 | 用 `uv pip compile` 重生成 lock，别手写包名 |
| bandit B324 | 新增 `hashlib.sha1` | 改 `sha256` |
| 前端门禁 | js 超 700 行 / 内联 style>5 / 未定义 class | 按职责拆；新增 class 必须在 CSS 有定义；不想加样式用 `style.cssText` |
| 改了 charts.js 导出 | `ReferenceError`（test_performance / test_pro_charts 红） | 跑所有 require 它的测试，补 exports |
| 跨盘符假红灯 | `path is on mount 'C:', start on mount 'D:'` | Windows 本地特有，CI Linux 无；别误报为回归 |

**查流水线**：`python scripts/gitlab/pipeline_status.py --watch`（口令见 `scripts/gitlab/.pipeline.env`，已 gitignore）。

## 场景 3：部署后功能没变

**症状**：新版本已部署，页面/接口还是旧行为。
**三个高发根因**（DEV-HANDOVER 坑 5/11）：
1. 进程没重启（内存里还是旧模块）→ `qc-service.sh restart`；
2. 前端源码改了没重建 `frontend/dist` → `cd frontend && npm run build` + 提交 dist；
3. 跨机 bundle 在错误的仓库生成 → **bundle 必须在含目标提交的仓库里生成**（坑 11）。
**验证**：`curl /api/health` 看 version；页面硬刷新（Ctrl+Shift+R，PWA SW 首次需刷新才取新 index.html）。

## 场景 4：接口返回 `degraded: true`

**症状**：如 `/api/market/frames/*` 返回 `{"frames":{},"meta":{"degraded":true,"reason":"..."}}`。
**处置**：先看 `reason` 原文。v7.40 的真实案例是 `from ..periods` 越界导入（backend 非包），改为顶层导入即修。
**不要**：把 `_load` 整个 mock 掉来"通过测试"（坑 10 = 零覆盖）；只 mock 外部边界（数据源/网络/时钟）。

## 备份与回滚

- 回滚脚本：`scripts/rollback.sh`；演练脚本：`scripts/rollback_drill.py`。
- 演练记录见 `docs/ROLLBACK-DRILL.md`（若有真实演练数据）。
- 回滚锚点：每次部署前记录上一个可用 commit。
