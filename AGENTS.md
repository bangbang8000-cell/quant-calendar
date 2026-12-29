# AGENTS.md

> 给在本仓库工作的 AI 编码助手（Claude Code / Codex / Cursor / 其他 Agent）的入口说明。
> **这里只放"必须知道"和"去哪里查"，不重复细节**。人类开发者同样适用。

## 1. 这是什么

**量化选股日历（Quant Calendar）** —— A 股行情 + 策略 + 回测 + 短线复盘的一体化 Web 应用。
FastAPI 后端 + Vue 3 SPA 前端（`dist` 入库，部署免 Node）。

当前版本 **v7.58.2**（WS 4401 握手鉴权修复；`backend/main_new.py` 的 `APP_VERSION` 是唯一事实源）。

## 2. 开工前必读（按顺序，共约 20 分钟）

| 顺序 | 文件 | 为什么 |
|---|---|---|
| 1 | [README.md](README.md) | 功能地图、架构、仓库结构、API 速览 |
| 2 | **[docs/DEV-HANDOVER.md](docs/DEV-HANDOVER.md)** | **怎么做**：环境 / 分层 / 新增功能域 13 步 / 17 道门禁 / 11 个坑 |
| 3 | [docs/HANDOVER.md](docs/HANDOVER.md) | **做过什么**：版本历史流水，找"这功能之前有没有做过" |
| 4 | 相关 `docs/PRD-*` / `EVAL-*` / `DEV&TEST-PLAN-*` | 当前任务的判据来源 |

**关键顺序**：需求 → 评估（EVAL）→ PRD → 开发&测试计划 → 编码 → 门禁 → 部署验收。
跳过评估直接写代码，本项目的返工率是 100%。

## 3. 环境（两台机器，别搞混）

| | Windows 开发机 | ubuntu 部署机 |
|---|---|---|
| 代码位置 | `D:/MyCoding/QuantCalendar/quant-calendar-{dev,ops}` | `~/dsh-workspace/quant-calendar-{dev,ops}` |
| Python | 3.13.3（`.venv`） | 3.14.4（**系统 python，无 venv，PEP 668**） |
| 端口 | dev 8000 / ops 8001（视会话而定） | ops **8000** / dev **8001** |
| 网络 | GitLab 内网可达、GitHub 慢 | **GitLab 不可达**、GitHub 可连但 fetch 易超时 |

- 两台机器依赖版本都对齐 `requirements.lock`（按 Python 3.11 universal 编译，实测 3.13/3.14 均可装）。
- ubuntu 上装包：`pip install --break-system-packages`（PEP 668），源用清华镜像兜底。
- 跨机推代码走 `git bundle` + `scp/SFTP`，**不要指望在 ubuntu 上 `git fetch` 成功**（见 DEV-HANDOVER 坑 11）。

## 4. 目录地图（只列会改的）

```
backend/
├── main_new.py       入口 + APP_VERSION（版本号只在这里改，用 scripts/bump_version.py）
├── cache.py          统一缓存（namespace + 数据版本失效），新功能复用，不要自建缓存
├── data_sources/     四源热备（T1 核心禁 Fuyao，T1_FORBIDDEN 硬约束）
├── dwh/              DuckDB 面板（唯一允许 import vendor 的地方）
├── patterns/         v7.40 形态引擎（catalog→engine→context→service）
├── frames/           v7.41+ 信号框架（13 个算子 + service）
├── strength/         v7.42 RS 与趋势拐点
├── screen/           v7.43 选股向形态（VCP）
├── periods.py        日→周/月/季/年聚合（形态与框架共用）
└── api/v1/           REST 路由；新路由必须在 router.py 登记
frontend/
├── src/              Vue 3 源码（SFC）
├── js/               原生 JS 模块（charts.js / pattern-marks.js / app-logic.js …）
└── dist/             **入库**，改完源码必须重建并提交
tests/                pytest；前端断言用 *.test.js（node）
scripts/ci/           门禁脚本；scripts/bump_version.py 版本唯一入口
```

## 5. 铁律（违反了门禁会红，或线上会坏）

1. **版本号只通过 `python scripts/bump_version.py <x.y.z>` 改**。手改 `main_new.py` 会漏掉 README/HANDOVER/package.json，版本门禁直接红。
2. **改前端源码必须 `npm run build` 并提交 `frontend/dist`**。`gate:dist-sync` 会比对源码与产物。
3. **单文件上限**：py ≤ 700 行、`charts.js` ≤ 700 行、单文件内联 `style="` ≤ 5。超了就按职责拆（v7.40 因此把标注层拆成 `pattern-marks.js`）。
4. **新 class 必须在 `frontend/css` 有定义**，否则 `test_frontend_consistency` 红；不想加样式就写 `style.cssText`。
5. **pip 锁文件不要手写包名**：`TA-Lib` ≠ uv 归一化的 `ta-lib`，会让锁漂移门禁变红。改依赖 → `uv pip compile` 重生成。
6. **测试只 mock 外部边界**（网络/数据源/时钟），不要 mock 被测函数自身——那等于该路径零覆盖（v7.40 的真实事故）。
7. **中文文案禁词**：「保证 / 必涨 / 稳赚」；也不得把自研信号称作「同花顺 GS」。
8. **写解释性注释说明"为什么"**，不要写"改了什么"（git 已经记了）。

## 6. 常用命令

```bash
# 测试（Windows）
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/ -q -m "not e2e and not network"
# 单文件
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_pattern_engine.py -q

# 前端构建 + 产物入库
cd frontend && npm run build && cd .. && git add frontend/dist

# 版本 bump
python scripts/bump_version.py 7.41.0 && python scripts/bump_version.py --check

# 本地门禁
bash scripts/local-ci-gate.sh          # 全量
bash scripts/ci/gate-pattern-copy.sh   # 单个形态门禁

# 提交后（GitLab 触发 CI）
git push gitlab master && git push origin master
```

## 7. 出事了先看这里

| 症状 | 先查 |
|---|---|
| 页面某块整块消失、无报错 | DEV-HANDOVER 坑 1/2：模板引用未接线标识符 → Vue 静默丢子树 |
| 接口返回 `degraded: true` + `reason` | 看 reason 原文；v7.40 的 `from ..periods` 越界就是靠它抓到的 |
| CI 某个门禁红 | DEV-HANDOVER §4 的 17 道门禁表，按"修复动作"列处理 |
| 版本号对不上 | `python scripts/bump_version.py --check` 直接指出哪一类来源不一致 |
| 部署后功能没变 | 进程没重启 / dist 没重建 / bundle 里没有目标提交（坑 11） |

## 8. 当前状态（v7.40.0）

**已完成**：形态引擎 + 三级过滤 + 预计算缓存 + 主图标注；道氏/ATR/九转/Ichimoku/缺口/MTF；RS 与趋势拐点；缠论/谐波/SMC/VCP；研究模式四框架（默认关）。

**未完成，别当成已有能力**：
- 全市场日线灌入 DWH 与全量预计算脚本（当前只有接口级缓存）
- VCP 样本外回测（上线前必须补）
- SMC 术语人工一致性 ≥80%
- 九转 / Ichimoku 与券商软件逐根对拍、季/年线聚合口径比对

详见 PRD 的 §14.2 / §14.4 与 [docs/EVAL-7.40-K线形态与理论框架集成评估.md](docs/EVAL-7.40-K线形态与理论框架集成评估.md) §附录 C。
