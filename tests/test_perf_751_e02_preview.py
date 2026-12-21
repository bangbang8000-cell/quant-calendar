# -*- coding: utf-8 -*-
"""FR-751-E02: network/preview 报价快照 + 负缓存，单飞 key 含 user（先红后绿）

判据来源:
  docs/PRD-7.50-7.57-存量打磨与体验深化.md §5.2 FR-751-E02 (TC-751-E-03/04/05)

铁律:
  * 只 mock 外部边界：RealtimeQuoteSource.fetch_quotes = 外部行情源 spy；
    缓存/单飞/越权隔离逻辑真跑。
  * 单飞 key 必须含 username —— 跨 user 同 codes 不得共享（越权断言）。
  * degraded 一致；T1_FORBIDDEN 不被绕过（data_tier 契约 + 源码禁词断言）。
"""
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import cache
import data_tier
import realtime_quotes
from api.v1 import portfolio as portfolio_api
from auth import get_current_active_user

CODES = ["600519.SH", "000001.SZ"]
_QUOTE_TTL_ASSERT_SEC = 3  # 判据①：3 秒内复用


@pytest.fixture(autouse=True)
def _isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(cache, "CACHE_FILE", str(tmp_path / "cache.json"))
    cache.clear()
    yield
    cache.clear()


def _client(username):
    app = FastAPI()
    app.include_router(portfolio_api.router, prefix="/api")
    app.dependency_overrides[get_current_active_user] = \
        (lambda u=username: {"username": u, "role": "user"})
    return TestClient(app)


def _stub_inputs(monkeypatch):
    """外部依赖（自选/持仓读）固定，隔离出报价快照逻辑。"""
    monkeypatch.setattr(
        portfolio_api, "_load_watchlist_items",
        lambda username: [{"stock_code": c, "name": c} for c in CODES],
    )
    monkeypatch.setattr(
        portfolio_api.db, "portfolio_get_positions", lambda username: [],
    )


def _spy_quotes(monkeypatch, calls, result=None, delay=0.01):
    """外部行情源 spy（只 mock 边界），返回 (quotes, degraded)。"""
    payload = result if result is not None else (
        {c: {"price": 10.0, "pre_close": 9.5} for c in CODES}, False
    )

    def spy(self, codes):
        calls.append(list(codes))
        time.sleep(delay)
        return payload
    monkeypatch.setattr(realtime_quotes.RealtimeQuoteSource, "fetch_quotes", spy)


def _preview(client):
    r = client.post("/api/portfolio/network/preview", json={"total_capital": 100000})
    assert r.status_code == 200, r.text
    return r.json()


def test_e02_same_user_same_codes_two_previews_one_fetch(monkeypatch):
    """TC-751-E-03: 3s 内同 user 同 codes 两次 preview，fetch_quotes 调用 = 1。"""
    _stub_inputs(monkeypatch)
    calls = []
    _spy_quotes(monkeypatch, calls)
    client = _client("alice")
    r1 = _preview(client)
    r2 = _preview(client)
    assert len(calls) == 1, "同 user 同 codes 3s 内应复用报价快照，实际 fetch=%d" % len(calls)
    assert r1["degraded"] is False and r2["degraded"] is False


def test_e02_cross_user_same_codes_must_not_share_cache(monkeypatch):
    """TC-751-E-04 越权断言: 跨 user 同 codes 不得命中同一缓存（单飞 key 含 user）。

    本用例是安全护栏：alice 先请求，bob 同 codes 请求必须再次取价（计数 = 2）。
    若实现把 user 漏出 key，则 bob 会命中 alice 快照 → 计数 = 1 → 本用例红。
    """
    _stub_inputs(monkeypatch)
    calls = []
    _spy_quotes(monkeypatch, calls)
    a = _preview(_client("alice"))
    b = _preview(_client("bob"))
    assert a["success"] and b["success"]
    assert len(calls) == 2, (
        "跨 user 同 codes 不得命中同一缓存（越权）；实际 fetch=%d，期望 2" % len(calls)
    )


def test_e02_degraded_result_negative_cached_and_consistent(monkeypatch):
    """降级结果负缓存：同 user 同 codes 两次均 degraded=True，但只取价一次。"""
    _stub_inputs(monkeypatch)
    calls = []
    _spy_quotes(monkeypatch, calls, result=({}, True))
    client = _client("carol")
    r1 = _preview(client)
    r2 = _preview(client)
    assert len(calls) == 1, "降级结果也应负缓存，避免反复打挂掉的上游"
    assert r1["degraded"] is True and r2["degraded"] is True, "degraded 必须与真实降级一致"
    assert "现价不可达" in (r1.get("note") or "")


def test_e02_t1_forbidden_not_bypassed(monkeypatch):
    """TC-751-E-05: 缓存路径不得绕过 T1 禁入契约；degraded 口径一致。"""
    # 契约常量仍生效（Fuyao 禁入 T1 核心含实时报价）
    assert data_tier.tier_of("realtime_quote") == data_tier.TIER_CORE
    assert data_tier.is_forbidden_in_core("fuyao") is True
    assert "fuyao" not in data_tier.filter_t1_sources(["fuyao", "tushare", "akshare"])
    # 报价降级链源码不得引入禁入源（防缓存改动顺手引入）
    src = open(realtime_quotes.__file__, encoding="utf-8").read()
    assert "fuyao" not in src.lower(), "实时报价链禁止出现 fuyao（T1_FORBIDDEN）"

    _stub_inputs(monkeypatch)
    calls = []
    _spy_quotes(monkeypatch, calls, result=({}, True))
    r = _preview(_client("dave"))
    assert r["degraded"] is True


def test_e02_warm_latency_within_2000ms(monkeypatch):
    """warm 态响应 ≤2000ms（判据②）。"""
    _stub_inputs(monkeypatch)
    calls = []
    _spy_quotes(monkeypatch, calls, delay=0.02)
    client = _client("erin")
    _preview(client)  # warm up
    t0 = time.perf_counter()
    _preview(client)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert elapsed_ms <= 2000, "warm preview 耗时 %.0fms > 2000ms" % elapsed_ms
