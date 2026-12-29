# v7.58.2 测试计划：WS 4401 握手鉴权修复

| 项 | 内容 |
|---|---|
| 文档版本 | v1.1（执行完成 · 含发版与部署结果） |
| 日期 | 2026-12-29 |
| 对应 PRD | `docs/PRD-v7.58.2-WS4401握手鉴权修复.md` v1.0 |
| 对应开发计划 | `docs/DEV-PLAN-v7.58.2-WS4401握手鉴权修复.md` v1.0 |
| 对应评估 | `docs/EVAL-v7.58.2-WS4401握手鉴权修复评估.md` v1.0 |

## 1 测试范围与环境

- 单测：Windows dev `.venv`（Python 3.13）+ `uvicorn 0.56.0` + `websockets 13.1` + `starlette 1.10.0`；真实握手用例在 `127.0.0.1` 临时端口起 uvicorn 线程（仅回环，非外网）。
- 复现脚本：`reports/v7.58.2/repro_ws_4401.py`（仅挂载 `market_ws.router` + `/api` 前缀，与生产同构）。
- 发版/部署：GitLab 流水线、GitHub Actions、ubuntu 生产（ops :8000 / dev :8001）。

## 2 准入 / 退出准则

- 准入：EVAL / PRD / 本计划齐备；基线核验通过（dev/ops/三端 `c2721b68`，生产 7.58.1）；修前复现已留证。
- 退出：A/B/C 组全绿，D 组发版部署完成；全量回归 0 failed；四份文档回写完毕。

## 3 用例表

| TC | 优先级 | 名称 | 注入方式 / 夹具 | 期望（可判定） | 证据形态 |
|---|---|---|---|---|---|
| TC-7582-A01 | P0 | 修复前真实握手复现 | 真实 uvicorn + `websockets` 客户端，无 token 连接 | 握手被拒：`InvalidStatus 403`（非 4401） | `reports/v7.58.2/repro-before.txt` |
| TC-7582-A02 | P0 | 修复后：无 token 真实握手 | 同上，改后代码 | 握手成功；收到 Close 码 **4401**；连接计数不增加 | `repro-after.txt` + 单测输出 |
| TC-7582-A03 | P0 | 坏 token 真实握手 | 同上，`token=not-a-real-token` | 同 A02：Close 4401 | 单测输出 |
| TC-7582-A04 | P0 | 合法 token 正向回归 | 有效 JWT，订阅 `600519`，mock 源有报价 | 握手成功；收到 `type=quotes` 帧且含 600519 报价 | 单测输出 |
| TC-7582-A05 | P0 | 调用顺序单测 | fake websocket 记录 `accept/close/send_json` 序列，`user=None` | 序列严格为 `accept → close(4401)`；无 `send_json`；未注册连接 | 单测输出 |
| TC-7582-A06 | P0 | 负例变异（守卫有效性） | 临时把 `close(4401)` 移回 `accept()` 前 → 跑真实握手用例；还原 | 变异后真实握手用例失败（403 / 非 4401）；还原后全绿 | `reports/v7.58.2/mutation-handshake.txt` |
| TC-7582-B01 | P0 | 原有 WS 单测回归 | `pytest tests/test_market_ws.py -q` | 全绿（TestClient 仍得 4401） | 命令输出 |
| TC-7582-B02 | P0 | WS 帧/共享层回归 | `pytest tests/test_ws_v2.py tests/test_quote_hub_v758.py tests/test_v758_realtime_frames.py tests/test_v758_portfolio_derive.py -q` | 全绿 | 命令输出 |
| TC-7582-B03 | P0 | 前端守卫 | `pytest tests/test_frontend_consistency.py -q` | 全绿（`market_ws.py` 源码字符串守卫仍满足） | 命令输出 |
| TC-7582-C01 | P0 | 全量回归 | `pytest tests/ -q -m "not e2e and not network"` | 0 failed（环境性假红按既有口径如实说明并单文件复验） | `reports/v7.58.2/pytest-full.log` |
| TC-7582-D01 | P0 | 文档与版本门禁 | `bump_version.py --check`；`pytest tests/test_doc_version_truth.py tests/test_doc_version_purity_742.py tests/test_version_governance_610.py -q` | 绿；5 类来源一致 = 7.58.2 | 命令输出 |
| TC-7582-D02 | P0 | 发版流水线 | `gl_pipeline.py latest/wait`；`gh run view` | GitLab master/tag success（`deploy:manual` 不点）；GitHub CI + Docker 成功/按策略；三端 master/tag 一致 | 管线 id / run id |
| TC-7582-D03 | P0 | 生产部署校验 | `verify_deploy.py --version 7.58.2`；双端 health/manifest/首页注入/启动日志 | 双端 tracked 文件 diff=0；health 7.58.2 ok；self_check fail=0；重启 ERROR=0；`.env` mtime 未变 | 命令输出 |

## 4 证据归档

- 目录：`quant-calendar-dev/reports/v7.58.2/`（gitignored）
- 内容：`repro_ws_4401.py`、`repro-before.txt`、`repro-after.txt`、`mutation-handshake.txt`、`pytest-full.log`、`evidence.md`。

## 5 风险与已知假红

- 真实握手用例依赖 `websockets` + `uvicorn`（均在 `.venv` 且属运行依赖）；若 CI 无外网权限，仅回环 `127.0.0.1` 不受影响。
- `websockets` 客户端对「握手被拒」抛 `InvalidStatus`；对「握手成功后被服务端关闭」抛 `ConnectionClosed` 且 `rcvd.code=4401` —— 断言需区分两者（否则会把 403 误判为 4401）。
- 本地 `logs/app.log` 旧日志可能引发 `test_perf_request_slo` 假红（见技能 gates.md）；本版不涉及该链路，如遇先看失败详情再定性。
- 本地 `test_data_lineage::TestPrune::test_caps_entries` 为 Windows 文件锁环境性假红（v7.58.1 已登记），如复现按同口径处理并单文件复验。

## 6 执行结果与遗留

### 6.1 自动化汇总（本地执行，2026-12-29 21:05 回写）

| 项 | 结果 | 证据 |
|---|---|---|
| 修前复现（真实 uvicorn + websockets） | 无 token 握手被拒：`InvalidStatus 403`（非 4401） | `reports/v7.58.2/repro-before.txt` |
| 修后复现 | 握手成功 → `ConnectionClosedError 4401` | `reports/v7.58.2/repro-after.txt` |
| 新增真实握手 + 顺序用例 | **6 passed**（无 token 4401 / 坏 token 4401 / 合法 token 收 quotes / 拒绝不注册 / 顺序 accept→close(4401) / 不触碰订阅循环） | `pytest tests/test_market_ws_handshake_v7582.py -q` |
| 负例变异（TC-7582-A06） | 把 `close(4401)` 移回 `accept()` 前 → **4 failed**（3 条真实握手 + 1 条顺序单测）；还原后 **6 passed** | `reports/v7.58.2/mutation-handshake.txt` |
| 定向回归（7 文件） | **191 passed**（`test_market_ws` / `test_market_ws_handshake_v7582` / `test_ws_v2` / `test_quote_hub_v758` / `test_v758_realtime_frames` / `test_frontend_consistency` / `test_v758_portfolio_derive`） | 终端输出（32.32s） |
| 全量回归 | **5672 passed, 4 skipped, 4 deselected, 4 xfailed, 1 xpassed, 0 failed**（665.28s，log 20:40:00 写完 summary，无 failed 行）。**异常如实记录**：summary 后 pytest 进程未退出（本机 EXIT 码未采集）—— `py-spy dump` 显示 MainThread 停在 `threading._shutdown`，等的是既有测试 `tests/test_holdings_concurrency.py::test_write_holdings_matrix_no_partial_read` 泄露的非 daemon reader 线程（`reader` 仍在 `while not stop.is_set()` 循环，该测试 `t2.join(timeout=15)` 超时返回），与本轮改动无关；该文件单独复跑 `3 passed in 8.00s` 正常退出。以 GitLab `gate:unit`（Linux 全量）为准（见 §6.3） | `reports/v7.58.2/pytest-full.log` |

### 6.2 用例逐条状态

| TC | 状态 | 说明 |
|---|---|---|
| TC-7582-A01 | 通过 | 修前 `InvalidStatus 403`（已归档） |
| TC-7582-A02 | 通过 | 修后真实握手 Close 4401；连接计数不变 |
| TC-7582-A03 | 通过 | 坏 token → Close 4401 |
| TC-7582-A04 | 通过 | 合法 token 订阅后收到 `type=quotes` 且含 600519.SH |
| TC-7582-A05 | 通过 | 调用序列严格 `[('accept',), ('close', 4401)]` |
| TC-7582-A06 | 通过 | 变异 4 failed → 还原 6 passed |
| TC-7582-B01 | 通过 | `test_market_ws.py` 全绿（原 TestClient 4401 契约保留） |
| TC-7582-B02 | 通过 | ws_v2 / quote_hub / v758 frames / portfolio derive 全绿 |
| TC-7582-B03 | 通过 | `test_frontend_consistency.py` 全绿（前端未改） |
| TC-7582-C01 | 通过（附注） | 全量 5672 passed / 0 failed；进程退出阶段的既有测试线程泄露已如实记录，Linux CI 复核 |
| TC-7582-D01 | 通过 | 版本门禁 11 passed；`bump_version.py --check` 5 类来源一致 = 7.58.2 |
| TC-7582-D02 | 通过 | GitLab master 583 success（重试 job 4962）、tag 582 阻塞 job 全绿（manual 未点）；GitHub CI 52526948066 success、Docker 52526948068 success |
| TC-7582-D03 | 通过 | 双端 1911/1911 diff=0；health 7.58.2 ok；self_check 9/1/0；线上 WS 握手 101 → Close 4401（`88 02 11 31`）；重启 ERROR=0；`.env` 未变 |

### 6.3 发版与部署结果（2026-12-29 21:40 回写）

| 项 | 结果 |
|---|---|
| 提交 | `56de729e`（fix）→ `6533f204`（docs）→ `a4076989`（bump；tag `v7.58.2` 对象 `c904cfa6`）→ 本回写提交 |
| GitLab | master pipeline **583 success**（`gate:unit` 首跑 job 4953 **failed**：既有 flake `tests/test_cache.py::test_cache_store_ttl_hit_and_expire`，`1 failed, 5675 passed`；按团队口径用页面「重试」→ **job 4962 success**，`5676 passed, 3 skipped, 4 deselected, 2 xfailed` 8m32s；如实记录首次失败）。tag pipeline **582** 阻塞 job 全绿，`deploy:manual` 未触发（manual） |
| GitHub Actions | CI run **52526948066 success**（20m24s）；Docker run **52526948068 success**（19s，patch 版 build-and-push 按设计跳过） |
| 三端 git | origin / synology：`master=a4076989`、`v7.58.2=c904cfa6`；gitlab master `a4076989`（pipeline 583 ref；ls-remote 偶发 403 未复核）；本地 ops ff 至 `a4076989` |
| 制品 | `qc-update-7.58.2.tar.gz` sha256 `e0ef405f909979acacb9b7f07ca4ded329da6fd3fc70154ecfbdc2c2052d4595`，49.67 MB，2011 文件 |
| 部署 | 双端 7.58.1→7.58.2；备份 `pre-20261229-213459-ops`（948M）/ `pre-20261229-213527-dev`（625M）；旧版 7.58.1 |
| 线上校验 | `verify_deploy.py --version 7.58.2` **PASS**：双端 tracked **1911/1911 diff=0**；health `7.58.2 status=ok self_check 9/1/0`；manifest `a4076989`/`v7.58.2`/`e0ef405f9099`；首页 `v=7.58.2` + `index-Bd9P9Llq.js`（后端改动，bundle 名不变）；重启后 ERROR=0；`.env` mtime 未变（ops 2026-11-03 / dev 2026-12-02） |
| 线上 WS 实测 | 双端 `:8000`/`:8001` 无 token 原始握手：`HTTP/1.1 101 Switching Protocols` 后立即返回二进制 Close 帧 `88 02 11 31`（code 0x1131 = **4401**），不再是 HTTP 403 |
| 文档同步 | 回写提交推三端，并把 docs 同步到服务器双端（不重启） |

### 6.4 遗留

| 遗留 | 严重度 | 说明 | 处置 |
|---|---|---|---|
| 未授权连接完成 WS 握手后即被关闭 | 提示 | 方案 A 固有；不注册、不推送、不读消息 | 如需限流，后续版本在网关层加 |
| `tests/test_holdings_concurrency.py` 全量跑时可能泄露非 daemon reader 线程导致进程退出挂起 | 提示（既有） | 本轮全量实测命中一次（见 §6.1）；测试本身 3 passed，与本轮改动无关 | 建议后续版本把该测试改为 `reader` 线程 daemon 或加 `while not stop.is_set() and t1.is_alive()`；记录不掩盖 |
| `tests/test_data_lineage` v7.58.1 登记的 Windows 文件锁假红 | 提示（既有） | 本轮未复现（已通过） | 以 CI Linux 为准 |

## 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v0.1 | 2026-12-29 | 初稿：13 条用例（A 握手 6 / B 回归 3 / C 全量 1 / D 交付 3） |
| v1.0 | 2026-12-29 | 本地执行回写（§6.1/6.2/6.4）；发版部署待回写 |
| v1.1 | 2026-12-29 | 回写 §6.3 发版部署结果与 TC-7582-D01~D03 状态 |
