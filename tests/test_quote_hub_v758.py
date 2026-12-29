# -*- coding: utf-8 -*-
"""v7.58 后端：QuoteHub 共享层 / 1 分钟涨速 / 帧契约 v3 / last-good / 上限 200。

对应 FR-758-D01/D02/D03、FR-758-E01、FR-758-U06、TC-758-D01~D09。
"""
import asyncio
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import config
config.settings.SECRET_KEY = 'test-secret-v758'
config.settings.ALGORITHM = 'HS256'

from auth import create_access_token  # noqa: E402
from api.v1 import market_ws  # noqa: E402
from quote_hub import QuoteHub, RiseSpeedTracker  # noqa: E402
from realtime_quotes import RealtimeQuoteSource, parse_subscribe  # noqa: E402
from ws_v2 import build_quotes_frame, error_frame  # noqa: E402

T0 = 1735441200000  # 固定墙钟起点（ms）
D0 = '2025-12-29'


def _raw(price=10.0, pre_close=9.8, volume=1000000, avg=500000, ts=T0):
    return {'price': price, 'pre_close': pre_close, 'volume': volume,
            'avg_volume_5d': avg, 'ts': ts}


class _FakeClock:
    def __init__(self, start=0.0):
        self.t = start

    def __call__(self):
        return self.t


# ─── RiseSpeedTracker ──────────────────────────────────────────────

def test_rise_speed_60s_window():
    tr = RiseSpeedTracker()
    tr.add('A', T0, 10.0)
    tr.add('A', T0 + 59000, 10.4)
    assert tr.get('A', T0 + 59000) is None          # 历史不足 60s → None
    tr.add('A', T0 + 60000, 10.5)
    assert tr.get('A', T0 + 60000) == pytest.approx(5.0)


def test_rise_speed_single_sample_is_none():
    tr = RiseSpeedTracker()
    tr.add('A', T0, 10.0)
    assert tr.get('A', T0 + 60000) is None


def test_rise_speed_cross_day_is_none():
    tr = RiseSpeedTracker()
    tr.add('A', T0, 10.0)
    next_day = T0 + 24 * 3600 * 1000
    tr.add('A', next_day, 10.5)
    assert tr.get('A', next_day + 60000) is None


def test_rise_speed_negative_and_bad_price():
    tr = RiseSpeedTracker()
    tr.add('A', T0, 10.0)
    tr.add('A', T0 + 60000, 9.68)
    assert tr.get('A', T0 + 60000) == pytest.approx(-3.2)
    tr.add('B', T0, 0)                     # 0 价不入样本
    tr.add('B', T0 + 60000, 10.0)
    assert tr.get('B', T0 + 60000) is None
    assert tr.get('NOPE', T0 + 60000) is None


def test_rise_speed_tolerance_window():
    tr = RiseSpeedTracker()
    tr.add('A', T0, 10.0)
    tr.add('A', T0 + 58000, 10.2)          # 目标 t-60s 在 ±5s 容差内
    tr.add('A', T0 + 62000, 10.5)
    # now=62s: target=2s; 样本 0s 距 target 2s → 基准 10.0
    assert tr.get('A', T0 + 62000) == pytest.approx(5.0)


# ─── QuoteHub ──────────────────────────────────────────────────────

def _src(seq):
    """seq: 可变状态 {'quotes': dict|None, 'degraded': bool}"""
    return RealtimeQuoteSource(fetcher=lambda codes: (
        (seq.get('quotes') or {}), bool(seq.get('degraded'))))


def test_hub_shared_single_flight_across_calls():
    clock = _FakeClock()
    hub = QuoteHub(clock=clock, wall_clock=lambda: T0)
    calls = []

    def fetcher(codes):
        calls.append(list(codes))
        return {'A': _raw(10.0), 'B': _raw(20.0)}, False

    src = RealtimeQuoteSource(fetcher=fetcher)
    r1 = hub.poll(['A'], src, ttl=5.0)
    clock.t = 0.5
    r2 = hub.poll(['B'], src, ttl=5.0)       # TTL 内 → 复用缓存, 不调上游
    assert len(calls) == 1 and calls[0] == ['A']
    assert r1['quotes']['A']['price'] == 10.0
    assert r2['degraded'] is False and 'B' not in r2['quotes']
    clock.t = 6.0
    r3 = hub.poll(['A', 'B'], src, ttl=5.0)  # 节拍到期 → 按并集再抓一次
    assert len(calls) == 2 and calls[1] == ['A', 'B']
    assert r3['quotes']['B']['price'] == 20.0


def test_hub_failure_returns_last_good():
    clock = _FakeClock()
    hub = QuoteHub(clock=clock, wall_clock=lambda: T0)
    state = {'quotes': {'A': _raw(10.0, ts=T0)}, 'degraded': False}
    src = _src(state)
    ok = hub.poll(['A'], src, ttl=5.0)
    assert ok['degraded'] is False and ok['quotes']['A']['price'] == 10.0
    assert ok['quote_ts'] == T0
    state['quotes'] = None
    state['degraded'] = True
    clock.t = 6.0
    bad = hub.poll(['A'], src, ttl=5.0)
    assert bad['degraded'] is True and bad['stale'] is True
    assert bad['quotes']['A']['price'] == 10.0        # last-good 保留
    assert bad['quote_ts'] == T0
    assert bad['reason'] in ('upstream_unreachable', 'non_trading_hours')
    state['degraded'] = False
    state['quotes'] = {'A': _raw(10.5, ts=T0 + 12000)}
    clock.t = 12.0
    rec = hub.poll(['A'], src, ttl=5.0)
    assert rec['degraded'] is False and rec['stale'] is False
    assert rec['quotes']['A']['price'] == 10.5


def test_hub_never_success_is_empty():
    hub = QuoteHub(clock=_FakeClock(), wall_clock=lambda: T0)
    src = _src({'quotes': None, 'degraded': True})
    r = hub.poll(['A'], src, ttl=5.0)
    assert r['degraded'] is True and r['quotes'] == {}
    assert r['quote_ts'] is None


def test_hub_rise_speed_enforced_from_tracker():
    clock = _FakeClock()
    wall = {'now': T0}
    hub = QuoteHub(clock=clock, wall_clock=lambda: wall['now'])
    state = {'quotes': {'A': _raw(10.0, ts=T0)}, 'degraded': False}
    src = _src(state)
    r0 = hub.poll(['A'], src, ttl=5.0)
    assert r0['rise_speed_by_code']['A'] is None
    # 60s 后：新快照 10.5
    wall['now'] = T0 + 60000
    clock.t = 61.0
    state['quotes'] = {'A': _raw(10.5, ts=T0 + 60000)}
    r1 = hub.poll(['A'], src, ttl=5.0)
    assert r1['rise_speed_by_code']['A'] == pytest.approx(5.0)
    snap = hub.snapshot()
    assert snap['fetch_count'] == 2 and snap['cached_codes'] == 1


# ─── 帧构建 ────────────────────────────────────────────────────────

def test_build_quotes_frame_v3_fields():
    payload = {'degraded': False, 'data': [{'code': 'A'}]}
    f = build_quotes_frame(payload, seq=3, server_ts=T0 + 2050, quote_ts=T0,
                           push_interval_ms=5000, stale=False)
    assert f['type'] == 'quotes' and f['seq'] == 3
    assert f['full'] is True and f['delta'] is False
    assert f['lag_ms'] == 2050 and f['push_interval_ms'] == 5000
    assert f['degraded'] is False and f['stale'] is False and f['reason'] is None
    assert f['data'] == payload['data']


def test_build_quotes_frame_degraded_stale_reason():
    f = build_quotes_frame({'degraded': True, 'reason': 'upstream_unreachable', 'data': []},
                           1, T0, None, 5000, stale=True)
    assert f['degraded'] is True and f['stale'] is True
    assert f['reason'] == 'upstream_unreachable'
    assert f['quote_ts'] is None and f['lag_ms'] is None


def test_error_frame_shape():
    f = error_frame('subscribe_limit', '订阅数量超过上限（200）')
    assert f == {'type': 'error', 'code': 'subscribe_limit',
                 'message': '订阅数量超过上限（200）'}


# ─── WS 端点 (TestClient) ───────────────────────────────────────────

@pytest.fixture
def ws_app():
    from fastapi import FastAPI
    from starlette.testclient import TestClient
    app = FastAPI()
    app.include_router(market_ws.router, prefix='/api')
    old = (market_ws.QUOTE_PUSH_INTERVAL, market_ws.HEARTBEAT_INTERVAL,
           market_ws._quote_source, market_ws._connection_manager, market_ws._quote_hub)
    market_ws.QUOTE_PUSH_INTERVAL = 0.05
    market_ws.HEARTBEAT_INTERVAL = 0.0
    market_ws._quote_source = RealtimeQuoteSource(fetcher=lambda codes: ({}, True))
    market_ws._connection_manager = market_ws.ConnectionManager()
    market_ws._quote_hub = QuoteHub()
    with TestClient(app) as c:
        yield c
    (market_ws.QUOTE_PUSH_INTERVAL, market_ws.HEARTBEAT_INTERVAL,
     market_ws._quote_source, market_ws._connection_manager, market_ws._quote_hub) = old


def _tok():
    return create_access_token({'sub': 'admin', 'role': 'admin'})


def test_ws_v3_full_frames_seq_and_timestamps(ws_app):
    state = {'price': 10.0}
    market_ws._quote_source = RealtimeQuoteSource(fetcher=lambda codes: (
        {'600519.SH': _raw(state['price'], ts=T0)}, False))
    with ws_app.websocket_connect(f'/api/market/ws/quotes?token={_tok()}') as ws:
        ws.send_json({'subscribe': ['600519']})
        f1 = ws.receive_json()
        state['price'] = 10.5
        f2 = ws.receive_json()
        for f in (f1, f2):
            assert f['type'] == 'quotes' and f['full'] is True and f['delta'] is False
            assert isinstance(f['server_ts'], int) and isinstance(f['quote_ts'], int)
            assert f['lag_ms'] >= 0 and f['push_interval_ms'] == 50
            assert len(f['data']) == 1
            assert f['data'][0]['ts'] == T0
        assert f1['seq'] == 1 and f2['seq'] == 2
        assert f2['data'][0]['price'] == 10.5


def test_ws_degraded_frame_keeps_last_good(ws_app):
    state = {'ok': True}
    def fetcher(codes):
        if state['ok']:
            return {'600519.SH': _raw(10.0, ts=T0)}, False
        return {}, True
    market_ws.QUOTE_PUSH_INTERVAL = 0.35   # 放慢节拍, 保证状态切换发生在两次推送之间
    market_ws._quote_source = RealtimeQuoteSource(fetcher=fetcher)
    with ws_app.websocket_connect(f'/api/market/ws/quotes?token={_tok()}') as ws:
        ws.send_json({'subscribe': ['600519']})
        ok = ws.receive_json()
        assert ok['degraded'] is False and ok['data'][0]['price'] == 10.0
        state['ok'] = False
        bad = ws.receive_json()
        assert bad['degraded'] is True and bad['stale'] is True
        assert bad['data'] and bad['data'][0]['price'] == 10.0   # last-good
        assert bad['reason'] in ('upstream_unreachable', 'non_trading_hours')
        state['ok'] = True
        rec = ws.receive_json()
        assert rec['degraded'] is False and rec['stale'] is False


def test_ws_never_success_degrades_empty(ws_app):
    market_ws._quote_source = RealtimeQuoteSource(fetcher=lambda codes: ({}, True))
    with ws_app.websocket_connect(f'/api/market/ws/quotes?token={_tok()}') as ws:
        ws.send_json({'subscribe': ['600519']})
        f = ws.receive_json()
        assert f['degraded'] is True and f['stale'] is True and f['data'] == []


def test_ws_limit_200_and_error_frame(ws_app):
    ok_codes = [f'{600000 + i:06d}' for i in range(200)]
    assert parse_subscribe({'subscribe': ok_codes})[1] is None
    codes = [f'{600000 + i:06d}' for i in range(201)]
    stocks, err = parse_subscribe({'subscribe': codes})
    assert stocks == [] and err and '上限' in err
    with ws_app.websocket_connect(f'/api/market/ws/quotes?token={_tok()}') as ws:
        ws.send_json({'subscribe': codes})
        f = ws.receive_json()
        assert f['type'] == 'error' and f['code'] == 'subscribe_limit'
        assert '上限' in f['message']


def test_ws_stats_endpoint():
    from quote_hub import QuoteHub as _QH
    old = market_ws._quote_hub
    market_ws._quote_hub = _QH()
    try:
        out = asyncio.run(market_ws.ws_stats({}))
        assert out['success'] is True
        for k in ('fetch_count', 'fail_count', 'connections', 'connected_codes',
                  'rise_speed_ready_codes'):
            assert k in out['data']
    finally:
        market_ws._quote_hub = old


# ─── T1 边界：Fuyao 未进入 realtime 链路 (FR-758-D03 边界) ─────────

def test_fuyao_forbidden_in_t1_and_absent_from_realtime():
    import data_tier
    assert data_tier.is_forbidden_in_core('fuyao') is True
    assert 'realtime_quote' in data_tier.T1_CORE
    base = os.path.join(os.path.dirname(__file__), '..', 'backend')
    for rel in ('realtime_quotes.py', 'quote_hub.py'):
        src = open(os.path.join(base, rel), encoding='utf-8').read()
        assert 'fuyao' not in src.lower(), f'{rel} 不得引入 Fuyao（T1 禁入）'


def test_tencent_ts_parse_and_fetch_ts():
    from datetime import datetime, timedelta, timezone
    from realtime_quotes import _parse_tencent_ts
    exp = int(datetime(2025, 12, 29, 13, 40, 5, tzinfo=timezone(timedelta(hours=8))).timestamp() * 1000)
    assert _parse_tencent_ts('20251229134005') == exp
    assert _parse_tencent_ts('bad') is None and _parse_tencent_ts('') is None
