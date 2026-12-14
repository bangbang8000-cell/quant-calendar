#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""波动带与趋势强度（v7.41 FR-PS-F02/F03）。

ATR 通道 / Keltner / Donchian / ADX 一并提供，全部与 TA-Lib 口径对齐。
"""

from __future__ import annotations

from typing import Dict

import numpy as np
import pandas as pd


def _talib():
    import talib  # noqa: PLC0415
    return talib


def atr_bands(df: pd.DataFrame, period: int = 14, mults=(1.5, 2.0, 3.0)) -> Dict:
    """ATR 通道：以 MA20 为中枢，上下轨 = 中枢 ± mult × ATR。"""
    talib = _talib()
    h, lw, c = df["high"], df["low"], df["close"]
    atr = talib.ATR(h.to_numpy(np.float64), lw.to_numpy(np.float64), c.to_numpy(np.float64), timeperiod=period)
    mid = c.rolling(20, min_periods=1).mean().to_numpy()
    out = {"mid": _series(df, mid), "atr": _series(df, atr), "bands": {}}
    for m in mults:
        out["bands"][str(m)] = {
            "upper": _series(df, mid + m * atr),
            "lower": _series(df, mid - m * atr),
        }
    return out


def keltner(df: pd.DataFrame, period: int = 20, mult: float = 2.0) -> Dict:
    talib = _talib()
    h, lw, c = df["high"].to_numpy(np.float64), df["low"].to_numpy(np.float64), df["close"].to_numpy(np.float64)
    upper, mid, lower = talib.KC(h, lw, c, timeperiod=period, nbdev=mult)
    return {"upper": _series(df, upper), "mid": _series(df, mid), "lower": _series(df, lower)}


def donchian(df: pd.DataFrame, period: int = 20) -> Dict:
    talib = _talib()
    upper, mid, lower = talib.DONCHIAN(df["high"].to_numpy(np.float64), df["low"].to_numpy(np.float64),
                                       timeperiod=period)
    return {"upper": _series(df, upper), "mid": _series(df, mid), "lower": _series(df, lower)}


def adx(df: pd.DataFrame, period: int = 14) -> Dict:
    talib = _talib()
    h, lw, c = df["high"].to_numpy(np.float64), df["low"].to_numpy(np.float64), df["close"].to_numpy(np.float64)
    return {"adx": _series(df, talib.ADX(h, lw, c, timeperiod=period))}


def _series(df: pd.DataFrame, arr) -> list:
    """ndarray/Series → [{date, value}]，NaN 转 None。"""
    vals = pd.Series(arr, index=df.index) if not isinstance(arr, pd.Series) else arr
    out = []
    for ts, v in vals.items():
        f = None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)
        out.append({"date": _d(ts), "value": f})
    return out


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]


def build(df: pd.DataFrame, want=("atr", "keltner", "donchian", "adx")) -> Dict:
    if df.empty:
        return {}
    out: Dict = {}
    if "atr" in want:
        out["atr_bands"] = atr_bands(df)
    if "keltner" in want:
        out["keltner"] = keltner(df)
    if "donchian" in want:
        out["donchian"] = donchian(df)
    if "adx" in want:
        out["adx"] = adx(df)
    return out
