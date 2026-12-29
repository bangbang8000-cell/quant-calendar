#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""盘中实时报价 WS 端点（v7.58 帧契约 v3 / 共享行情层 / 1 分钟涨速）

- WS /api/market/ws/quotes?token=xxx（JWT 查询参数鉴权，复用 auth.get_current_user）
- 首帧 JSON 订阅: {"subscribe": ["600519", ...]}（上限 200；支持后续更新订阅）
- 每个推送周期 (QUOTE_PUSH_INTERVAL=5s) 下发**全量**帧（不再下发增量）:
    {"type":"quotes","seq":n,"full":true,"delta":false,"server_ts":..,"quote_ts":..,
     "lag_ms":..,"push_interval_ms":5000,"degraded":false,"stale":false,"reason":null,
     "data":[...]}
- 上游失败: 保留 last-good 快照 (stale=true, degraded=true, reason=...)；从未成功 → data=[]
- 涨速: 服务端 60s 窗口自算（quote_hub.RiseSpeedTracker），不采信上游字段
- 共享抓取: 多连接按订阅并集共享一次上游请求 (quote_hub.QuoteHub, single-flight + TTL)
- 心跳: 每 HEARTBEAT_INTERVAL 发 {"type":"ping"}
- 错误帧: {"type":"error","code":"subscribe_limit|invalid_subscribe","message":"..."}
"""
import asyncio
import logging
import time
import uuid
from typing import List

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from api.v1.auth import get_admin_user
from auth import get_current_user
from quote_hub import QuoteHub
from realtime_quotes import (
    RealtimeQuoteSource,
    build_quote_payload,
    parse_subscribe,
)
from ws_v2 import (
    ConnectionManager,
    build_quotes_frame,
    error_frame,
    heartbeat_frame,
    should_heartbeat,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/market", tags=["盘中实时报价"])

# 推送间隔（秒）；测试可改小以加速
QUOTE_PUSH_INTERVAL = 5.0
# 心跳间隔（秒）；<=0 禁用心跳
HEARTBEAT_INTERVAL = 30.0

# 模块级数据源/连接表/共享行情层（测试可整体替换注入 mock 源与时钟）
_quote_source = RealtimeQuoteSource()
_connection_manager = ConnectionManager()
_quote_hub = QuoteHub()


def _error_code(message: str) -> str:
    return 'subscribe_limit' if '上限' in (message or '') else 'invalid_subscribe'


@router.get("/ws/stats", tags=["盘中实时报价"])
async def ws_stats(_: dict = Depends(get_admin_user)):
    """WS 实时行情可观测快照（管理员）。"""
    data = _quote_hub.snapshot()
    data['connections'] = _connection_manager.active_count()
    data['connected_codes'] = len(_connection_manager.all_subscriptions())
    return {"success": True, "data": data}


@router.websocket("/ws/quotes")
async def ws_quotes(websocket: WebSocket):
    """实时报价 WebSocket 端点

    流程:
      1. 鉴权: query token 校验失败 → 先 accept() 再 close(4401)（v7.58.2：关闭码须握手后下发；
         握手前 close 会被服务器渲染为 HTTP 403，浏览器只得 1006，前端 4401 分支不命中）
      2. 接收订阅 {"subscribe": [...]}（校验非法/超限/空订阅 → error 帧）
      3. 循环: 每 QUOTE_PUSH_INTERVAL 推一帧全量报价；期间可收新订阅帧
      4. 断线/异常 → 清理退出（不抛错）
    """
    token = websocket.query_params.get('token', '')
    user = await get_current_user(token)
    if user is None:
        # v7.58.2: 鉴权失败必须在握手成功后下发 4401（WS 协议：关闭码只能走 Close 帧）；
        # accept 后立即关闭，不注册连接、不读消息、不推任何帧。
        await websocket.accept()
        await websocket.close(code=4401)
        return

    await websocket.accept()
    subscribed: List[dict] = []
    conn_id = uuid.uuid4().hex
    _connection_manager.register(conn_id, user.get('username', ''))
    seq = 0
    last_heartbeat = time.monotonic()

    try:
        while True:
            try:
                message = await asyncio.wait_for(
                    websocket.receive_json(), timeout=QUOTE_PUSH_INTERVAL)
            except asyncio.TimeoutError:
                message = None
            except (WebSocketDisconnect, RuntimeError):
                break
            except Exception as e:
                logger.warning('[ws/quotes] 接收异常: %s', e)
                break

            if message is not None:
                codes, err = parse_subscribe(message)
                if err:
                    await websocket.send_json(error_frame(_error_code(err), err))
                    continue
                subscribed = codes
                _connection_manager.set_subscription(conn_id,
                                                     [s['code'] for s in codes])
                logger.info('[ws/quotes] %s 订阅 %d 只',
                            user.get('username'), len(codes))

            if not subscribed:
                continue  # 空订阅不推送

            union = _connection_manager.all_subscriptions() or [s['code'] for s in subscribed]
            snap = await asyncio.to_thread(
                _quote_hub.poll, union, _quote_source, QUOTE_PUSH_INTERVAL)
            degraded = bool(snap['degraded'])
            payload = build_quote_payload(
                subscribed, snap['quotes'],
                degraded=degraded,
                reason=snap['reason'],
                rise_speed_by_code=snap['rise_speed_by_code'],
                quote_ts=snap['quote_ts'],
                keep_data=True)
            seq += 1
            frame = build_quotes_frame(
                payload, seq=seq,
                server_ts=snap['server_ts'],
                quote_ts=snap['quote_ts'],
                push_interval_ms=int(round(QUOTE_PUSH_INTERVAL * 1000)),
                stale=snap['stale'])
            await websocket.send_json(frame)

            now = time.monotonic()
            if should_heartbeat(now - last_heartbeat, HEARTBEAT_INTERVAL):
                await websocket.send_json(heartbeat_frame())
                last_heartbeat = now
    except WebSocketDisconnect:
        # 客户端主动断开属正常生命周期事件，不告警
        pass
    except Exception as e:
        logger.warning('[ws/quotes] 连接处理异常（已清理）: %s', e)
    finally:
        _connection_manager.unregister(conn_id)
        try:
            await websocket.close()
        except Exception:
            pass
        logger.info('[ws/quotes] 连接已关闭')
