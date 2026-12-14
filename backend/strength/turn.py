#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""趋势拐点信号（v7.42 FR-PS-S03）。

**自研口径，不是同花顺 GS**：官方从未公开因子与阈值，本实现只是"快慢趋势线零轴穿越"
这一族公开技术写法的自建版本，命名与文案不得冒名（Q04 门禁）。

公式：X1 = EMA(SLOPE(C,N)*20 + C, M)；X2 = EMA(C,Q)；X3 = X2 - X1；
      G = X3 上穿 0（趋势有望启动）；S = X3 下穿 0（趋势可能结束）。
默认 N=18 / M=55 / Q=3（社区常用的波段参数，非官方值）。
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd

DEFAULT_N, DEFAULT_M, DEFAULT_Q = 18, 55, 3


def _slope(series: pd.Series, period: int) -> pd.Series:
    """逐点线性回归斜率（窗口 period），与通达信 SLOPE 口径一致。"""
    x = np.arange(period, dtype=float)
    x_mean = x.mean()
    denom = ((x - x_mean) ** 2).sum()

    def _calc(win: np.ndarray) -> float:
        y_mean = win.mean()
        return float(((x - x_mean) * (win - y_mean)).sum() / denom)

    return series.rolling(period, min_periods=period).apply(_calc, raw=True)


def compute(df: pd.DataFrame, n: int = DEFAULT_N, m: int = DEFAULT_M, q: int = DEFAULT_Q) -> Dict:
    """返回 X3 序列与 G/S 信号点。"""
    if len(df) < max(n, m) + 5:
        return {"series": [], "signals": [], "params": {"n": n, "m": m, "q": q}}

    close = df["close"].astype(float)
    slope = _slope(close, n)
    x1 = (slope * 20 + close).ewm(span=m, adjust=False).mean()
    x2 = close.ewm(span=q, adjust=False).mean()
    x3 = x2 - x1

    series: List[Dict] = []
    signals: List[Dict] = []
    prev = None
    for ts, v in x3.items():
        if pd.isna(v):
            prev = None
            continue
        series.append({"date": _d(ts), "value": round(float(v), 6)})
        if prev is not None:
            if prev <= 0 < v:
                signals.append({"date": _d(ts), "kind": "G", "value": round(float(v), 6)})
            elif prev >= 0 > v:
                signals.append({"date": _d(ts), "kind": "S", "value": round(float(v), 6)})
        prev = float(v)

    return {"series": series, "signals": signals, "params": {"n": n, "m": m, "q": q}}


def sensitivity(df: pd.DataFrame, n_grid=(13, 18, 21), m_grid=(42, 55, 60), q: int = 3) -> Dict:
    """参数敏感性：九组组合的信号频次离散度（FR-PS-S03 判据 ≤50%）。"""
    counts = {}
    for n in n_grid:
        for m in m_grid:
            r = compute(df, n=n, m=m, q=q)
            counts["n%d_m%d" % (n, m)] = len(r["signals"])
    vals = [c for c in counts.values() if c > 0]
    if not vals:
        return {"counts": counts, "dispersion": None, "ok": False}
    mean = sum(vals) / len(vals)
    dispersion = (max(vals) - min(vals)) / mean if mean else None
    return {
        "counts": counts,
        "dispersion": round(dispersion, 4) if dispersion is not None else None,
        "ok": bool(dispersion is not None and dispersion <= 0.5),
    }


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
