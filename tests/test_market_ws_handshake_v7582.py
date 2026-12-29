# -*- coding: utf-8 -*-
"""v7.58.2 WS 4401 握手鉴权回归

背景（EVAL-v7.58.2）: 鉴权失败分支原先在 websocket.accept() 之前 close(4401)，
Starlette TestClient 会把它翻译成 WebSocketDisconnect(4401)（伪绿），
而真实 uvicorn 只能降级为 HTTP 403 拒绝握手，浏览器 onclose 得 code=1006，
前端 4401/4403 分支（停止重连 + qc:auth-expired）永不命中。

本文件用**真实 uvicorn + 真实 websockets 客户端**在回环临时端口验证握手层：
- 无 token / 坏 token → 握手成功 + Close 4401（不是 HTTP 403）
- 合法 token → 正常订阅并收到 quotes 帧
另加伪 websocket 的顺序单测，锁死 accept 必须先于 close(4401)。
"""
import asyncio
import json
import os
import socket
import sys
import threading
import time

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
sys.path.insert(0, os.path.dirname(__file__))

import config  # noqa: E402
config.settings.SECRET_KEY = 'test-secret-ws'
config.settings.ALGORITHM = 'HS256'

from auth import create_access_token  # noqa: E402
from api.v1 import market_ws  # noqa: E402
from quote_hub import QuoteHub  # noqa: E402
from realtime_quotes import RealtimeQuoteSource  # noqa: E402

from websockets.exceptions import ConnectionClosed  # noqa: E402
from websockets.sync.client import connect  # noqa: E402


class _FakeWebSocket:
    """记录 accept / close / send_json 调用序列的最小 websocket 替身。"""

    def __init__(self, token=''):
        self.query_params = {'token': token} if token else {}
        self.calls = []

    async def accept(self):
        self.calls.append(('accept',))

    async def close(self, code=1000):
        self.calls.append(('close', code))

    async def send_json(self, data):
        self.calls.append(('send_json', data))

    async def receive_json(self):  # pragma: no cover - 不允许走到这里
        raise AssertionError('鉴权失败路径不应读取消息')


@pytest.fixture(scope='module')
def real_ws_server():
    """真实 uvicorn 线程（回环随机端口，挂载 market_ws.router @ /api）。"""
    from fastapi import FastAPI
    import uvicorn

    app = FastAPI()
    app.include_router(market_ws.router, prefix='/api')

    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
    sock.close()

    old_interval = market_ws.QUOTE_PUSH_INTERVAL
    old_source = market_ws._quote_source
    old_hub = market_ws._quote_hub
    market_ws.QUOTE_PUSH_INTERVAL = 0.05
    market_ws._quote_source = RealtimeQuoteSource(fetcher=lambda codes: ({
        '600519.SH': {'price': 1500.0, 'pre_close': 1480.0,
                      'volume': 1_500_000, 'avg_volume_5d': 500_000},
    }, False))
    market_ws._quote_hub = QuoteHub()

    server = uvicorn.Server(uvicorn.Config(
        app, host='127.0.0.1', port=port, log_level='warning', access_log=False))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.02)
    assert server.started, 'uvicorn 测试服务未能在 10s 内启动'

    yield {'port': port, 'url': f'ws://127.0.0.1:{port}/api/market/ws/quotes'}

    server.should_exit = True
    thread.join(timeout=5)
    market_ws.QUOTE_PUSH_INTERVAL = old_interval
    market_ws._quote_source = old_source
    market_ws._quote_hub = old_hub


def _token():
    return create_access_token({'sub': 'admin', 'role': 'admin'})


def _expect_close_4401(url):
    """真实握手：连接必须成功建立，随后收到 Close 码 4401。"""
    with connect(url, open_timeout=5) as ws:
        with pytest.raises(ConnectionClosed) as exc:
            ws.recv(timeout=3)
    frame = exc.value.rcvd
    assert frame is not None, f'未收到 Close 帧: {exc.value}'
    assert frame.code == 4401, f'期望 Close 4401，实际 {frame.code}'


def test_real_handshake_no_token_close_4401(real_ws_server):
    """无 token：真实握手成功 + Close 4401（修前为 HTTP 403 InvalidStatus）。"""
    _expect_close_4401(real_ws_server['url'])


def test_real_handshake_bad_token_close_4401(real_ws_server):
    """坏 token：真实握手成功 + Close 4401。"""
    _expect_close_4401(real_ws_server['url'] + '?token=not-a-real-token')


def test_real_handshake_valid_token_receives_quotes(real_ws_server):
    """合法 token：握手成功，订阅后收到 quotes 帧（正向回归）。"""
    with connect(real_ws_server['url'] + '?token=' + _token(), open_timeout=5) as ws:
        ws.send(json.dumps({'subscribe': ['600519']}))
        frame = json.loads(ws.recv(timeout=5))
    assert frame['type'] == 'quotes'
    assert any(d['code'] == '600519.SH' for d in frame['data'])


def test_rejected_connection_not_registered(real_ws_server):
    """鉴权失败不注册连接：Close 4401 后连接计数不增加。"""
    before = market_ws._connection_manager.active_count()
    _expect_close_4401(real_ws_server['url'])
    assert market_ws._connection_manager.active_count() == before


def test_auth_fail_accept_before_close_order(monkeypatch):
    """顺序单测：鉴权失败时调用序列必须严格为 accept → close(4401)，无 send_json。"""

    async def _none(_token):
        return None

    monkeypatch.setattr(market_ws, 'get_current_user', _none)
    ws = _FakeWebSocket(token='x')
    asyncio.run(market_ws.ws_quotes(ws))
    assert ws.calls == [('accept',), ('close', 4401)]


def test_auth_fail_never_reaches_subscribe_loop(monkeypatch):
    """鉴权失败路径不触碰订阅/连接表（未注册、不读消息、不推帧）。"""

    async def _none(_token):
        return None

    monkeypatch.setattr(market_ws, 'get_current_user', _none)
    before = market_ws._connection_manager.active_count()
    ws = _FakeWebSocket()
    asyncio.run(market_ws.ws_quotes(ws))
    assert market_ws._connection_manager.active_count() == before
    assert all(call[0] != 'send_json' for call in ws.calls)
