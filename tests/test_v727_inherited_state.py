#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.27 (FR-5): 继承/缺失 provenance 判定、状态枚举、手动生成语义。"""
import asyncio
import os
from unittest.mock import patch

import pytest

from views_aggregator import ViewsAggregator, views_aggregator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _mk_agg(all_dates, real_dates, data):
    agg = ViewsAggregator.__new__(ViewsAggregator)
    agg.data_file = None
    agg.all_dates = list(all_dates)
    agg.real_dates = set(real_dates)
    agg.daily_data = data
    agg._cache = {}
    agg._period_set_cache = {}
    return agg


def _rows(*codes):
    return [{"stock": c, "name": c, "strategy_count": 1, "strategies": ["多因子策略"]} for c in codes]


def test_real_day_with_same_set_is_not_inherited():
    """真实数据日、集合与上一日相同 → 不是继承，new=0 是真实 0。"""
    agg = _mk_agg(
        ["2026-11-27", "2026-11-30"],
        {"2026-11-27", "2026-11-30"},
        {"2026-11-27": _rows("A", "B"), "2026-11-30": _rows("A", "B")},
    )
    assert agg.is_inherited_day("2026-11-30") is False
    v = agg.get_day_view("2026-11-30")
    assert v["has_own_data"] is True
    assert v["data_inherited"] is False
    assert v["data_missing"] is False


def test_non_real_day_with_prev_is_inherited():
    agg = _mk_agg(
        ["2026-11-27", "2026-11-30"],
        {"2026-11-27"},
        {"2026-11-27": _rows("A", "B"), "2026-11-30": _rows("A", "B")},
    )
    assert agg.is_inherited_day("2026-11-30") is True
    v = agg.get_day_view("2026-11-30")
    assert v["has_own_data"] is False
    assert v["data_inherited"] is True
    assert v["inherited_from"] == "2026-11-27"


def test_missing_day_has_no_own_data_and_no_inheritance():
    agg = _mk_agg(["2026-11-27", "2026-11-30"], {"2026-11-27"},
                  {"2026-11-27": _rows("A"), "2026-11-30": []})
    v = agg.get_day_view("2026-11-30")
    assert v["has_own_data"] is False
    assert v["data_inherited"] is False
    assert v["data_missing"] is True


def test_backfilled_marker_detected(tmp_path, monkeypatch):
    import paths
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    (tmp_path / "holdings" / "2026-11-30").mkdir(parents=True)
    (tmp_path / "holdings" / "2026-11-30" / ".backfilled").write_text("x", encoding="utf-8")
    agg = _mk_agg(["2026-11-30"], {"2026-11-30"}, {"2026-11-30": _rows("A")})
    assert agg.is_backfilled("2026-11-30") is True
    assert agg.get_day_view("2026-11-30")["backfilled"] is True


def _patch_status(monkeypatch, view, trading=True):
    import api.v1.views as V
    monkeypatch.setattr("stock_calendar.is_trade_date_str", lambda d: trading)
    monkeypatch.setattr(V.views_aggregator, "get_day_view", lambda d: dict(view))
    monkeypatch.setattr(V.views_aggregator, "has_own_data", lambda d: bool(view.get("has_own_data")))
    monkeypatch.setattr(V, "_last_strategy_error", lambda d: "")
    return V


def test_status_inherited_can_generate(monkeypatch):
    V = _patch_status(monkeypatch, {
        "total": 2, "has_own_data": False, "data_inherited": True,
        "inherited_from": "2026-11-27", "backfilled": False})
    res = asyncio.run(V.view_status("2026-11-30"))
    assert res["status"] == "inherited"
    assert res["can_generate"] is True
    assert "2026-11-27" in res["reason"]


def test_status_ok_when_own_data(monkeypatch):
    V = _patch_status(monkeypatch, {
        "total": 3, "has_own_data": True, "data_inherited": False,
        "inherited_from": None, "backfilled": False})
    res = asyncio.run(V.view_status("2026-11-30"))
    assert res["status"] == "ok" and res["can_generate"] is False


def test_status_not_generated(monkeypatch):
    V = _patch_status(monkeypatch, {
        "total": 0, "has_own_data": False, "data_inherited": False,
        "inherited_from": None, "backfilled": False})
    res = asyncio.run(V.view_status("2026-11-30"))
    assert res["status"] == "not_generated" and res["can_generate"] is True


def test_status_non_trading(monkeypatch):
    V = _patch_status(monkeypatch, {"total": 0}, trading=False)
    res = asyncio.run(V.view_status("2026-11-29"))
    assert res["status"] == "non_trading_day" and res["can_generate"] is False


class _DummyThread:
    def __init__(self, *a, **k):
        pass

    def start(self):
        pass


def test_generate_today_backfill_writes_today(monkeypatch):
    import api.v1.views as V
    monkeypatch.setattr("stock_calendar.is_trade_date_str", lambda d: True)
    monkeypatch.setattr("stock_calendar.prev_trade_date_str", lambda d: "2026-11-27")
    monkeypatch.setattr("timeutil.cst_today", lambda: "2026-11-30")
    monkeypatch.setattr(V.views_aggregator, "has_own_data", lambda d: False)
    monkeypatch.setattr(V.threading, "Thread", _DummyThread)
    res = asyncio.run(V.generate_today_holdings(_={}))
    assert res["mode"] == "backfill"
    assert res["target_date"] == "2026-11-30"
    assert res["signal_date"] == "2026-11-27"


def test_generate_today_noop_when_own_data(monkeypatch):
    import api.v1.views as V
    monkeypatch.setattr("stock_calendar.is_trade_date_str", lambda d: True)
    monkeypatch.setattr("stock_calendar.prev_trade_date_str", lambda d: "2026-11-27")
    monkeypatch.setattr("timeutil.cst_today", lambda: "2026-11-30")
    monkeypatch.setattr(V.views_aggregator, "has_own_data", lambda d: True)
    res = asyncio.run(V.generate_today_holdings(_={}))
    assert res["mode"] == "noop"


def test_status_source_guard():
    src = open(os.path.join(ROOT, "backend", "api", "v1", "views.py"), encoding="utf-8").read()
    for status in ("non_trading_day", "inherited", "not_generated", "failed"):
        assert "'%s'" % status in src
    assert "mode': 'backfill'" in src or "mode='backfill'" in src
    agg = open(os.path.join(ROOT, "backend", "views_aggregator.py"), encoding="utf-8").read()
    assert "self.real_dates = set(getattr(parser, 'date_list', None) or [])" in agg
    assert "def has_own_data(" in agg
