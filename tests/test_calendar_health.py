# -*- coding: utf-8 -*-
"""v7.28 (FR-7.28-B8): 日历健康检查 — 缺口/来源异常进通知铃铛(签名去重)。"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import calendar_health as ch


class _FakeParser:
    def __init__(self, gaps, prov):
        self._gaps = gaps
        self._prov = prov

    def get_data_gaps(self):
        return self._gaps

    def get_available_dates(self):
        return ["2026-11-28"]

    def get_provenance_map(self, date):
        return self._prov


def test_health_collects_gaps_and_st_fallback():
    p = _FakeParser(
        [{"from": "2026-07-17", "to": "2026-10-12", "reason": "no_source_data"}],
        {"multifactor": {"provenance": "engine", "st_fallback": True},
         "industry_rotation": {"provenance": "engine", "st_filtered": True}})
    h = ch.collect_calendar_health(p)
    assert h["gap_count"] == 1
    assert h["st_fallbacks"] == ["multifactor"]
    assert h["latest_date"] == "2026-11-28"


def test_report_dedupes_by_signature(monkeypatch, tmp_path):
    monkeypatch.setattr(ch, "_state_path", lambda: str(tmp_path / "health.json"))
    calls = []
    import events
    monkeypatch.setattr(events, "log_system_notice",
                        lambda title, content, ok=False: calls.append(title) or True)
    p = _FakeParser([{"from": "2026-07-17", "to": "2026-10-12"}], {})
    ch.report_calendar_health(p)
    ch.report_calendar_health(p)
    assert len(calls) == 1, "同一缺口签名只提醒一次"


def test_report_no_notice_when_clean(monkeypatch, tmp_path):
    monkeypatch.setattr(ch, "_state_path", lambda: str(tmp_path / "health.json"))
    calls = []
    import events
    monkeypatch.setattr(events, "log_system_notice",
                        lambda *a, **k: calls.append(1) or True)
    ch.report_calendar_health(_FakeParser([], {}))
    assert calls == []
