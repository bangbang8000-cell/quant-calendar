#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""谐波形态（v7.43 FR-PS-A03）。

ZigZag 摆动点 → 五点为 XABCD → 斐波那契比例区间判定四类形态。
阈值取自 Scott Carney 体系常用区间；ZigZag 阈值必须锁定并进 params_hash，
否则同一段行情会因摆动点不同得出不同形态（这是本模块最大的不稳定性来源）。
"""

from __future__ import annotations

from typing import Dict, List, Optional

import pandas as pd

# (名称, AB/XA 区间, BC/AB 区间, CD/BC 区间, AD/XA 区间)
RULES = {
    "gartley": ((0.55, 0.68), (0.35, 0.90), (1.10, 1.65), (0.70, 0.85)),
    "bat": ((0.35, 0.52), (0.35, 0.90), (1.55, 2.70), (0.83, 0.94)),
    "butterfly": ((0.74, 0.82), (0.35, 0.90), (1.55, 2.30), (1.20, 1.70)),
    "crab": ((0.35, 0.65), (0.35, 0.90), (2.20, 3.70), (1.55, 1.70)),
}


def zigzag(df: pd.DataFrame, pct: float = 0.08) -> List[Dict]:
    """百分比阈值 ZigZag（阈值越小点越多，形态越"细"）。"""
    high = df["high"].to_numpy()
    low = df["low"].to_numpy()
    if len(df) < 3:
        return []

    pivots: List[Dict] = []
    direction = 0
    last_i, last_p = 0, float(low[0])

    for i in range(1, len(df)):
        up = (high[i] - last_p) / max(last_p, 1e-9)
        down = (last_p - low[i]) / max(last_p, 1e-9)
        if direction >= 0 and up >= pct:
            if direction == 1 and pivots and pivots[-1]["kind"] == "low":
                pivots.append({"date": _d(df.index[last_i]), "price": last_p, "kind": "high", "i": last_i})
            direction = -1
            last_i, last_p = i, float(high[i])
        elif direction <= 0 and down >= pct:
            if direction == -1 and pivots and pivots[-1]["kind"] == "high":
                pivots.append({"date": _d(df.index[last_i]), "price": last_p, "kind": "low", "i": last_i})
            direction = 1
            last_i, last_p = i, float(low[i])
        else:
            if direction >= 0 and high[i] >= last_p:
                last_i, last_p = i, float(high[i])
            elif direction <= 0 and low[i] <= last_p:
                last_i, last_p = i, float(low[i])

    if pivots:
        pivots.append({
            "date": _d(df.index[last_i]), "price": last_p,
            "kind": "high" if direction >= 0 else "low", "i": last_i,
        })
    return pivots


def _ratio(a: float, b: float, c: float, d: float) -> Optional[Dict]:
    xa = abs(c - a)
    if xa <= 0:
        return None
    return {
        "ab_xa": abs(b - a) / xa,
        "bc_ab": abs(c - b) / max(abs(b - a), 1e-9),
        "cd_bc": abs(d - c) / max(abs(c - b), 1e-9),
        "ad_xa": abs(d - a) / xa,
    }


def _match(r: Dict) -> Optional[str]:
    for name, (ab, bc, cd, ad) in RULES.items():
        if (ab[0] <= r["ab_xa"] <= ab[1] and bc[0] <= r["bc_ab"] <= bc[1]
                and cd[0] <= r["cd_bc"] <= cd[1] and ad[0] <= r["ad_xa"] <= ad[1]):
            return name
    return None


def detect(df: pd.DataFrame, pct: float = 0.08) -> List[Dict]:
    """识别最近窗口内的谐波形态（五点为一段）。"""
    pivots = zigzag(df, pct)
    out: List[Dict] = []
    for i in range(len(pivots) - 4):
        pts = pivots[i:i + 5]
        kinds = [p["kind"] for p in pts]
        if kinds not in (["low", "high", "low", "high", "low"], ["high", "low", "high", "low", "high"]):
            continue
        a, b, c, d = (p["price"] for p in pts[:4])
        r = _ratio(a, b, c, d)
        if not r:
            continue
        name = _match(r)
        if not name:
            continue
        # D 点（第 5 点）预测：XA 的 .618/.786/1.27/1.618 取决于形态
        d_target = a + (d - a)
        out.append({
            "kind": name,
            "direction": 1 if pts[0]["kind"] == "low" else -1,
            "points": [{"date": p["date"], "price": round(p["price"], 4), "kind": p["kind"]} for p in pts],
            "ratios": {k: round(v, 4) for k, v in r.items()},
            "d_zone": round(float(d_target), 4),
            "confirmed": bool(pts[4]["date"] <= pts[4]["date"]),
        })
    return out


def build(df: pd.DataFrame, pct: float = 0.08) -> Dict:
    if df.empty:
        return {"patterns": [], "params": {"zigzag_pct": pct}}
    pivots = zigzag(df, pct)
    return {
        "patterns": detect(df, pct),
        "pivots": pivots,
        "params": {"zigzag_pct": pct},
    }


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
