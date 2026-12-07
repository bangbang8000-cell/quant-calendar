# -*- coding: utf-8 -*-
"""v7.30 FR-9: 日历降级时不产生缺口误报。"""
import pytest

import calendar_health
import data_parser
import paths


@pytest.fixture(autouse=True)
def iso(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(data_parser, "DATA_DIR", str(tmp_path / "external"))
    return tmp_path


def _bare_parser():
    p = data_parser.DataParser.__new__(data_parser.DataParser)
    p.date_list = ["2026-02-10", "2026-02-25"]
    p.config = {}
    p.holdings_data = {}
    p.own_dates = set(p.date_list)
    p._gaps_cache = None
    p._gaps_degraded = False
    p._gaps_raw = []
    return p


def test_degraded_calendar_reports_no_gaps(monkeypatch):
    p = _bare_parser()
    monkeypatch.setattr(p, "_weekday_sessions",
                        staticmethod(lambda s, e: iter([])))
    gaps = p.get_data_gaps()
    state = p.get_gap_state()
    assert gaps == []
    assert state["degraded"] is True
    assert state["gap_count"] == 0


def test_health_exposes_degraded(tmp_path, monkeypatch):
    p = _bare_parser()
    monkeypatch.setattr(p, "_weekday_sessions",
                        staticmethod(lambda s, e: iter([])))
    p.get_available_dates = lambda: ["2026-02-10", "2026-02-25"]
    p.get_provenance_map = lambda d: {}
    health = calendar_health.collect_calendar_health(p)
    assert health["calendar_degraded"] is True
    assert health["gap_count"] == 0


def test_weekday_sessions_returns_days():
    p = _bare_parser()
    days = list(p._weekday_sessions("2026-02-09", "2026-02-13"))
    assert days == ["2026-02-09", "2026-02-10", "2026-02-11",
                    "2026-02-12", "2026-02-13"]
