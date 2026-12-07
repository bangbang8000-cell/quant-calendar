# -*- coding: utf-8 -*-
"""v7.30 FR-8: 调度校验严格口径 / 补齐未写出即失败 / 非核心空矩阵告警级。"""
import pytest

import calendar_sets as cs
import paths
import strategy_governance as gov
from scheduler import _helpers as H


class FakeAgg:
    def __init__(self, dates, day):
        self.all_dates = dates
        self._day = day

    def get_day_view(self, d):
        return dict(self._day)


@pytest.fixture(autouse=True)
def trade(monkeypatch):
    monkeypatch.setattr("stock_calendar.is_trade_date_str", lambda d: True)
    return True


def test_verify_strict_target_missing():
    agg = FakeAgg(["2026-12-03"], {"total": 5, "in_pool_count": 5})
    ok, detail = H.verify_day_ingest("2026-12-04", agg=agg)
    assert ok is False
    assert "2026-12-04" in detail and "日视图为空" in detail


def test_verify_empty_status_is_valid():
    agg = FakeAgg(["2026-12-04"], {"total": 0, "in_pool_count": 0, "status": "empty"})
    ok, detail = H.verify_day_ingest("2026-12-04", agg=agg)
    assert ok is True and "无入选" in detail


def test_verify_non_trading_fallback(monkeypatch):
    import datetime as _dt
    saturday = "2026-12-05"  # 周六
    assert _dt.datetime.strptime(saturday, "%Y-%m-%d").weekday() == 5
    monkeypatch.setattr("stock_calendar.is_trade_date_str", lambda d: d != saturday)
    agg = FakeAgg(["2026-12-04"], {"total": 3, "in_pool_count": 3})
    ok, detail = H.verify_day_ingest(saturday, agg=agg)
    assert ok is True and "原始请求 2026-12-05" in detail


def test_count_holdings_rows_reads_frozen(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    cs.write_sets(cs.build_sets("2026-12-04", {"A", "B", "C"}, set()))
    assert H.count_holdings_rows("2026-12-04") == 3


def test_non_core_empty_is_warning(monkeypatch):
    state = {"golden_triangle": {"enabled": True}}

    def boom(sid, as_of=None):
        raise ValueError("持仓矩阵为空")

    monkeypatch.setattr(gov, "get_state", lambda: state)
    monkeypatch.setattr(gov, "run_once", boom)
    ok, executed, errors = H.run_strategy_once(mode="nightly", signal_date="2026-12-04")
    assert ok is True and errors == []


def test_core_empty_is_error(monkeypatch):
    state = {"multi_factor": {"enabled": True}}

    def boom(sid, as_of=None):
        raise ValueError("持仓矩阵为空")

    monkeypatch.setattr(gov, "get_state", lambda: state)
    monkeypatch.setattr(gov, "run_once", boom)
    ok, executed, errors = H.run_strategy_once(mode="nightly", signal_date="2026-12-04")
    assert ok is False and len(errors) == 1
