#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RS 相对强度（v7.42 FR-PS-S01/S02）。

两种口径并存，不混用：
  ratio  —— 个股收盘 / 基准收盘（×10 缩放，贴近软件图量级），并标 20 日新高/新低
  pct    —— 全市场 N 日涨幅的横截面百分位（0–100），即 RS Rating 口径
注意：这里的 RS 是 Relative Strength（相对强度），不是 RSI。
"""

from __future__ import annotations

from typing import Dict, Optional

import numpy as np
import pandas as pd

SCALE = 10.0
NEW_HIGH_WINDOW = 20


def price_ratio(stock: pd.Series, bench: pd.Series, window: int = NEW_HIGH_WINDOW) -> Dict:
    """价格比口径：返回序列 + 新高新低标记。"""
    s, b = stock.align(bench, join="inner")
    if len(s) == 0:
        return {"series": [], "new_high": [], "new_low": []}
    rs = (s / b.replace(0, np.nan)) * SCALE
    rs = rs.dropna()
    out, highs, lows = [], [], []
    roll_max = rs.rolling(window, min_periods=window).max()
    roll_min = rs.rolling(window, min_periods=window).min()
    for ts, v in rs.items():
        out.append({"date": _d(ts), "value": round(float(v), 6)})
        if not pd.isna(roll_max.get(ts)) and v >= roll_max.get(ts):
            highs.append(_d(ts))
        if not pd.isna(roll_min.get(ts)) and v <= roll_min.get(ts):
            lows.append(_d(ts))
    return {
        "series": out,
        "new_high": highs,
        "new_low": lows,
        "window": window,
        "scale": SCALE,
    }


def pct_rank(returns: Dict[str, float], value: Optional[float] = None) -> Dict:
    """横截面百分位：给定 {code: N 日涨幅} 与目标值，返回 0–100 排名。"""
    vals = [(k, float(v)) for k, v in returns.items() if v is not None and not np.isnan(v)]
    if not vals:
        return {"rank": None, "universe": 0}
    vals.sort(key=lambda x: x[1])
    if value is None:
        return {"rank": None, "universe": len(vals)}
    worse = sum(1 for _, v in vals if v < value)
    equal = sum(1 for _, v in vals if v == value)
    pct = (worse + 0.5 * equal) / len(vals) * 100
    return {"rank": round(pct, 1), "universe": len(vals)}


def return_over(series: pd.Series, window: int) -> Optional[float]:
    """N 日涨幅（%）。数据不足返回 None。"""
    if len(series) <= window:
        return None
    a, b = float(series.iloc[-window - 1]), float(series.iloc[-1])
    if a == 0:
        return None
    return (b / a - 1) * 100


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
