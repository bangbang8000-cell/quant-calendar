# v7.58.2 PRD：WS 4401 握手鉴权修复

| 项 | 内容 |
|---|---|
| 文档版本 | v1.0（已实施 · 验收落定） |
| 日期 | 2026-12-29 |
| 状态 | 已批准（大师 2026-12-29 20:22「2 同意」；见 EVAL §7） |
| 依据 | `docs/EVAL-v7.58.2-WS4401握手鉴权修复评估.md` v1.0 |
| 版本 | **v7.58.2**（patch；基线 7.58.1 / `c2721b68`） |
| 关联 | `docs/DEV-PLAN-v7.58.2-WS4401握手鉴权修复.md`、`docs/TEST-PLAN-v7.58.2-WS4401握手鉴权修复.md` |

## 1. 背景与目标

- 背景：鉴权失败的 `/api/market/ws/quotes` 连接在 `accept()` 前 `close(4401)`，uvicorn 以 HTTP 403 拒绝握手；前端 `onclose` 得 `code=1006`，不命中 4401 分支，导致无效登录态无限重连且不派发 `qc:auth-expired`。TestClient 单测伪绿未拦住。
- 目标：① 鉴权失败时客户端收到真实 WS Close 码 4401；② 不注册连接、不泄露数据、不改变正常连接行为；③ 用真实 uvicorn 握手用例封住测试盲区；④ 帧契约文档注明 4401 为「握手后关闭码」。

## 2. 需求清单（FR）

| FR | 优先级 | 描述 | 验收判据（可判定） |
|---|---|---|---|
| FR-7582-D01 握手后 4401 | P0 | `backend/api/v1/market_ws.py` 鉴权失败分支：`accept()` 后立即 `close(code=4401)` 并 `return`，不注册连接、不进入推送循环；同步更新模块 docstring「鉴权: query token 校验失败 → accept 后 close(4401)」 | 源码顺序断言（`accept` 在 `close(4401)` 之前）；真实 uvicorn 握手用例无 token/坏 token 均得 Close 4401；`ConnectionManager.active_count()==0` |
| FR-7582-D02 契约文案 | P1 | 帧契约说明（docstring / 文档）补充：4401/4403 为握手成功后下发的应用层关闭码；HTTP 403 不属于约定行为 | `grep 4401` 文档/注释处均表述为「握手后」 |
| FR-7582-T01 真实握手用例 | P0 | 新增 `tests/test_market_ws_handshake_v7582.py`：本机 `uvicorn.Server` 线程（端口 0）+ `websockets.sync.client.connect`；用例：无 token→4401、坏 token→4401、合法 token→收 quotes 帧、过期/无效签发→4401 | `pytest tests/test_market_ws_handshake_v7582.py -q` 全通过（默认 `-m "not e2e and not network"` 下执行，仅回环） |
| FR-7582-T02 顺序单测 | P0 | fake websocket 记录调用序列，断言鉴权失败路径严格为 `accept → close(4401)` 且不 `send_json`、不注册 | 单测通过；若调回 close-before-accept 必红（负例留证） |
| FR-7582-T03 回归与门禁 | P0 | `tests/test_market_ws.py`、`tests/test_ws_v2.py`、`tests/test_quote_hub_v758.py`、`tests/test_v758_realtime_frames.py`、`tests/test_frontend_consistency.py` 全绿；全量回归 0 failed；`bump_version.py --check` 5 类一致 | 命令输出；证据归档 `reports/v7.58.2/` |

## 3. 非功能约束

- **零前端改动**：不改 `frontend/`、不重建 dist、不动首屏预算（仍 1,400,000 B 上限内）。
- **协议不变**：帧格式 v3、5s 节拍、订阅上限 200、心跳 30s 均不变；正常连接路径代码不动。
- **鉴权强度不变**：仍为 query token JWT 校验；只是失败时的关闭方式从「握手拒绝」改为「握手后 4401」。
- **兼容**：老前端若收到 4401 按其既有分支处理（v7.58 起已存在）；未收到 4401 的场景（代理层直接断开）仍走既有重试策略。
- **可回滚**：回滚锚点 `v7.58.1`。

## 4. 明确不做 / 延后

- 不改前端重试/退避策略（D4：不做）。
- 不做握手层 HTTP 401 自定义响应（方案 B，浏览器拿不到状态码，无收益）。
- 不对未授权连接做 IP 限流（现有部署无网关层计数；记为后续可选加固，不列入本期）。
- 不修 `qc:auth-expired` 的 UI 提示样式（已有管线）。

## 5. 偏差登记

| # | 偏差 | 原因 | 授权/处理 |
|---|---|---|---|
| 1 | 发版号直接按 patch 顺延为 v7.58.2 | 大师回复「2 同意」即同意下个版本修复；按既有 patch 顺延规则执行 | 已在 EVAL §7 注明；交付说明中列明 |
| 2 | 新增真实握手用例放在默认单测集（会起 uvicorn 线程） | 该盲区正是本 bug 漏网原因；仅回环、耗时 <1s | EVAL D3 建议，按建议执行 |

## 6. 验收总表（AC）

| AC | 判据 | 对应 FR |
|---|---|---|
| AC-1 | 真实 uvicorn 握手：无 token / 坏 token → Close 4401（非 HTTP 403） | FR-7582-D01/T01 |
| AC-2 | 合法 token 真实握手正常订阅收帧 | FR-7582-D01/T01 |
| AC-3 | 顺序单测通过，负例（改回 close-before-accept）变红 | FR-7582-T02 |
| AC-4 | 相关回归集 + 全量绿；版本门禁绿 | FR-7582-T03 |
| AC-5 | 发版 v7.58.2 三端 + CI 绿；双端部署校验 diff=0 | 全量 |

## 7. 验收状态落定

| FR | 状态 | 证据 |
|---|---|---|
| FR-7582-D01 | 达成 | `market_ws.py` 鉴权失败分支 accept→close(4401)；`repro_ws_4401.py` 修前 `InvalidStatus 403` → 修后 Close 4401；`test_market_ws_handshake_v7582.py` 6 passed |
| FR-7582-D02 | 达成 | docstring + EVAL/PRD 表述为「握手后 4401」 |
| FR-7582-T01 | 达成 | 真实握手 6 用例全通过（详见 TEST-PLAN §6.2） |
| FR-7582-T02 | 达成 | 顺序单测通过；负例变异（close 移回 accept 前）4 failed → 还原 6 passed |
| FR-7582-T03 | 达成 | 定向 191 passed；全量 5672 passed / 0 failed；见 TEST-PLAN §6（发版部署见 §6.3） |

## 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v1.0 | 2026-12-29 | 初稿：基于 EVAL v1.0 与拍板结论；实施后补验收落定 |
