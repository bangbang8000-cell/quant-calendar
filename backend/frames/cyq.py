#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""筹码分布 CYQ（v7.44 FR-PS-R03，研究模式）。

经典三角形分布 + 换手衰减模型（东财/通达信口径的简化实现）：
  每日按 (low, avg, high) 三角分布投放当日换手筹码，历史筹码按 (1-换手率) 衰减。
本实现只用 volume 相对流通股本估算换手；**口径与券商软件必然存在差异**，
因此输出必须附 note，且**不承诺数值一致**（只保证趋势与相对位置可比）。
"""

from __future__ import annotations

from typing import Dict, Optional

import numpy as np
import pandas as pd

BINS = 40
DEFAULT_FLOAT_SHARES = 1e9      # 无流通股本时按 10 亿股估算
DECAY_MIN = 0.005


def _tri_weights(low: float, avg: float, high: float, centers: np.ndarray) -> np.ndarray:
    """三角分布权重（顶点在 avg）。"""
    w = np.zeros_like(centers)
    if high <= low:
        i = int(np.argmin(np.abs(centers - avg)))
        w[i] = 1.0
        return w
    left = centers <= avg
    w[left] = (centers[left] - low) / max(avg - low, 1e-9)
    w[~left] = (high - centers[~left]) / max(high - avg, 1e-9)
    return np.clip(w, 0, None)


def build(df: pd.DataFrame, float_shares: Optional[float] = None, lookback: int = 250) -> Dict:
    if len(df) < 20:
        return {"histogram": [], "note": "样本不足", "profit_ratio": None}

    sub = df.tail(lookback)
    fs = float(float_shares or DEFAULT_FLOAT_SHARES)
    lo, hi = float(sub["low"].min()), float(sub["high"].max())
    if hi <= lo:
        return {"histogram": [], "note": "价格区间为 0", "profit_ratio": None}
    centers = np.linspace(lo, hi, BINS)
    chips = np.zeros(BINS)

    for _, r in sub.iterrows():
        turnover = float(r.get("volume", 0) or 0) / fs if fs else 0.0
        turnover = max(min(turnover, 0.9), DECAY_MIN)
        chips *= (1 - turnover)
        avg = (float(r["high"]) + float(r["low"]) + float(r["close"])) / 3
        chips += turnover * _tri_weights(float(r["low"]), avg, float(r["high"]), centers)

    total = chips.sum()
    if total <= 0:
        return {"histogram": [], "note": "筹码为空", "profit_ratio": None}
    chips = chips / total
    last = float(sub["close"].iloc[-1])
    profit = float(chips[centers <= last].sum())

    hist = [{"price": round(float(c), 4), "weight": round(float(w), 6)} for c, w in zip(centers, chips)]
    return {
        "histogram": hist,
        "profit_ratio": round(profit, 4),
        "avg_cost": round(float((centers * chips).sum()), 4),
        "last_close": round(last, 4),
        "note": "研究模式：换手衰减近似，数值与券商软件不保证一致，仅可比趋势与相对位置",
    }
