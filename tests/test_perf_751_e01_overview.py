# -*- coding: utf-8 -*-
"""FR-751-E01: market/overview 聚合缓存 + 单飞（先红后绿 / 负向改坏即红）

判据来源:
  docs/PRD-7.50-7.57-存量打磨与体验深化.md §5.2 FR-751-E01
  docs/DEV&TEST-PLAN-7.50-7.57-存量打磨与体验深化.md §3.2 TC-751-E-01/E-02

铁律:
  * 只 mock 外部边界（数据源函数 = 外部数据源 spy），不 mock 被测的缓存/单飞逻辑。
  * 复用 backend/cache.py（namespace + data_version 单一来源），不自建缓存。
  * 负向: QC_751_NO_SINGLEFLIGHT=1 时并发调用计数必须 > 1（改坏即红）。
"""
import asyncio
import math
import os
import time

import pytest

# conftest 已把 backend 加入 sys.path
import cache
from api.v1 import market as market_api


WARM_P95_LIMIT_MS = 800          # FR-751-E01 判据②；单一来源同步 docs/PERF-BASELINE.md §7
_DATE = "2026-01-15"


def _p95(values):
    vals = sorted(float(v) for v in values)
    if not vals:
        return 0.0
    if len(vals) == 1:
        return vals[0]
    return vals[max(0, math.ceil(0.95 * len(vals)) - 1)]


@pytest.fixture(autouse=True)
def _isolated_cache(monkeypatch, tmp_path):
    """只重定向磁盘边界（外部 IO），缓存/单飞逻辑真跑。

    不清除 QC_751_NO_SINGLEFLIGHT：外部注入该开关时，"护栏用例"必须真的变红。
    """
    monkeypatch.setattr(cache, "CACHE_FILE", str(tmp_path / "cache.json"))
    cache.clear()
    yield
    cache.clear()


def _spy_source(monkeypatch, calls, delay=0.05):
    """外部数据源 spy：记录调用次数并模拟秒级取数（只 mock 边界）。"""
    def spy(date=None):
        calls.append(date)
        time.sleep(delay)
        return {"success": True, "date": date or "latest", "indices": []}
    monkeypatch.setattr(market_api.market_data, "get_market_overview", spy)


def test_e01_concurrent_five_same_date_single_source_call(monkeypatch):
    """TC-751-E-01: 并发 5 个同参请求，外部数据源调用计数 = 1。"""
    calls = []
    _spy_source(monkeypatch, calls)

    async def _run():
        return await asyncio.gather(*[
            market_api.get_market_overview(_DATE) for _ in range(5)
        ])

    results = asyncio.run(_run())
    assert len(results) == 5
    assert len(calls) == 1, "同 date 并发 5 请求必须合并为一次外部取数，实际=%d" % len(calls)


def test_e01_warm_p95_within_800ms_and_cache_hit_field(monkeypatch):
    """TC-751-E-01: warm P95 ≤800ms，且响应含 cache_hit(0/1)。冷启动首请求 cache_hit=0。"""
    calls = []
    _spy_source(monkeypatch, calls, delay=0.03)

    cold = asyncio.run(market_api.get_market_overview(_DATE))
    assert "cache_hit" in cold, "响应必须含 cache_hit 字段(0/1)"
    assert cold["cache_hit"] in (0, 1)

    times_ms = []
    for _ in range(8):
        t0 = time.perf_counter()
        warm = asyncio.run(market_api.get_market_overview(_DATE))
        times_ms.append((time.perf_counter() - t0) * 1000)
        assert warm["cache_hit"] == 1, "warm 请求必须 cache_hit=1"
    assert len(calls) == 1, "warm 请求不得再次触达外部数据源"
    p95 = _p95(times_ms)
    assert p95 <= WARM_P95_LIMIT_MS, "warm P95=%.1fms > %dms" % (p95, WARM_P95_LIMIT_MS)


def test_e01_different_date_not_collapsed(monkeypatch):
    """同参合并，不同 date 不合并（缓存 key 必须含 date）。"""
    calls = []
    _spy_source(monkeypatch, calls, delay=0.0)
    asyncio.run(market_api.get_market_overview("2026-01-15"))
    asyncio.run(market_api.get_market_overview("2026-01-16"))
    assert len(calls) == 2, "不同 date 不得命中同一缓存条目"


def test_751_constants_single_source_synced_to_baseline():
    """单一来源铁律：代码常量 == 测试常量 == PERF-BASELINE.md §7 清单。"""
    from pathlib import Path
    import realtime_quotes as rq
    from api.v1 import portfolio as pf

    assert market_api.OVERVIEW_CACHE_TTL_SEC == 10
    assert pf.QUOTE_SNAPSHOT_TTL_SEC == 3
    assert rq.DEGRADE_TOTAL_BUDGET_S * 1000 == 1500
    doc = (Path(__file__).resolve().parent.parent / "docs" / "PERF-BASELINE.md").read_text(
        encoding="utf-8")
    for token in ("10s", "3s", "1.5s", "800ms", "1500ms", "cache_hit", "budget_exceeded"):
        assert token in doc, "PERF-BASELINE.md §7 未同步: %s" % token


def test_e01_negative_no_singleflight_must_be_red(monkeypatch):
    """TC-751-E-02 负向：去掉单飞（QC_751_NO_SINGLEFLIGHT=1）后计数 > 1 必红。

    本用例自身通过"注入后计数 > 1 即断言成立"来证明单飞是有效护栏：
    绿 = 单飞存在时计数=1（见 test_e01_concurrent...）；红 = 关掉单飞护栏后守卫函数抛错。
    """
    def _guard(count):
        assert count == 1, "单飞失效：并发同参外部调用计数=%d > 1" % count

    # 单飞开启：守卫通过
    calls = []
    _spy_source(monkeypatch, calls)

    async def _run():
        return await asyncio.gather(*[market_api.get_market_overview(_DATE) for _ in range(5)])
    asyncio.run(_run())
    _guard(len(calls))  # 不抛 = 单飞生效

    # 关掉单飞（改坏）：计数必须 >1，守卫必须抛错 = 负向必红
    monkeypatch.setenv("QC_751_NO_SINGLEFLIGHT", "1")
    cache.clear()
    bad_calls = []
    _spy_source(monkeypatch, bad_calls)

    async def _run_bad():
        return await asyncio.gather(*[market_api.get_market_overview(_DATE) for _ in range(5)])
    asyncio.run(_run_bad())
    assert len(bad_calls) > 1, "去掉单飞后应触发惊群，实际计数=%d" % len(bad_calls)
    with pytest.raises(AssertionError):
        _guard(len(bad_calls))
