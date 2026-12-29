# v7.58.2 评估报告：WS 4401 握手鉴权修复（close-before-accept）

| 项 | 内容 |
|---|---|
| 文档版本 | v1.0（已实施 · 已交付） |
| 日期 | 2026-12-29 |
| 状态 | 已交付（大师 2026-12-29 20:22：「2 同意」） |
| 规划版本 | **v7.58.2**（patch；基线 7.58.1 / `c2721b68`；发版号按 patch 顺延，已在交付说明中注明） |
| 关联 | `docs/PRD-v7.58.2-WS4401握手鉴权修复.md`、`docs/DEV-PLAN-v7.58.2-WS4401握手鉴权修复.md`、`docs/TEST-PLAN-v7.58.2-WS4401握手鉴权修复.md` |
| 基线核验 | dev `c2721b68`（干净）、ops `c2721b68`（干净）、gitlab/origin/synology `master=c2721b68` + `v7.58.1=291c06ed`；生产 ops/dev `/api/health` 均 `7.58.1 ok` |

## 1. 结论摘要

- **现象**：`/api/market/ws/quotes` 鉴权失败（无 token / 坏 token / 过期 token）时，真实浏览器收不到 WS 关闭码 `4401`，前端 `code === 4401` 分支（停止重连 + 派发 `qc:auth-expired`）永不命中。
- **根因**：`backend/api/v1/market_ws.py:79-85` 先 `await websocket.close(code=4401)` 再 `accept()`。WebSocket 协议规定关闭码只能在握手完成（101 Switching Protocols）之后经 Close 帧下发；uvicorn 对「未 accept 即 close」只能降级为 **HTTP 403 拒绝握手**（`websockets` 客户端抛 `InvalidStatus: server rejected WebSocket connection: HTTP 403`）。浏览器此时 `CloseEvent.code=1006`（异常关闭），于是走普通断线重连分支（无限退避重试），既不提示登录失效、又持续重连一个永远 403 的地址。
- **为何单测没拦住**：`tests/test_market_ws.py:201-216` 用 Starlette `TestClient`，其传输层把「accept 前 close(4401)」直接翻译成 `WebSocketDisconnect(code=4401)`，**与真实 uvicorn 行为不一致**，形成伪绿。
- **修法**：鉴权失败分支改为 `await websocket.accept()` 后立即 `await websocket.close(code=4401)` 并 `return`（不注册连接、不读消息、不推帧）。前端 4401/4403 分支已存在且已有 node 单测（C06），无需改动。
- **效果**：真实握手可拿到 `4401`，前端命中鉴权失效分支（不重试 + 派发 `qc:auth-expired`）。
- **工作量**：后端 1 个文件约 10 行 + 新增/调整测试 2 个文件；零前端、零 dist、零首屏预算影响。

## 2. 问题复现与证据（已核实）

复现脚本：`reports/v7.58.2/repro_ws_4401.py`（真实 `uvicorn 0.56.0` + 真实 `websockets 13.1` 客户端，仅挂载 `market_ws.router`，`/api` 前缀，与生产同构）。

| 阶段 | 命令 | 输出 |
|---|---|---|
| 修前（`c2721b68`） | `PYTHONPATH=. ./.venv/Scripts/python.exe reports/v7.58.2/repro_ws_4401.py` | `HANDSHAKE REJECTED: InvalidStatus 403 server rejected WebSocket connection: HTTP 403` |
| 修后 | 同上 | `OPENED then: ConnectionClosedError 4401 4401 (private use)`（握手成功，随后 Close 帧 4401） |

源码位置（修前）：

- `backend/api/v1/market_ws.py:80-83`：
  ```python
  user = await get_current_user(token)
  if user is None:
      await websocket.close(code=4401)
      return
  await websocket.accept()
  ```
- 前端消费者 `frontend/js/watchlist/realtime.js:362-366`：`if (code === 4401 || code === 4403) { ... _dispatchAuthExpired(); return; }`——依赖真实 Close 帧 code，HTTP 403 时 `ev.code=1006`，不进该分支。
- 现有单测 `tests/test_market_ws.py:201-216`：`with ws_app.websocket_connect(...)` 下断言 `WebSocketDisconnect.code == 4401`，测试客户端层面为真、真实服务器层面为假。

## 3. 根因清单

| 类别 | 内容 |
|---|---|
| 主因 | 违反 WS 协议时序：关闭码必须握手后下发；uvicorn 将 accept 前的 `close()` 渲染为 HTTP 403 |
| 放大因子 | 前端把非 4401/4403/1000 的 close 都视为可重试断线 → 无效 token 场景无限重连、且无「登录已失效」提示 |
| 测试盲区 | `TestClient` 传输层与 uvicorn 握手层语义不同；服务端只测了 TestClient，未测真实握手 |
| 契约未写清 | 帧契约 v3 文档只写 `close(4401)`，未注明「握手后」 |

## 4. 方案

| 方案 | 内容 | 评价 |
|---|---|---|
| **A（采用）** | 鉴权失败：`await websocket.accept()` → `await websocket.close(code=4401)` → `return` | 与前端 4401 语义完全一致；无需前端改动；浏览器可直接读取 `ev.code=4401`。代价：未授权连接会建立 WS 握手（随即关闭，不注册、不读消息、不推数据），鉴权强度不变 |
| B | 握手前返回 HTTP 401（Starlette `send_denial_response` 或中间件） | 浏览器 `onclose` 拿不到 401（只有 1006 + 一次 error 事件），前端仍无法区分「登录失效」与「网络断线」，需另加探测接口，改动面大 |
| C | A + 前端 `onerror` 时先探活 | 过度设计：4401 已能直达；`qc:auth-expired` 既有管线已覆盖刷新登录态 |

测试补齐：新增 `tests/test_market_ws_handshake_v7582.py`（真实 uvicorn 起在 `127.0.0.1:0` 随机端口，`websockets.sync.client.connect` 握手）：
1. 无 token → 握手成功、收到 Close 4401；
2. 坏 token → 握手成功、收到 Close 4401；
3. 合法 token → 正常订阅并收到 `type=quotes` 帧（正向回归）；
4. 顺序单测（fake websocket 记录调用序列）→ `accept` 必须先于 `close(4401)`。

## 5. 影响面与风险

- 仅改 `backend/api/v1/market_ws.py` 未授权分支的执行顺序；正常连接路径零改动。
- 不改变 JWT 校验逻辑（`auth.get_current_user` 未动）、不改帧格式、不改推送节拍、不改 `ws_v2.py`。
- 不接受未登录订阅：unauthenticated 分支在 `accept` 后立刻 `return`，未进入注册/订阅循环，`ConnectionManager.active_count()` 不增加。
- 可回滚：回滚锚点 `v7.58.1`（`c2721b68`）。

## 6. 待拍板

| # | 事项 | 建议 |
|---|---|---|
| D1 | 修复方式 | 方案 A（accept → close 4401） |
| D2 | 发版号 | patch 顺延 **v7.58.2** |
| D3 | 真实握手用例是否进默认单测集（需起本机 uvicorn 线程约 0.3s） | 进默认集（`not e2e and not network` 下也跑，仅回环） |
| D4 | 是否顺带调整前端重试策略 | 不做（4401 已命中鉴权失效分支；其余断线重试策略 v7.58 已定） |

## 7. 拍板结论（2026-12-29 20:22）

- 大师回复遗留清单：「2 同意」——同意下个版本修复 WS 4401 握手问题。
- D1 采方案 A、D2 按 patch 顺延 v7.58.2、D3 进默认单测集、D4 不做前端改动：均按本报告建议执行（与 D1 方案绑定，未另开问卷）。

## 8. 实施与验收回写

- 交付范围：`backend/api/v1/market_ws.py`（accept→close 4401 顺序修正 + 注释）、`tests/test_market_ws_handshake_v7582.py`（新增）、`tests/test_market_ws.py`（保留原 TestClient 用例并在文件头注明其与真实握手的差异）、四份文档、技能 `references/gates.md` 补一条「真实握手」门禁（私有区）。
- 被实测推翻/修正的假设：

| # | 原假设 | 实测结论 | 处理 |
|---|---|---|---|
| 1 | 「单测已断言 4401，前端分支应能命中」 | TestClient 伪绿；真实 uvicorn 为 HTTP 403 | 以真实 uvicorn 握手用例替换「只测 TestClient」的覆盖缺口 |
| 2 | 「可以直接在握手前 close 发自定义码」 | WS 协议不允许；uvicorn 降级 HTTP 403 | 改为 accept 后 close |

- 证据：`reports/v7.58.2/`（修前/修后复现输出、负例变异输出、新增用例与全量日志、`evidence.md`）。实测结果：修前 `InvalidStatus 403` → 修后 Close 4401；新增真实握手/顺序用例 6 passed（负例变异 4 failed → 还原 6 passed）；定向 191 passed；全量 **5672 passed / 0 failed**（summary 后进程因既有 `test_holdings_concurrency` 非 daemon 线程泄露未退出，已用 py-spy 定位并如实记入 TEST-PLAN §6.1）。详见 TEST-PLAN §6。

## 9. 生产部署记录（2026-12-29 21:35）

- 目标：ubuntu `evergreen@100.77.41.66`，ops(:8000) / dev(:8001)，双端 7.58.1 → 7.58.2。
- 制品：`qc-update-7.58.2.tar.gz`，sha256 `e0ef405f909979acacb9b7f07ca4ded329da6fd3fc70154ecfbdc2c2052d4595`，2011 文件，LF 规范化。
- 备份：`pre-20261229-213459-ops`（948M）、`pre-20261229-213527-dev`（625M）。
- 校验：`verify_deploy.py --version 7.58.2` PASS（双端 1911/1911 tracked diff=0、health 7.58.2 ok、self_check 9/1/0、manifest commit `a4076989`/tag `v7.58.2`/sha `e0ef405f9099`）；重启后 ERROR=0；`.env` mtime 未变。
- 线上 WS 实测：双端无 token 原始握手 `HTTP/1.1 101` 后立即收到 Close 帧 `88 02 11 31`（4401）——修复在真实生产生效（v7.58.1 为 HTTP 403）。
- 发版：提交 `56de729e` → `6533f204` → `a4076989`（tag `v7.58.2` 对象 `c904cfa6`）；GitLab master 583 success（gate:unit 首跑 job 4953 挂在既有 flake `test_cache_store_ttl_hit_and_expire`，重试 job 4962 success）/ tag 582 阻塞 job 全绿（manual 未点）；GitHub CI 52526948066 success、Docker 52526948068 success；三端一致。详见 TEST-PLAN §6.3。

## 10. 修订记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v1.0 | 2026-12-29 | 初稿：复现证据、根因、方案 A/B/C、拍板回写、实施回写 |
