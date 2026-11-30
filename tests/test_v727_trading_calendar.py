#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.27 (FR-3): 交易日历按年预取 + 落盘缓存 + 显式降级。"""
from datetime import date, datetime, timedelta

import pytest

import trading_calendar as tc


def _weekdays(year):
    out = []
    d = date(year, 1, 1)
    end = date(year, 12, 31)
    while d <= end:
        if d.weekday() < 5:
            out.append(d.strftime("%Y-%m-%d"))
        d += timedelta(days=1)
    return out


def _cal2026():
    """2026 年：周一到周五，剔除国庆 10/1~10/7（与真实口径一致的构造数据）。"""
    holiday = {"2026-10-%02d" % i for i in range(1, 8)}
    return {d for d in _weekdays(2026) if d not in holiday}


@pytest.fixture
def isolated_cal(tmp_path, monkeypatch):
    monkeypatch.setattr(tc, "_cache_dir", lambda: str(tmp_path))
    tc._mem.clear()
    tc.seed_known_trade_days([])
    calls = {"n": 0}

    def fake_fetch(year):
        calls["n"] += 1
        if year == 2026:
            return set(_cal2026()), "tushare"
        return set(), ""

    monkeypatch.setattr(tc, "_fetch_from_sources", fake_fetch)
    yield tmp_path, calls
    tc._mem.clear()
    tc.seed_known_trade_days([])


def test_national_day_window_closed(isolated_cal):
    for i in range(1, 8):
        assert tc.is_trade_day(date(2026, 10, i)) is False, "国庆 10/%d 应为非交易日" % i
    assert tc.is_trade_day(date(2026, 9, 30)) is True


def test_next_and_prev_across_holiday(isolated_cal):
    assert tc.next_trade_day(date(2026, 9, 30)).strftime("%Y-%m-%d") == "2026-10-08"
    assert tc.prev_trade_day(date(2026, 10, 8)).strftime("%Y-%m-%d") == "2026-09-30"
    assert tc.next_trade_date_str("2026-09-30") == "2026-10-08"
    assert tc.prev_trade_date_str("2026-10-08") == "2026-09-30"


def test_cache_hit_zero_network(isolated_cal):
    tmp_path, calls = isolated_cal
    assert tc.is_trade_day(date(2026, 10, 8)) is True
    assert calls["n"] >= 1
    # 落盘后重启进程（清内存）应命中缓存，不再访问数据源
    tc._mem.clear()
    before = calls["n"]
    assert tc.is_trade_day(date(2026, 10, 8)) is True
    assert calls["n"] == before, "磁盘缓存命中时不得再访问数据源"
    assert (tmp_path / "2026.json").is_file()


def test_sessions_between(isolated_cal):
    got = tc.sessions_between("2026-09-29", "2026-10-09")
    assert got[-1] == "2026-10-09"
    assert "2026-10-01" not in got and "2026-10-08" in got


def test_degraded_fallback_still_answers(tmp_path, monkeypatch):
    monkeypatch.setattr(tc, "_cache_dir", lambda: str(tmp_path))
    monkeypatch.setattr(tc, "_fetch_from_sources", lambda year: (set(), ""))
    tc._mem.clear()
    try:
        assert tc.is_trade_day(date(2026, 5, 1)) is True  # Friday 兜底
        assert tc.is_trade_day(date(2026, 5, 2)) is False  # Saturday
        assert tc.is_degraded() is True
        st = tc.status()
        assert st["degraded"] is True
        assert st["loaded_years"][0]["source"] == "fallback"
        # 降级不落盘，留待下次重试
        assert not (tmp_path / "2026.json").exists()
    finally:
        tc._mem.clear()


def test_corrupt_cache_refetches(tmp_path, monkeypatch):
    (tmp_path / "2026.json").write_text("{not-json", encoding="utf-8")
    monkeypatch.setattr(tc, "_cache_dir", lambda: str(tmp_path))
    monkeypatch.setattr(tc, "_fetch_from_sources", lambda year: (set(_cal2026()), "tushare"))
    tc._mem.clear()
    try:
        assert tc.is_trade_day(date(2026, 10, 8)) is True
        import json
        raw = json.loads((tmp_path / "2026.json").read_text(encoding="utf-8"))
        assert raw["year"] == 2026 and raw["source"] == "tushare"
    finally:
        tc._mem.clear()


def test_ensure_years_prefetch(tmp_path, monkeypatch):
    monkeypatch.setattr(tc, "_cache_dir", lambda: str(tmp_path))
    monkeypatch.setattr(tc, "_fetch_from_sources", lambda year: (set(_cal2026()), "tushare"))
    tc._mem.clear()
    try:
        out = tc.ensure_years([2026, 2027])
        assert out[2026] == "tushare"
        assert (tmp_path / "2026.json").is_file()
    finally:
        tc._mem.clear()


def test_known_trade_days_authoritative(isolated_cal):
    """已知交易日(真实持仓日)不受日历缺失影响。"""
    tc.seed_known_trade_days(["2026-01-01"])
    assert tc.is_trade_day(date(2026, 1, 1)) is True


def test_stock_calendar_wrapper_uses_calendar(monkeypatch):
    import stock_calendar
    monkeypatch.setattr(stock_calendar, "is_trade_day", lambda d: d.weekday() < 5)
    assert stock_calendar.next_trade_date_str("2026-11-27") == "2026-11-30"
    assert stock_calendar.prev_trade_date_str("2026-11-30") == "2026-11-27"
