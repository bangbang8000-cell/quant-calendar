# -*- coding: utf-8 -*-
"""FR-759-D05: /api/market/overview 过期后台刷新（SWR）门禁

大师 2026-12-31 拍板口径：TTL 10s 数值不变，过期先返回上次值并后台单飞刷新。
缓存单一来源复用 backend/cache.py（FR-751-E01）。
"""
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

import cache as _cache
from api.v1 import market as market_api
from market_overview_swr import OverviewSWRCache

KEY = 'overview:date=latest'


def _reset():
    _cache.clear()
    market_api.overview_swr.clear()


def test_ttl_constant_unchanged():
    assert market_api.OVERVIEW_CACHE_TTL_SEC == 10
    assert market_api.overview_swr.ttl_sec == 10


def _wait_bg_drained(timeout_s=5.0):
    """等待 overview_swr 后台刷新线程全部结束再清缓存。

    _bg.discard 发生在 cache.set 之后（market_overview_swr._bg_refresh），
    集合排空即保证本用例触发的后台线程不会再往 cache 写值 —— 否则线程
    可能晚于下一用例的 _reset() 完成 set，把残留写回去（CI 慢负载下
    test_cold_eight_concurrent_singleflight 上游调用=0 的竞态真红）。
    """
    swr = market_api.overview_swr
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        with swr._lock:
            if not swr._bg:
                return
        time.sleep(0.02)


def test_expired_returns_stale_immediately_and_refreshes_in_background(monkeypatch):
    """过期命中必须 <100ms 返回旧值，并在后台只刷新一次。"""
    _reset()
    calls = []
    slow = [True]

    def spy(date=None):
        n = len(calls) + 1
        calls.append(n)
        if slow[0]:
            time.sleep(0.3)  # 模拟上游 5s 级慢响应的收缩版
        return {"success": True, "version": n, "indices": []}

    monkeypatch.setattr(market_api.market_data, "get_market_overview", spy)
    first = asyncio.run(market_api.get_market_overview())
    assert first["version"] == 1 and first["cache_hit"] == 0

    slow[0] = False
    _cache.delete(KEY)  # 仅令主缓存过期，保留 <key>:swr 上次值

    t0 = time.perf_counter()
    stale = asyncio.run(market_api.get_market_overview())
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.1, "过期命中被上游阻塞: %.3fs" % elapsed
    assert stale["version"] == 1 and stale["cache_hit"] == 1

    for _ in range(60):
        fresh = asyncio.run(market_api.get_market_overview())
        if fresh["version"] == 2:
            break
        time.sleep(0.05)
    assert fresh["version"] == 2, "后台刷新未写入新值"
    assert len(calls) == 2, "后台刷新应单飞，实际调用=%d" % len(calls)
    _wait_bg_drained()
    _reset()


def test_cold_eight_concurrent_singleflight(monkeypatch):
    """首次冷启动无旧值时，8 并发同 key 仍只执行一次上游。"""
    _wait_bg_drained()  # 防御：前序用例的后台线程晚到写回会假命中缓存
    _reset()
    calls = []

    def spy(date=None):
        calls.append(1)
        time.sleep(0.15)
        return {"success": True, "version": 1, "indices": []}

    monkeypatch.setattr(market_api.market_data, "get_market_overview", spy)
    with ThreadPoolExecutor(max_workers=8) as pool:
        res = list(pool.map(
            lambda _: asyncio.run(market_api.get_market_overview()), range(8)))
    assert len(calls) == 1, "冷启动单飞失败，上游调用=%d" % len(calls)
    assert all(r["version"] == 1 for r in res)
    _reset()


def test_background_refresh_failure_keeps_last_value():
    """后台刷新异常时保留上次值，不破坏页面响应。"""
    _reset()
    c = OverviewSWRCache(10)
    c.get('k', lambda: {'v': 1})
    _cache.delete('k')

    def failing():
        raise RuntimeError('upstream down')

    val, hit, phase = c.get('k', failing)
    assert val == {'v': 1} and hit == 1 and phase == 'stale'
    for _ in range(20):
        with c._lock:
            if 'k' not in c._bg:
                break
        time.sleep(0.02)
    assert c.get('k', lambda: {'v': 2})[0] == {'v': 1}
    _reset()
