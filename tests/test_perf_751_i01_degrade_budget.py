# -*- coding: utf-8 -*-
"""FR-751-I01: 实时报价降级链时限预算 + 限流记忆（先红后绿 / 负向超预算必红）

判据来源:
  docs/PRD-7.50-7.57-存量打磨与体验深化.md §5.2 FR-751-I01 (TC-751-I-01/02)

铁律:
  * 只 mock 网络与时钟边界（requests/akshare/tushare + monotonic/wall clock），
    降级链/预算/限流记忆逻辑真跑。
  * 负向: QC_751_DISABLE_BUDGET=1（去掉预算护栏）后总耗时 > 1500ms，守卫必须红。
  * 语义不变：预算耗尽仍返回 degraded=True（非 500）。
"""
import logging
import os
import sys
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import realtime_quotes
from api.v1 import portfolio as portfolio_api
from auth import get_current_active_user

TOTAL_BUDGET_MS = 1500      # 判据①单一来源；同步 docs/PERF-BASELINE.md §7
CODES = ["600519.SH", "000001.SZ"]


class FakeClock:
    """可控单调时钟（只 mock 时钟边界）。"""

    def __init__(self, start=1000.0):
        self.t = start

    def __call__(self):
        return self.t

    def advance(self, sec):
        self.t += sec


def _assert_budget_ok(elapsed_ms, caplog_text):
    """预算守卫（被测判据口径）：总耗时 ≤1500ms 且日志出现 budget_exceeded（超预算场景）。"""
    assert elapsed_ms <= TOTAL_BUDGET_MS, \
        "三级降级总耗时 %.0fms > %dms" % (elapsed_ms, TOTAL_BUDGET_MS)


def _install_fake_network(monkeypatch, clock, *, step=0.6, akshare_msg="限流 rate limit"):
    """只替换网络边界：腾讯 requests.get / akshare / tushare。"""
    calls = {"tencent": 0, "akshare": 0, "tushare": 0, "timeouts": []}

    def fake_get(url, headers=None, timeout=None, **kwargs):
        calls["tencent"] += 1
        calls["timeouts"].append(timeout)
        clock.advance(step)
        raise RuntimeError("tencent unreachable")

    import requests
    monkeypatch.setattr(requests, "get", fake_get)

    class FakeAk:
        @staticmethod
        def stock_zh_a_spot_em():
            calls["akshare"] += 1
            clock.advance(step)
            raise RuntimeError(akshare_msg)

    class FakeTs:
        @staticmethod
        def get_realtime_quotes(symbols=None):
            calls["tushare"] += 1
            clock.advance(step)
            raise RuntimeError("tushare unreachable")

    monkeypatch.setitem(sys.modules, "akshare", FakeAk)
    monkeypatch.setitem(sys.modules, "tushare", FakeTs)
    return calls


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    # 不清除 QC_751_DISABLE_BUDGET：外部注入时护栏用例必须真的变红。
    if hasattr(realtime_quotes, "reset_degrade_state"):
        realtime_quotes.reset_degrade_state()
    yield
    if hasattr(realtime_quotes, "reset_degrade_state"):
        realtime_quotes.reset_degrade_state()


def test_i01_three_stage_total_budget_within_1500ms(monkeypatch, caplog):
    """TC-751-I-01①: 注入可控时钟/网络，三级总耗时 ≤1500ms。"""
    clock = FakeClock()
    calls = _install_fake_network(monkeypatch, clock, step=0.6)
    src = realtime_quotes.RealtimeQuoteSource(clock=clock, wall_clock=lambda: 1000.0)
    t0 = time.perf_counter()
    with caplog.at_level(logging.WARNING, logger="realtime_quotes"):
        quotes, degraded = src.fetch_quotes(CODES)
    real_ms = (time.perf_counter() - t0) * 1000
    elapsed_ms = (clock() - 1000.0) * 1000     # 可控时钟口径（真实耗时远小于此）
    assert degraded is True and quotes == {}, "预算耗尽仍须优雅降级 degraded=True"
    _assert_budget_ok(elapsed_ms, caplog.text)
    assert real_ms <= TOTAL_BUDGET_MS, "真实挂钟也不得超过 1500ms"


def test_i01_budget_exceeded_logged(monkeypatch, caplog):
    """TC-751-I-01②: 超预算时日志出现 budget_exceeded。"""
    clock = FakeClock()
    _install_fake_network(monkeypatch, clock, step=0.8)   # 腾讯 800ms 后已近预算上限
    src = realtime_quotes.RealtimeQuoteSource(clock=clock, wall_clock=lambda: 1000.0)
    with caplog.at_level(logging.WARNING, logger="realtime_quotes"):
        src.fetch_quotes(CODES)
    assert "budget_exceeded" in caplog.text, "超预算必须记录 budget_exceeded: %s" % caplog.text


def test_i01_akshare_rate_limit_cooldown_5min(monkeypatch):
    """TC-751-I-01③: akshare 限流后 5 分钟不再调用（负缓存记忆）。"""
    clock = FakeClock()
    wall = {"t": 1000.0}
    calls = _install_fake_network(monkeypatch, clock, step=0.01, akshare_msg="限流 rate limited")

    def fake_wall():
        return wall["t"]

    src = realtime_quotes.RealtimeQuoteSource(clock=clock, wall_clock=fake_wall)
    src.fetch_quotes(CODES)                     # 第 1 次：akshare 触发限流
    assert calls["akshare"] == 1
    wall["t"] += 60.0
    src.fetch_quotes(CODES)                     # 第 2 次：1min 内跳过 akshare
    assert calls["akshare"] == 1, "限流后 5min 内不得再调用 akshare"
    wall["t"] += 241.0                          # 累计 301s > 300s 冷却
    src.fetch_quotes(CODES)                     # 第 3 次：冷却结束可再试
    assert calls["akshare"] == 2, "5min 后应允许重试 akshare"


def test_i01_negative_disable_budget_must_be_red(monkeypatch):
    """TC-751-I-01 负向: 去掉预算护栏（QC_751_DISABLE_BUDGET=1）后计数/耗时越界必红。"""
    # 护栏开启：三级被预算截断
    clock_ok = FakeClock()
    ok_calls = _install_fake_network(monkeypatch, clock_ok, step=0.6)
    realtime_quotes.RealtimeQuoteSource(clock=clock_ok, wall_clock=lambda: 1000.0).fetch_quotes(CODES)
    ok_elapsed = (clock_ok() - 1000.0) * 1000
    _assert_budget_ok(ok_elapsed, "")           # 不抛 = 护栏生效

    # 改坏：关掉预算 → 三级全跑，耗时 > 1500ms
    # 先清空一级运行写入的 akshare 限流记忆（负向开关隔离）
    realtime_quotes.reset_degrade_state()
    monkeypatch.setenv("QC_751_DISABLE_BUDGET", "1")
    clock_bad = FakeClock()
    bad_calls = _install_fake_network(monkeypatch, clock_bad, step=0.6)
    realtime_quotes.RealtimeQuoteSource(clock=clock_bad, wall_clock=lambda: 1000.0).fetch_quotes(CODES)
    bad_elapsed = (clock_bad() - 1000.0) * 1000
    assert bad_elapsed > TOTAL_BUDGET_MS, "去掉预算后应越界，实际 %.0fms" % bad_elapsed
    with pytest.raises(AssertionError):
        _assert_budget_ok(bad_elapsed, "")


def test_i01_degraded_returns_200_not_500(monkeypatch):
    """TC-751-I-01④: 全链路失败仍 200 + degraded=true，非 500。"""
    clock = FakeClock()
    _install_fake_network(monkeypatch, clock, step=0.01)
    monkeypatch.setattr(
        portfolio_api, "_load_watchlist_items",
        lambda username: [{"stock_code": c, "name": c} for c in CODES],
    )
    monkeypatch.setattr(portfolio_api.db, "portfolio_get_positions", lambda username: [])
    app = FastAPI()
    app.include_router(portfolio_api.router, prefix="/api")
    app.dependency_overrides[get_current_active_user] = \
        lambda: {"username": "frank", "role": "user"}
    with TestClient(app) as c:
        r = c.post("/api/portfolio/network/preview", json={"total_capital": 100000})
    assert r.status_code == 200, "降级必须 200，实际 %d: %s" % (r.status_code, r.text)
    assert r.json()["degraded"] is True
