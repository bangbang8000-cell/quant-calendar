# -*- coding: utf-8 -*-
"""FR-759-D01 / FR-759-D04: 指数取数并发化 + 缓存线程安全 + 同 key 单飞

判据来源:
  docs/PRD-v7.59-全站菜单加载速度优化.md  FR-759-D01 / D04
  docs/TEST-PLAN-v7.59-全站菜单加载速度优化.md  B 组

口径:
  * 只隔离磁盘边界与数据源 spy，不 mock 被测的并发/缓存/单飞逻辑。
  * OVERVIEW_CACHE_TTL_SEC=10 与数据新鲜度口径不变。
"""
import asyncio
import json
import time
from concurrent.futures import ThreadPoolExecutor

import cache as _cache
import market_data as md_mod


def _isolate_market_cache(monkeypatch, tmp_path):
    monkeypatch.setattr(md_mod, "CACHE_FILE", str(tmp_path / "market_cache.json"))
    monkeypatch.setattr(md_mod.market_data, "cache", {})


def test_market_overview_indices_fetched_concurrently(monkeypatch, tmp_path):
    """FR-759-D01: 6 个指数并发取数，耗时接近单次上游而非 6 次之和；输出顺序与字段不变。"""
    _isolate_market_cache(monkeypatch, tmp_path)
    calls = []

    def spy(ts_code, trade_date=None):
        calls.append(ts_code)
        time.sleep(0.2)
        return {
            "ts_code": ts_code,
            "trade_date": "20260115",
            "close": 3000.0,
            "pct_chg": 0.5,
            "change": 15.0,
            "vol": 100.0,
            "amount": 200.0,
            "data_source": "sxsc_tushare",
        }

    monkeypatch.setattr(md_mod.market_data.ds_manager, "get_index_daily", spy)

    t0 = time.perf_counter()
    overview = md_mod.market_data.get_market_overview("20260115")
    elapsed = time.perf_counter() - t0

    assert len(calls) == len(md_mod.INDEX_CONFIG)
    assert elapsed < 0.9, "6 指数仍近似串行: %.3fs" % elapsed
    assert [i["code"] for i in overview["indices"]] == [
        cfg["code"] for cfg in md_mod.INDEX_CONFIG.values()
    ], "输出顺序必须与 INDEX_CONFIG 一致"
    assert all(i["data_source"] == "sxsc_tushare" for i in overview["indices"])
    assert overview["is_mock"] is False
    assert overview["market_sentiment"]["type"] == "weak_bull"


def test_market_overview_ttl_unchanged(monkeypatch, tmp_path):
    """FR-759-D01: 聚合缓存 TTL 仍为 10s，warm 命中不重复触达上游。"""
    from api.v1 import market as market_api

    _isolate_market_cache(monkeypatch, tmp_path)
    monkeypatch.setattr(_cache, "CACHE_FILE", str(tmp_path / "cache.json"))
    _cache.clear()
    market_api.overview_swr.clear()
    calls = []

    def spy(date=None):
        calls.append(date)
        return {"success": True, "date": date or "latest", "indices": []}

    monkeypatch.setattr(market_api.market_data, "get_market_overview", spy)
    assert market_api.OVERVIEW_CACHE_TTL_SEC == 10, "TTL 不得随优化改动"

    first = asyncio.run(market_api.get_market_overview("20260115"))
    second = asyncio.run(market_api.get_market_overview("20260115"))
    assert len(calls) == 1
    assert first["cache_hit"] == 0 and second["cache_hit"] == 1
    _cache.clear()
    market_api.overview_swr.clear()


def test_singleflight_eight_concurrent_same_key(monkeypatch, tmp_path):
    """FR-759-D04: 8 并发同 key 只执行 1 次上游计算，且结果一致。"""
    monkeypatch.setattr(_cache, "CACHE_FILE", str(tmp_path / "cache.json"))
    _cache.clear()
    calls = []

    def producer():
        calls.append(1)
        time.sleep(0.15)
        return {"value": "singleflight"}

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(
            lambda _: _cache.cached_singleflight("v759:probe", 10, producer),
            range(8),
        ))
    assert len(calls) == 1, "8 并发同 key 上游调用=%d，应为 1" % len(calls)
    assert all(r[0] == {"value": "singleflight"} for r in results)
    assert sum(1 for r in results if r[1]) == 0
    assert sum(1 for r in results if r[2] == "upstream") == 1
    assert sum(1 for r in results if r[2] == "queue") == 7
    _cache.clear()


def test_concurrent_index_cache_writes_thread_safe(monkeypatch, tmp_path):
    """FR-759-D04: 多线程并发刷新指数缓存，磁盘 JSON 不损坏且条目完整。"""
    _isolate_market_cache(monkeypatch, tmp_path)
    cache_path = tmp_path / "market_cache.json"
    calls = []

    def spy(ts_code, trade_date=None):
        calls.append(ts_code)
        time.sleep(0.01)
        return {"ts_code": ts_code, "close": 1234.5, "trade_date": "20260115",
                "data_source": "sxsc_tushare"}

    monkeypatch.setattr(md_mod.market_data.ds_manager, "get_index_daily", spy)
    codes = [cfg["code"] for cfg in md_mod.INDEX_CONFIG.values()] * 4

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda c: md_mod.market_data.get_index_daily(c, "20260115"), codes))

    assert len(results) == 24
    assert all(r["close"] == 1234.5 for r in results)
    with open(cache_path, "r", encoding="utf-8") as f:
        persisted = json.load(f)
    assert len(persisted) == len(md_mod.INDEX_CONFIG), "并发写后缓存条目数异常: %d" % len(persisted)
    assert len(calls) == len(md_mod.INDEX_CONFIG), "热点缓存并发命中应收敛上游调用"
