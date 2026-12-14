#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形态引擎与目录单测（v7.40 FR-PS-P01~P05/U07）。"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

from patterns import catalog, engine  # noqa: E402


def _ohlc(n: int = 300, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    open_ = np.concatenate([[close[0]], close[:-1]]) * (1 + rng.normal(0, 0.004, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.008, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.008, n)))
    idx = pd.date_range("2023-01-03", periods=n, freq="B")
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close,
         "volume": rng.integers(1e5, 1e7, n).astype(float)},
        index=idx,
    )


def test_catalog_has_61_patterns():
    """TC-740-P-02：目录 61 项，每项有中文名与方向。"""
    assert len(catalog.CATALOG) == 61
    for p in catalog.CATALOG:
        assert p["cn"], p["id"]
        assert p["direction"] in (-1, 0, 1)
        assert p["abbr"], p["id"]


def test_default_set_is_eight():
    """TC-740-P-03：默认集恰好 8 种。"""
    assert len(catalog.DEFAULT_SET) == 8
    assert set(catalog.DEFAULT_SET) == {
        "engulfing", "morningstar", "eveningstar", "hammer",
        "hangingman", "shootingstar", "3whitesoldiers", "3blackcrows",
    }


def test_resolve_set_core_is_subset_of_all():
    """TC-740-P-04：core ⊆ all，且 all 为 61。"""
    core, all_ids = set(catalog.resolve_set("core")), set(catalog.resolve_set("all"))
    assert core <= all_ids
    assert len(all_ids) == 61


def test_resolve_set_custom_and_fallback():
    """自定义 id 列表可解析；非法输入回退默认集。"""
    assert catalog.resolve_set("hammer,doji") == ["hammer", "doji"]
    assert catalog.resolve_set("not_a_pattern") == catalog.DEFAULT_SET


def test_all_talib_functions_callable():
    """TC-740-P-01：61 个形态函数全部可调用且输出长度一致。"""
    df = _ohlc(200)
    arrays = engine.compute_arrays(df, catalog.all_ids())
    assert len(arrays) == 61
    for pid, arr in arrays.items():
        assert len(arr) == len(df), pid


def test_events_are_sparse_and_sorted():
    """TC-740-P-05：事件稀疏（远小于 形态数×bar数）且按日期有序。"""
    df = _ohlc(500)
    events = engine.compute_events(df, catalog.DEFAULT_SET)
    assert events, "应至少触发一个形态"
    assert len(events) < len(df) * len(catalog.DEFAULT_SET) * 0.3
    dates = [e["date"] for e in events]
    assert dates == sorted(dates)
    for e in events:
        assert len(e["date"]) == 8 and e["date"].isdigit()
        assert e["direction"] in (-1, 1)


def test_missing_columns_raises():
    df = _ohlc(50).drop(columns=["high"])
    with pytest.raises(ValueError):
        engine.compute_arrays(df, ["hammer"])


def test_empty_frame_returns_no_events():
    df = _ohlc(10).iloc[0:0]
    assert engine.compute_events(df, ["hammer"]) == []
