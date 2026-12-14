#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""道氏理论结构（v7.41 FR-PS-F01）。

枢轴检测 + HH/HL/LH/LL 状态机 → up / down / sideways 三态。
判据可复现：窗口参数进 params_hash，状态由最近两组有效枢轴的大小关系决定。
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd


def find_pivots(df: pd.DataFrame, window: int = 5) -> List[Dict]:
    """左右各 window 根的局部极值（严格不等，避免平台期重复出点）。

    同类相邻枢轴只保留更极端的一个 —— 否则平台会同时产出 HL 与 LL，
    使 HH/HL 状态机自相矛盾。
    """
    highs, lows = df["high"].to_numpy(), df["low"].to_numpy()
    idx = list(df.index)
    raw: List[Dict] = []
    n = len(df)
    for i in range(window, n - window):
        left_h, right_h = highs[i - window:i], highs[i + 1:i + 1 + window]
        left_l, right_l = lows[i - window:i], lows[i + 1:i + 1 + window]
        if highs[i] > left_h.max() and highs[i] >= right_h.max():
            raw.append({"date": _d(idx[i]), "price": float(highs[i]), "kind": "high", "i": i})
        elif lows[i] < left_l.min() and lows[i] <= right_l.min():
            raw.append({"date": _d(idx[i]), "price": float(lows[i]), "kind": "low", "i": i})

    pivots: List[Dict] = []
    for p in raw:
        if pivots and pivots[-1]["kind"] == p["kind"]:
            prev = pivots[-1]
            better = p["price"] > prev["price"] if p["kind"] == "high" else p["price"] < prev["price"]
            if better:
                pivots[-1] = p
            continue
        pivots.append(p)
    return pivots


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]


def label_structure(pivots: List[Dict]) -> List[Dict]:
    """给每个枢轴打 HH/HL/LH/LL 标签（与同类上一个枢轴比较）。"""
    out: List[Dict] = []
    last_high = None
    last_low = None
    for p in pivots:
        q = dict(p)
        if p["kind"] == "high":
            q["label"] = "HH" if (last_high is not None and p["price"] > last_high) else (
                "LH" if last_high is not None else "H0")
            last_high = p["price"]
        else:
            q["label"] = "HL" if (last_low is not None and p["price"] > last_low) else (
                "LL" if last_low is not None else "L0")
            last_low = p["price"]
        out.append(q)
    return out


def classify_state(label: List[Dict], lookback: int = 2) -> str:
    """最近 lookback 组同类枢轴 → up / down / sideways。"""
    highs = [p["label"] for p in label if p["kind"] == "high"]
    lows = [p["label"] for p in label if p["kind"] == "low"]
    if len(highs) < 2 or len(lows) < 2:
        return "sideways"
    recent_h = highs[-lookback:]
    recent_l = lows[-lookback:]
    up = all(x == "HH" for x in recent_h) and all(x == "HL" for x in recent_l)
    down = all(x == "LH" for x in recent_h) and all(x == "LL" for x in recent_l)
    if up:
        return "up"
    if down:
        return "down"
    return "sideways"


def build(df: pd.DataFrame, window: int = 5) -> Dict:
    """一次算出枢轴、标签与逐段状态。"""
    if df.empty:
        return {"pivots": [], "state": "sideways", "segments": []}
    pivots = label_structure(find_pivots(df, window))

    segments = []
    for i, p in enumerate(pivots):
        seg_state = classify_state(pivots[: i + 1])
        start = pivots[i - 1]["date"] if i > 0 else pivots[0]["date"]
        segments.append({"start_date": start, "end_date": p["date"], "state": seg_state})

    state = classify_state(pivots)
    return {"pivots": pivots, "state": state, "segments": _merge(segments), "window": window}


def _merge(segments: List[Dict]) -> List[Dict]:
    """相邻同态合并，避免色带碎片化。"""
    out: List[Dict] = []
    for s in segments:
        if out and out[-1]["state"] == s["state"]:
            out[-1]["end_date"] = s["end_date"]
        else:
            out.append(dict(s))
    return out
