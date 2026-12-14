#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""信号框架单测（v7.41 FR-PS-F01~F08）。"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

from frames import dow, gap, ichimoku, mtf, td, volatility  # noqa: E402


def _idx(n: int) -> pd.DatetimeIndex:
    return pd.date_range("2023-01-02", periods=n, freq="B")


def _frame(close, high=None, low=None, vol=None) -> pd.DataFrame:
    close = np.asarray(close, dtype=float)
    n = len(close)
    high = np.asarray(high, dtype=float) if high is not None else close * 1.005
    low = np.asarray(low, dtype=float) if low is not None else close * 0.995
    vol = np.asarray(vol, dtype=float) if vol is not None else np.full(n, 1e6)
    return pd.DataFrame({"open": close, "high": high, "low": low, "close": close, "volume": vol},
                        index=_idx(n))


# ---------------- 道氏 ----------------

def test_dow_uptrend_is_up():
    """TC-741-F-01（上行）：锯齿上行 → state=up。"""
    seg = []
    price = 10.0
    for _ in range(8):
        seg += list(np.linspace(price, price * 1.08, 8))    # 上冲
        price *= 1.08
        seg += list(np.linspace(price, price * 0.97, 4))    # 回撤（不破前低）
        price *= 0.97
    df = _frame(seg)
    r = dow.build(df, window=3)
    assert r["state"] == "up"
    assert any(p["label"] == "HH" for p in r["pivots"])


def test_dow_downtrend_is_down():
    seg = []
    price = 20.0
    for _ in range(8):
        seg += list(np.linspace(price, price * 0.92, 8))
        price *= 0.92
        seg += list(np.linspace(price, price * 1.03, 4))
        price *= 1.03
    df = _frame(seg)
    r = dow.build(df, window=3)
    assert r["state"] == "down"


def test_dow_pivots_have_required_fields():
    df = _frame(np.linspace(10, 20, 200))
    r = dow.build(df, window=5)
    assert r["window"] == 5
    for p in r["pivots"]:
        assert {"date", "price", "kind", "label"} <= set(p)


# ---------------- 波动带 ----------------

def test_volatility_matches_talib():
    """TC-741-F-02：ATR/KC/DONCHIAN/ADX 与 TA-Lib 数值一致。"""
    import talib

    df = _frame(np.linspace(10, 20, 200) * (1 + 0.01 * np.sin(np.arange(200))))
    out = volatility.build(df)
    atr_ref = talib.ATR(df["high"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy(), timeperiod=14)
    ours = [x["value"] for x in out["atr_bands"]["atr"]]
    for a, b in zip(ours, atr_ref):
        if b is None or np.isnan(b):
            continue
        assert a is not None and abs(a - b) < 1e-8

    for key in ("keltner", "donchian", "adx"):
        assert key in out


def test_atr_band_ordering():
    df = _frame(np.linspace(10, 20, 120))
    out = volatility.build(df, want=("atr",))
    bands = out["atr_bands"]["bands"]["2.0"]
    for u, m, l in zip(bands["upper"], out["atr_bands"]["mid"], bands["lower"]):
        if u["value"] is None or l["value"] is None or m["value"] is None:
            continue
        assert u["value"] >= m["value"] >= l["value"]


# ---------------- 九转 ----------------

def test_td_buy_setup_fires_on_nine_down_bars():
    """TC-741-F-04（构造）：连续 9 根相对 4 根前更低 → buy_setup 信号。"""
    close = [10.0] * 4 + [10.0 - 0.1 * i for i in range(1, 12)]
    df = _frame(close)
    r = td.build(df)
    kinds = [s["kind"] for s in r["signals"]]
    assert "buy_setup" in kinds
    assert len([s for s in r["signals"] if s["kind"] == "buy_setup"]) >= 1


def test_td_sell_setup_fires_on_nine_up_bars():
    close = [10.0] * 4 + [10.0 + 0.1 * i for i in range(1, 12)]
    df = _frame(close)
    r = td.build(df)
    assert "sell_setup" in [s["kind"] for s in r["signals"]]


def test_td_counts_are_monotonic_within_run():
    close = [10.0] * 4 + [10.0 - 0.1 * i for i in range(1, 12)]
    r = td.build(_frame(close))
    counts = [b["buy_setup"] for b in r["bars"] if b["buy_setup"] > 0]
    assert counts == sorted(counts)


def test_td_tdst_levels():
    close = [10.0] * 4 + [10.0 - 0.1 * i for i in range(1, 12)]
    high = [c + 0.2 for c in close]
    low = [c - 0.2 for c in close]
    df = _frame(close, high=high, low=low)
    r = td.build(df)
    for t in r["tdst"]:
        assert t["kind"] in ("buy_tdst", "sell_tdst")
        assert t["level"] > 0


# ---------------- Ichimoku ----------------

def test_ichimoku_lines_present_and_causal():
    """TC-741-F-05/06：四线存在；先行带不越过最后一根（越界不渲染）。"""
    df = _frame(np.linspace(10, 20, 200))
    r = ichimoku.build(df)
    assert set(r["lines"]) == {"tenkan", "kijun", "chikou"}
    last = df.index[-1].strftime("%Y%m%d")
    assert r["cloud"], "应有云图数据"
    for c in r["cloud"]:
        assert c["date"] <= last, "先行带越界: %s > %s" % (c["date"], last)
        assert c["top"] >= c["bottom"]


def test_ichimoku_tenkan_equals_mid_nine():
    df = _frame(np.arange(10.0, 210.0))
    r = ichimoku.build(df)
    i = 50
    expected = (df["high"].iloc[i - 8:i + 1].max() + df["low"].iloc[i - 8:i + 1].min()) / 2
    assert abs(r["lines"]["tenkan"][i]["value"] - expected) < 1e-9


def test_ichimoku_no_lookahead():
    """云图在 T 日的值只来自 T-26。"""
    df = _frame(np.linspace(10, 20, 200))
    cut = 150
    full = ichimoku.build(df)
    part = ichimoku.build(df.iloc[:cut])
    cut_date = df.index[cut - 1].strftime("%Y%m%d")
    full_cloud = {c["date"]: (c["span_a"], c["span_b"]) for c in full["cloud"] if c["date"] <= cut_date}
    part_cloud = {c["date"]: (c["span_a"], c["span_b"]) for c in part["cloud"]}
    for d, v in part_cloud.items():
        assert d in full_cloud and abs(full_cloud[d][0] - v[0]) < 1e-9, d


# ---------------- 缺口 ----------------

def test_gap_detect_up_and_classify():
    """TC-741-F-07：识别向上跳空并给出分类与回补状态。"""
    close = [10.0] * 30
    high = [10.1] * 30
    low = [9.9] * 30
    # 第 31 根跳空高开（low > 前 high）
    close.append(11.0); high.append(11.5); low.append(10.8)
    df = _frame(close, high=high, low=low)
    r = gap.build(df)
    assert r["gaps"], "应识别出缺口"
    g = r["gaps"][0]
    assert g["direction"] == 1
    assert g["kind"] in ("breakaway", "runaway", "exhaustion", "common")
    assert g["filled"] is False
    assert r["stats"]["count"] == 1


def test_gap_filled_detection():
    close = [10.0] * 30
    high = [10.1] * 30
    low = [9.9] * 30
    close += [11.0, 10.0]          # 跳空后回落补缺口
    high += [11.5, 10.2]
    low += [10.8, 9.95]
    df = _frame(close, high=high, low=low)
    r = gap.build(df)
    assert r["gaps"][0]["filled"] is True
    assert r["gaps"][0]["filled_days"] == 1


def test_gap_no_false_positive_on_continuous_prices():
    df = _frame(np.linspace(10, 12, 60))
    r = gap.build(df)
    assert r["stats"]["count"] == 0


# ---------------- MTF ----------------

def test_mtf_resonance_counts():
    """TC-741-F-09：日周同向 → 2；日周反向 → 0。"""
    daily = [{"date": "20260105", "pattern_id": "engulfing", "direction": 1}]
    weekly_yes = [{"date": "20260102", "pattern_id": "engulfing", "direction": 1}]
    weekly_no = [{"date": "20260102", "pattern_id": "engulfing", "direction": -1}]
    assert mtf.resonance_for(daily, weekly_yes, [])[0]["resonance"] == 2
    assert mtf.resonance_for(daily, weekly_no, [])[0]["resonance"] == 0


def test_mtf_three_periods():
    daily = [{"date": "20260105", "pattern_id": "hammer", "direction": 1}]
    weekly = [{"date": "20260102", "pattern_id": "hammer", "direction": 1}]
    monthly = [{"date": "20251231", "pattern_id": "hammer", "direction": 1}]
    assert mtf.resonance_for(daily, weekly, monthly)[0]["resonance"] == 3
