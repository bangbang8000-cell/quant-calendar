# -*- coding: utf-8 -*-
"""v7.28 (PRD §5): 日历容器 API 契约测试。

覆盖: /api/calendar/strategies 注册表载荷 / 日视图增量字段 /
      共识动态分母 / compare 策略元信息。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth import get_current_active_user
from api.v1.calendar import router as calendar_router


def _client(monkeypatch, fake_parser=None):
    if fake_parser is not None:
        monkeypatch.setattr("api.v1.calendar.parser", fake_parser)
    app = FastAPI()
    app.include_router(calendar_router, prefix="/api")
    app.dependency_overrides[get_current_active_user] = \
        lambda: {"username": "admin", "role": "admin"}
    return TestClient(app)


class _FakeParser:
    def get_holdings_by_date(self, date, strategy=None, include_meta=False):
        return {
            "multifactor": {"name": "多因子策略",
                            "stocks": [{"code": "600000.SH", "name": "浦发银行"}],
                            "count": 1,
                            "provenance": {"provenance": "engine"}},
            "industry_rotation": {"name": "行业轮动策略",
                                  "stocks": [{"code": "600000.SH", "name": "浦发银行"}],
                                  "count": 1,
                                  "provenance": {"provenance": "engine"}},
        }

    def get_provenance_map(self, date):
        return {"multifactor": {"provenance": "engine", "as_of": date}}

    def get_consensus_meta(self, date):
        return {"denominator": 2, "kind": "effective",
                "active_strategies": ["multifactor", "industry_rotation"],
                "inherited": [], "missing": []}

    def get_data_gaps(self):
        return [{"from": "2026-07-17", "to": "2026-10-12", "reason": "no_source_data"}]

    def get_strategy_consensus(self, date):
        return [{"stock": "600000.SH", "name": "浦发银行", "strategy_count": 2,
                 "strategies": ["multifactor", "industry_rotation"],
                 "strategy_names": ["多因子策略", "行业轮动策略"],
                 "consensus_level": 1.0}]


def test_strategies_payload_from_registry(monkeypatch):
    c = _client(monkeypatch)
    r = c.get("/api/calendar/strategies")
    assert r.status_code == 200
    data = r.json()
    items = data["strategies"]
    assert [s["id"] for s in items] == [
        "multifactor", "industry_rotation", "index_enhance", "money_flow"]
    first = items[0]
    for field in ("name", "aliases", "calendar", "pool", "source", "card",
                  "strategy_id", "short_name", "type", "status"):
        assert field in first, field
    assert first["strategy_id"] == "multi_factor"
    assert data["legacy_mode"] is False


def test_calendar_date_incremental_fields(monkeypatch):
    c = _client(monkeypatch, _FakeParser())
    r = c.get("/api/calendar/2026-11-28")
    assert r.status_code == 200
    data = r.json()
    assert data["provenance"]["multifactor"]["provenance"] == "engine"
    assert data["consensus"]["denominator"] == 2
    assert data["data_gaps"][0]["from"] == "2026-07-17"
    assert data["holdings"]["multifactor"]["provenance"]


def test_consensus_dynamic_denominator(monkeypatch):
    c = _client(monkeypatch, _FakeParser())
    r = c.get("/api/calendar/2026-11-28/consensus")
    assert r.status_code == 200
    data = r.json()
    assert data["denominator"] == 2
    assert data["inherited"] == [] and data["missing"] == []
    assert data["consensus"][0]["consensus_level"] == 1.0


def test_compare_exposes_strategy_meta(monkeypatch):
    c = _client(monkeypatch, _FakeParser())
    r = c.get("/api/calendar/2026-11-28/compare")
    assert r.status_code == 200
    data = r.json()
    meta = data["strategies_meta"]
    assert meta["multifactor"]["name"] == "多因子策略"
    assert meta["multifactor"]["short_name"] == "多因子"
