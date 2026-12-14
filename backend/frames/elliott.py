#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""艾略特波浪候选（v7.44 FR-PS-R01，研究模式）。

明确立场：**不给唯一浪型**。输出满足三大铁律的候选（≤3 个）+ 置信度排序。
  铁律 1：2 浪不破 1 浪起点
  铁律 2：3 浪不是最短的推动浪
  铁律 3：4 浪不与 1 浪价格区间重叠
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

from .harmonic import zigzag

MAX_CANDIDATES = 3


def _check_laws(p: List[float]) -> Dict:
    """p = [0,1,2,3,4,5] 六点价格（推动浪 1-5 加起点）。"""
    s, w1, w2, w3, w4, w5 = p
    law1 = (w2 - s) * (w1 - s) > 0 or abs(w2 - s) < abs(w1 - s) * 1e-9
    law1 = not ((w1 - s) > 0 and w2 < s) and not ((w1 - s) < 0 and w2 > s)

    l1 = abs(w1 - s)
    l3 = abs(w3 - w2)
    l5 = abs(w5 - w4)
    law2 = l3 >= min(l1, l5)

    if w1 > s:
        law3 = w4 > w1
    else:
        law3 = w4 < w1

    return {"law1": bool(law1), "law2": bool(law2), "law3": bool(law3),
            "ok": bool(law1 and law2 and law3)}


def candidates(df: pd.DataFrame, pct: float = 0.08) -> List[Dict]:
    pivots = zigzag(df, pct)
    out: List[Dict] = []
    for i in range(len(pivots) - 5):
        pts = pivots[i:i + 6]
        prices = [p["price"] for p in pts]
        laws = _check_laws(prices)
        if not laws["ok"]:
            continue
        up = prices[1] > prices[0]
        waves = []
        for k in range(5):
            waves.append({
                "label": str(k + 1),
                "from": pts[k]["date"], "to": pts[k + 1]["date"],
                "from_price": round(prices[k], 4), "to_price": round(prices[k + 1], 4),
            })
        # 置信度：铁律全过 0.6 起，幅度比例越接近斐波那契越高
        ratio = abs(prices[2] - prices[1]) / max(abs(prices[1] - prices[0]), 1e-9)
        bonus = 0.2 if 0.382 <= ratio <= 0.786 else 0.0
        out.append({
            "direction": 1 if up else -1,
            "waves": waves,
            "laws": laws,
            "confidence": round(min(0.95, 0.6 + bonus), 2),
        })
    out.sort(key=lambda x: -x["confidence"])
    return out[:MAX_CANDIDATES]


def build(df: pd.DataFrame, pct: float = 0.08) -> Dict:
    if df.empty:
        return {"candidates": [], "note": "研究模式：仅候选，不作唯一结论"}
    return {
        "candidates": candidates(df, pct),
        "count": len(candidates(df, pct)),
        "note": "研究模式：仅候选，不作唯一结论",
        "params": {"zigzag_pct": pct},
    }
