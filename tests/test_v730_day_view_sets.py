# -*- coding: utf-8 -*-
"""v7.30 FR-5: 日视图四集合与状态机。"""
import pytest

import calendar_sets as cs
import paths
from views_aggregator import ViewsAggregator


def _agg(all_dates, own_dates, data):
    a = ViewsAggregator.__new__(ViewsAggregator)
    a.data_file = None
    a.all_dates = list(all_dates)
    a.daily_data = data
    a.real_dates = set(own_dates)
    a.own_dates = set(own_dates)
    a._cache = {}
    a._period_set_cache = {}
    a._frozen_cache = {}
    return a


def _rows(*codes):
    return [{"stock": c, "name": c, "strategy_count": 1, "strategies": ["多因子策略"]}
            for c in codes]


@pytest.fixture(autouse=True)
def iso(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    # 测试日期均按交易日处理
    monkeypatch.setattr("stock_calendar.is_trade_date_str", lambda d: True)
    return tmp_path


def test_fresh_sets_self_consistent():
    a = _agg(["2026-12-03", "2026-12-04"], {"2026-12-03", "2026-12-04"},
             {"2026-12-03": _rows("A", "B"), "2026-12-04": _rows("B", "C")})
    v = a.get_day_view("2026-12-04")
    assert v["status"] == "fresh"
    assert v["sets"] == {"all": 3, "in_pool": 2, "new": 1, "current": 1, "out": 1}
    assert v["sets"]["new"] + v["sets"]["current"] == v["sets"]["in_pool"]
    assert v["total"] == v["sets"]["in_pool"] + v["sets"]["out"]
    assert {s["code"] for s in v["stocks"] if s["reason"] == "new"} == {"C"}


def test_empty_status():
    a = _agg(["2026-12-03", "2026-12-04"], {"2026-12-03", "2026-12-04"},
             {"2026-12-03": _rows("A"), "2026-12-04": []})
    v = a.get_day_view("2026-12-04")
    assert v["status"] == "empty"
    assert v["has_own_data"] is True
    assert v["total"] == 0
    assert v["sets"] == {"all": 0, "in_pool": 0, "new": 0, "current": 0, "out": 0}


def test_missing_status_returns_null_sets():
    a = _agg(["2026-12-03", "2026-12-04"], {"2026-12-03"},
             {"2026-12-03": _rows("A"), "2026-12-04": []})
    v = a.get_day_view("2026-12-04")
    assert v["status"] == "missing"
    assert v["sets"]["new"] is None and v["sets"]["out"] is None
    assert v["data_missing"] is True


def test_inherited_fallback_not_counted():
    a = _agg(["2026-12-03", "2026-12-04"], {"2026-12-03"},
             {"2026-12-03": _rows("A", "B"), "2026-12-04": _rows("A", "B")})
    v = a.get_day_view("2026-12-04")
    assert v["status"] == "inherited_fallback"
    assert v["data_inherited"] is True
    assert v["sets"]["new"] is None and v["sets"]["out"] is None
    assert v["sets"]["in_pool"] == 2


def test_frozen_wins_when_legacy_own_missing():
    cs.write_sets(cs.build_sets("2026-12-04", {"A", "B", "C"}, {"B", "D"},
                                prev_date="2026-12-03"))
    # 旧格式目录未标记 own（解析器修复前/无目录场景），仍应以冻结集合为准
    a = _agg(["2026-12-03", "2026-12-04"], {"2026-12-03"},
             {"2026-12-03": _rows("B", "D"), "2026-12-04": _rows("B", "D")})
    v = a.get_day_view("2026-12-04")
    assert v["status"] == "fresh"
    assert v["frozen"] is True
    assert v["has_own_data"] is False
    assert v["sets"] == {"all": 4, "in_pool": 3, "new": 2, "current": 1, "out": 1}


def test_frozen_sets_survive_rerun():
    cs.write_sets(cs.build_sets("2026-12-04", {"A", "B", "C"}, {"B", "D"},
                                prev_date="2026-12-03"))
    a = _agg(["2026-12-03", "2026-12-04"], {"2026-12-03", "2026-12-04"},
             {"2026-12-03": _rows("B", "D"), "2026-12-04": _rows("A", "B", "C")})
    first = a.get_day_view("2026-12-04")
    # 后续夜间任务把当日集合改成 A/Z（模拟覆盖）
    a.daily_data["2026-12-04"] = _rows("A", "Z")
    a._cache.clear()
    second = a.get_day_view("2026-12-04")
    assert first["sets"] == second["sets"], "冻结集合不得被后续覆盖"
    assert second["frozen"] is True and second["revision"] == 1
