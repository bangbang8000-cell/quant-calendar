# -*- coding: utf-8 -*-
"""v7.30 FR-6: 周/月/年视图去截断，差集基于全量集合。"""
import pytest

import paths
from views_aggregator import ViewsAggregator


def _agg(all_dates, data):
    a = ViewsAggregator.__new__(ViewsAggregator)
    a.data_file = None
    a.all_dates = list(all_dates)
    a.daily_data = data
    a.real_dates = set(all_dates)
    a.own_dates = set(all_dates)
    a._cache = {}
    a._period_set_cache = {}
    a._frozen_cache = {}
    return a


def _rows(codes):
    return [{"stock": c, "name": c, "strategy_count": 1, "strategies": ["多因子策略"]}
            for c in codes]


@pytest.fixture(autouse=True)
def iso(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))


def test_month_out_uses_full_sets():
    dec = ["D%03d" % i for i in range(300)]
    overlap = ["N%03d" % i for i in range(40)]
    nov = ["N%03d" % i for i in range(350)] + overlap
    a = _agg(["2026-11-20", "2026-12-15"],
             {"2026-11-20": _rows(nov), "2026-12-15": _rows(dec)})
    v = a.get_month_view("2026-12-15")
    expect_out = set(nov) - set(dec)
    assert v["out_total"] == len(expect_out)
    assert v["out_total"] != len(nov) - 200
    assert v["sets"]["out"] == len(expect_out)
    out_codes = {s["code"] for s in v["stocks"] if s.get("reason") == "dropped"}
    assert not (out_codes & set(dec)), "已出池不得包含本期在池股票"


def test_year_out_uses_full_sets():
    y25 = ["Y%03d" % i for i in range(400)]
    overlap = ["O%03d" % i for i in range(50)]
    y26 = ["Z%03d" % i for i in range(300)] + overlap
    a = _agg(["2025-06-02", "2026-06-02"],
             {"2025-06-02": _rows(y25), "2026-06-02": _rows(y26)})
    v = a.get_year_view("2026-06-02")
    assert v["out_total"] == len(set(y25) - set(y26))
    assert v["out_total"] != len(y25) - 200


def test_week_union_matches_daily():
    a = _agg(["2026-12-01", "2026-12-02", "2026-12-03"],
             {"2026-12-01": _rows(["A", "B"]),
              "2026-12-02": _rows(["B", "C"]),
              "2026-12-03": _rows(["C", "D"])})
    v = a.get_week_view("2026-12-02")
    assert v["sets"]["in_pool"] == 4
    assert v["in_pool_count"] == 4
