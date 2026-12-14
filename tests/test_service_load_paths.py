#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""覆盖 service 层真实取数/周期聚合路径（v7.40 回归补丁）。

背景：此前的 API 测试把取数函数整个 mock 掉（monkeypatch `_load_frame`），
于是 `frames/service._load` 里的 `from ..periods import ...` 越界导入长期不被发现，
直到 ops 部署后 `/api/market/frames/*` 返回 degraded 才暴露。

本文件只 mock `dsm.get_kline_data`（外部网络边界），保留周期聚合、列映射、
框架组装的真实代码路径。
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pytest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.join(BASE, "backend") not in sys.path:
    sys.path.insert(0, os.path.join(BASE, "backend"))


def _rows(n: int = 400):
    """合成 400 根日线，行格式与 data_source 返回一致：[date, open, close, low, high, vol]。"""
    rng = np.random.default_rng(20261214)
    close = 10 * np.exp(np.cumsum(rng.normal(0, 0.018, n)))
    open_ = np.concatenate([[close[0]], close[:-1]]) * (1 + rng.normal(0, 0.004, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.007, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.007, n)))
    idx = pd.bdate_range("2024-01-02", periods=n)
    return [[d.strftime("%Y%m%d"), float(o), float(c), float(lo), float(hi), 1e6]
            for d, o, c, lo, hi in zip(idx, open_, close, low, high)]


@pytest.fixture()
def fake_dsm(monkeypatch):
    """替换外部取数边界，返回当期条数的合成行情。"""
    from data_sources import data_source_manager as dsm

    rows = _rows()

    def _fake_get_kline(ts_code, period="daily", limit=0, **kwargs):
        data = rows[-int(limit):] if limit else rows
        return {"data": data, "data_source": "fake"}

    monkeypatch.setattr(dsm, "get_kline_data", _fake_get_kline)
    return dsm


def test_frames_build_daily_real_path(fake_dsm):
    """日线：必须走通 _load（含 periods 导入）并组装全部默认框架。"""
    from frames import service

    service.invalidate()
    r = service.build("600519.SH", "daily", ["dow", "atr", "td", "ichimoku", "gap"], 250)

    assert r["meta"]["degraded"] is False, "降级原因: %s" % r["meta"].get("reason")
    assert r["meta"]["bars"] > 0
    assert set(r["frames"]) >= {"dow", "volatility", "td", "ichimoku", "gap"}


def test_frames_build_weekly_resample(fake_dsm):
    """周线：覆盖 resample 聚合分支（日线 400 根 → 周线约 80 根）。"""
    from frames import service

    service.invalidate()
    r = service.build("600519.SH", "weekly", ["dow", "atr"], 100)

    assert r["meta"]["degraded"] is False, "降级原因: %s" % r["meta"].get("reason")
    assert 40 <= r["meta"]["bars"] <= 100, "周线聚合条数异常: %s" % r["meta"]["bars"]


def test_frames_build_missing_symbol_degrades(monkeypatch):
    """取不到数据必须 degraded=True 且带 reason，不得静默返回空。"""
    from data_sources import data_source_manager as dsm
    from frames import service

    monkeypatch.setattr(dsm, "get_kline_data", lambda *a, **k: {"data": [], "data_source": "fake"})
    service.invalidate()
    r = service.build("000000.XX", "daily", ["dow"], 250)

    assert r["meta"]["degraded"] is True
    assert r["meta"]["reason"]


def test_patterns_events_real_path(fake_dsm):
    """形态：真实 _load_frame 路径（列映射 + 周期聚合）不得降级。"""
    from patterns import service

    service.invalidate()
    r = service.get_events("600519.SH", "daily", "core", 250)

    assert r["meta"]["degraded"] is False, "降级原因: %s" % r["meta"].get("reason")
    assert r["meta"]["bars"] > 0
    assert r["meta"]["source"] == "fake"
