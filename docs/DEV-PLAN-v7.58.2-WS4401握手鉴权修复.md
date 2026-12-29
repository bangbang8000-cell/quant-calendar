# v7.58.2 开发计划：WS 4401 握手鉴权修复

| 项 | 内容 |
|---|---|
| 文档版本 | v1.0（已实施 · 已交付） |
| 日期 | 2026-12-29 |
| 对应 PRD | `docs/PRD-v7.58.2-WS4401握手鉴权修复.md` v1.0 |
| 对应评估 | `docs/EVAL-v7.58.2-WS4401握手鉴权修复评估.md` v1.0 |
| 对应测试计划 | `docs/TEST-PLAN-v7.58.2-WS4401握手鉴权修复.md` |
| 版本 | **v7.58.2**（patch；基线 7.58.1 / `c2721b68`） |

## 1. 基线同步记录（2026-12-29 20:30）

| 项 | 结果 |
|---|---|
| dev 仓 | 干净，HEAD `c2721b68`（v7.58.1 文档回写） |
| ops 仓 | 干净，HEAD `c2721b68` |
| 三端 | gitlab / origin / synology：master `c2721b68`，tag `v7.58.1` → `291c06ed` |
| 生产 | 双端 `/api/health` 均 `7.58.1 ok` |

## 2. 里程碑与门禁

| 里程碑 | 目标 | 完成判据 / 验收命令 |
|---|---|---|
| M1 修复 | 鉴权失败 → 握手后 4401 | 真实握手复现脚本修后输出 `4401`；`pytest tests/test_market_ws_handshake_v7582.py tests/test_market_ws.py tests/test_ws_v2.py -q` 全绿 |
| M2 回归 | 相关门禁 + 全量 | `pytest tests/ -q -m "not e2e and not network"` 0 failed；`test_frontend_consistency.py` 绿 |
| M3 交付 | 发版 + 部署 + 文档回写 | GitLab master/tag success、GitHub CI success、三端一致、双端 `verify_deploy.py --version 7.58.2` PASS |

## 3. WBS

| 编号 | 任务 | 文件 | 验收命令 | 估算 | 依赖 |
|---|---|---|---|---|---|
| T0 | 基线核验 + 真实握手复现（修前） | `reports/v7.58.2/repro_ws_4401.py`（gitignored） | `python reports/v7.58.2/repro_ws_4401.py` → 输出 `InvalidStatus 403` | 0.2h | — |
| T1.1 | 修 `market_ws.py` 鉴权失败分支：accept → close(4401) → return；更新 docstring | `backend/api/v1/market_ws.py` | 同 T0 脚本 → 输出 `CLOSE CODE: 4401` | 0.2h | T0 |
| T1.2 | 新增真实握手用例（uvicorn 线程 + websockets 同步客户端）：无 token / 坏 token / 合法 token 收帧；顺序单测 | `tests/test_market_ws_handshake_v7582.py` | `pytest tests/test_market_ws_handshake_v7582.py -q` | 0.5h | T1.1 |
| T1.3 | 原 TestClient 用例文件头补注「其与真实握手差异」，不改断言 | `tests/test_market_ws.py` | `pytest tests/test_market_ws.py -q` | 0.1h | — |
| T2.1 | 定向回归 | — | `pytest tests/test_market_ws.py tests/test_ws_v2.py tests/test_quote_hub_v758.py tests/test_v758_realtime_frames.py tests/test_frontend_consistency.py tests/test_market_ws_handshake_v7582.py -q` | 0.3h | T1 |
| T2.2 | 全量回归（后台） | — | `pytest tests/ -q -m "not e2e and not network"` | 25min | T1 |
| T2.3 | 负例自证：临时把 close 移到 accept 前 → 真实握手用例必须红；还原后绿 | — | 用例结果对比（归档） | 0.2h | T1.2 |
| T3.1 | 提交 fix → docs → bump v7.58.2（含 README/AGENTS/HANDOVER 同步）→ tag | — | `bump_version.py --check`；版本门禁 3 文件 | 0.3h | T2 |
| T3.2 | 推送 GitLab / origin / synology；盯 GitLab 流水线与 GitHub CI | — | `gl_pipeline.py wait`；`gh run view` | 15min | T3.1 |
| T3.3 | 打包（LF）+ 双端升级 + `verify_deploy.py --version 7.58.2` + 回写文档 | — | 技能 Step 7 命令 | 10min | T3.2 |

## 4. 实施纪律

- 先有 T0 修前复现输出（HTTP 403）才改代码；改动仅限未授权分支，正常路径不动。
- 不新增前端文件、不改 `frontend/`、不重建 dist。
- 原 TestClient 用例保留（防止改为 HTTP 401 之类后旧契约丢失），另用真实握手用例兜底。
- `tests/test_frontend_consistency.py` 对 `market_ws.py` 的源码字符串守卫（`get_current_user`、`QUOTE_PUSH_INTERVAL`、`@router.websocket("/ws/quotes")`）保持满足。

## 5. 版本 / 发布 / 部署约束

- 发版号 v7.58.2（patch），bump 用 `scripts/bump_version.py 7.58.2` 并手动同步 `README.md` 首行 / `README.md:40` / `AGENTS.md:11` / `docs/HANDOVER.md` 状态行；`--check` 绿。
- 推送顺序：GitLab → origin（触发 GitHub CI + Docker）→ synology；本地 ops ff-only。
- 部署：`pack_release.sh`（LF）→ `~/server_upgrade.sh`（先 ops 后 dev）→ `verify_deploy.py --version 7.58.2`；不 `git reset/checkout`；不改 `.env`。
- 证据归档 `reports/v7.58.2/`（gitignored）。

## 6. 实际完成回写表

| WBS | 状态 | 完成日期 | 提交号 | 偏差与原因 |
|---|---|---|---|---|
| T0 | 完成 | 2026-12-29 | — | 修前输出 `InvalidStatus 403`（已归档） |
| T1.1 | 完成 | 2026-12-29 | 56de729e | 无 |
| T1.2 | 完成 | 2026-12-29 | 56de729e | 无 |
| T1.3 | 完成 | 2026-12-29 | 56de729e | 无 |
| T2.1 | 完成 | 2026-12-29 | — | 定向 191 passed |
| T2.2 | 完成 | 2026-12-29 | — | 全量 5672 passed / 0 failed（summary 后进程因既有测试线程泄露未退出，已记录） |
| T2.3 | 完成 | 2026-12-29 | — | 负例 4 failed → 还原 6 passed（已归档） |
| T3.1 | 完成 | 2026-12-29 | a4076989 | tag `v7.58.2`（对象 `c904cfa6`）；版本门禁 11 passed |
| T3.2 | 完成 | 2026-12-29 | — | GitLab 583 success（重试 job 4962）/ 582 阻塞全绿；GitHub CI 52526948066、Docker 52526948068 success；三端一致 |
| T3.3 | 完成 | 2026-12-29 | 2191709a | 双端 1911/1911 diff=0、health 7.58.2；备份 `pre-20261229-213459-ops` / `-213527-dev`；线上 WS 实测 101→Close 4401 |

## 7. 遗留事项

- 未授权连接会完成 WS 握手后立即被关闭（方案 A 的固有代价）；如需限制握手风暴，后续版本可在网关/中间件层加限流（本期不做）。
- 真实浏览器整页人工复验（登录态过期触发 4401）仍建议上线后由大师抽检一次。
- 其它既有遗留（扶摇时延/配额实测、真实浏览器整页 E2E）见 v7.58.1 文档。
