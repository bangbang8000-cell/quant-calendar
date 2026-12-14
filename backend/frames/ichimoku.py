#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一目均衡表 Ichimoku（v7.41 FR-PS-F05）。

四线全部由 high/low 中点构成，天然因果：
  转换线 Tenkan  = MID(9)
  基准线 Kijun   = MID(26)
  先行带 A       = (Tenkan + Kijun)/2 ，前移 26
  先行带 B       = MID(52)            ，前移 26
  迟行线 Chikou  = close 后移 26

前移是「显示位移」而非使用未来数据：T 日画出的先行带值来自 T-26 的计算。
越界处理：前移后超出最后一根的日期不输出（FR-PS-F05 判据）。
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

TENKAN, KIJUN, SENKOU_B, SHIFT = 9, 26, 52, 26


def _mid(df: pd.DataFrame, period: int) -> pd.Series:
    return (df["high"].rolling(period, min_periods=period).max()
            + df["low"].rolling(period, min_periods=period).min()) / 2


def build(df: pd.DataFrame, tenkan: int = TENKAN, kijun: int = KIJUN,
          senkou_b: int = SENKOU_B, shift: int = SHIFT) -> Dict:
    if df.empty:
        return {"lines": {}, "cloud": [], "shift": shift}

    t = _mid(df, tenkan)
    k = _mid(df, kijun)
    a = (t + k) / 2
    b = _mid(df, senkou_b)

    # 显示位移：把索引整体后移 shift 个交易日
    shifted_index = df.index.to_series().shift(shift)
    last_date = df.index[-1]

    cloud: List[Dict] = []
    for i, ts in enumerate(df.index):
        va, vb = a.iloc[i], b.iloc[i]
        target = shifted_index.iloc[i]
        if pd.isna(target) or pd.isna(va) or pd.isna(vb):
            continue
        if target > last_date:
            continue  # 越界不渲染
        cloud.append({
            "date": _d(target),
            "span_a": float(va),
            "span_b": float(vb),
            "top": float(max(va, vb)),
            "bottom": float(min(va, vb)),
        })

    lines = {
        "tenkan": _series(df, t),
        "kijun": _series(df, k),
        "chikou": _chikou(df, shift),
    }
    return {
        "lines": lines,
        "cloud": cloud,
        "shift": shift,
        "params": {"tenkan": tenkan, "kijun": kijun, "senkou_b": senkou_b, "shift": shift},
    }


def _chikou(df: pd.DataFrame, shift: int) -> List[Dict]:
    """迟行线：T 日收盘画在 T-shift 位置（同样是显示位移，不取未来）。"""
    out = []
    close = df["close"]
    idx = df.index
    for i in range(shift, len(idx)):
        out.append({"date": _d(idx[i - shift]), "value": float(close.iloc[i])})
    return out


def _series(df: pd.DataFrame, s: pd.Series) -> List[Dict]:
    out = []
    for ts, v in s.items():
        out.append({"date": _d(ts), "value": None if pd.isna(v) else float(v)})
    return out


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
