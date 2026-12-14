#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""结构进阶与研究模式单测（v7.43 FR-PS-A* / v7.44 FR-PS-R*）。"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

from frames import chan, cyq, elliott, harmonic, smc, vsa, wyckoff  # noqa: E402
from screen import vcp  # noqa: E402


def _frame(close, high=None, low=None, vol=None, open_=None) -> pd.DataFrame:
    close = np.asarray(close, dtype=float)
    n = len(close)
    high = np.asarray(high, dtype=float) if high is not None else close * 1.005
    low = np.asarray(low, dtype=float) if low is not None else close * 0.995
    vol = np.asarray(vol, dtype=float) if vol is not None else np.full(n, 1e6)
    open_ = np.asarray(open_, dtype=float) if open_ is not None else close
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": vol},
                        index=pd.date_range("2023-01-02", periods=n, freq="B"))


def _zigzag_prices(n_cycles: int = 12, amp: float = 0.12) -> np.ndarray:
    seg = []
    p = 10.0
    for _ in range(n_cycles):
        seg += list(np.linspace(p, p * (1 + amp), 10))
        p *= (1 + amp)
        seg += list(np.linspace(p, p * (1 - amp * 0.6), 8))
        p *= (1 - amp * 0.6)
    return np.array(seg)


# ---------------- 缠论 ----------------

def test_chan_structure_pipeline():
    """TC-743-A-01：分型/笔/中枢 三层都有产出且结构自洽。"""
    df = _frame(_zigzag_prices())
    r = chan.build(df)
    assert r["merged_bars"] > 0
    assert r["fractals"], "应有分型"
    assert r["strokes"], "应有笔"
    for s in r["strokes"]:
        assert s["direction"] in (-1, 1)
        assert s["start_date"] <= s["end_date"]
    for h in r["hubs"]:
        assert h["high"] > h["low"]
        assert h["start_date"] <= h["end_date"]


def test_chan_stroke_alternates_direction():
    df = _frame(_zigzag_prices())
    r = chan.build(df)
    dirs = [s["direction"] for s in r["strokes"]]
    for a, b in zip(dirs, dirs[1:]):
        assert a != b, "笔方向必须交替"


def test_chan_params_in_result():
    r = chan.build(_frame(_zigzag_prices()))
    assert r["params"]["min_gap"] == chan.MIN_BARS_BETWEEN_FX


def test_chan_empty():
    assert chan.build(_frame([]))["fractals"] == []


# ---------------- 谐波 ----------------

def test_harmonic_returns_structure():
    df = _frame(_zigzag_prices())
    r = harmonic.build(df)
    assert "patterns" in r and "pivots" in r
    for p in r["patterns"]:
        assert p["kind"] in harmonic.RULES
        assert len(p["points"]) == 5
        assert set(p["ratios"]) == {"ab_xa", "bc_ab", "cd_bc", "ad_xa"}


def test_harmonic_zigzag_monotonic_dates():
    df = _frame(_zigzag_prices())
    piv = harmonic.zigzag(df)
    dates = [p["date"] for p in piv]
    assert dates == sorted(dates)


# ---------------- SMC ----------------

def test_smc_fvg_detected():
    """TC-743-A-04：三根 K 线不平衡应被识别为 FVG。"""
    close = [10.0] * 20
    high = [10.1] * 20
    low = [9.9] * 20
    # 制造向上 FVG：bar[i-2].high < bar[i].low
    close += [10.5, 11.2]
    high += [10.6, 11.3]
    low += [10.4, 11.1]
    df = _frame(close, high=high, low=low)
    r = smc.build(df)
    assert any(g["direction"] == 1 for g in r["fvg"])
    for g in r["fvg"]:
        assert g["to"] > g["from"]


def test_smc_structure_kinds():
    df = _frame(_zigzag_prices())
    r = smc.build(df)
    for s in r["structure"]:
        assert s["kind"] in ("BOS", "CHoCH")


# ---------------- VCP ----------------

def test_vcp_trend_template_requires_history():
    assert vcp.trend_template(_frame(np.linspace(10, 20, 100)))["ok"] is False


def test_vcp_detects_contractions_and_dry_up():
    """构造：长期上行 + 逐次收敛回撤 + 缩量 → VCP ok。"""
    seg = list(np.linspace(10, 30, 260))           # 主升后进入收缩区
    base = seg[-1]
    for depth in (0.15, 0.10, 0.06):               # 回撤逐次收敛，且不再创新高
        seg += list(np.linspace(base, base * (1 - depth), 8))
        seg += list(np.linspace(base * (1 - depth), base * 0.99, 8))
        base = base * 0.99
    close = np.array(seg)
    n = len(close)
    vol = np.concatenate([np.full(n - 60, 2e6), np.full(50, 5e5), np.full(10, 2e5)])  # 末段缩量
    df = _frame(close, vol=vol)
    r = vcp.evaluate(df)
    assert r["trend_template"]["ok"] is True
    assert r["contraction_count"] >= 2
    assert r["volume_dry_up"]["ok"] is True


# ---------------- 波浪 ----------------

def test_elliott_candidates_capped_and_lawful():
    r = elliott.build(_frame(_zigzag_prices()))
    assert len(r["candidates"]) <= elliott.MAX_CANDIDATES
    for c in r["candidates"]:
        assert len(c["waves"]) == 5
        assert c["laws"]["ok"] is True
        assert 0.5 <= c["confidence"] <= 0.95


def test_elliott_never_single_answer():
    r = elliott.build(_frame(_zigzag_prices()))
    assert "仅候选" in r["note"]


# ---------------- 威科夫 ----------------

def test_wyckoff_stage_vocabulary():
    r = wyckoff.build(_frame(_zigzag_prices()))
    assert r["segments"], "应有阶段色带"
    allowed = {"accumulation", "markup", "distribution", "markdown", "range"}
    for s in r["segments"]:
        assert s["stage"] in allowed
        assert s["start_date"] <= s["end_date"]


def test_wyckoff_spring_signal():
    close = [10.0] * 70
    low = [9.9] * 70
    high = [10.2] * 70
    vol = [1e6] * 70
    # 破位后当日收回 → spring
    close.append(10.05); low.append(9.5); high.append(10.1); vol.append(1e6)
    df = _frame(close, high=high, low=low, vol=vol)
    r = wyckoff.build(df)
    assert any(s["kind"] == "spring" for s in r["signals"])


# ---------------- 筹码 ----------------

def test_cyq_weights_sum_to_one():
    r = cyq.build(_frame(np.linspace(10, 20, 120)))
    assert r["histogram"], "应有分布"
    total = sum(x["weight"] for x in r["histogram"])
    assert abs(total - 1.0) < 1e-3
    assert 0 <= r["profit_ratio"] <= 1


def test_cyq_has_disclaimer():
    r = cyq.build(_frame(np.linspace(10, 20, 120)))
    assert "不保证一致" in r["note"] or "仅可比" in r["note"]


# ---------------- VSA ----------------

def test_vsa_no_demand():
    close = [10.0] * 30
    vol = [1e6] * 30
    close.append(10.2); vol.append(1e5)   # 上涨但极度缩量
    open_ = list(close[:-1]) + [10.0]
    df = _frame(close, vol=np.array(vol), open_=open_)
    r = vsa.build(df)
    assert any(s["kind"] == "no_demand" for s in r["signals"])


def test_vsa_note_is_observation_not_advice():
    r = vsa.build(_frame(np.linspace(10, 20, 80)))
    assert "非买卖建议" in r["note"]
