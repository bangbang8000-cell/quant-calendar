#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SMC 结构（v7.43 FR-PS-A04，仅 OB / FVG / BOS-CHoCH）。

术语先定死（docs/design/smc-glossary.md），本文件是唯一实现口径：
  FVG   ：三根 K 线价格不平衡 —— bar1.high < bar3.low（看涨），或 bar1.low > bar3.high（看跌）
  OB    ：突破前的最后一根反向 K 线区间（看涨 OB = 上涨突破前最后一根阴线）
  BOS   ：收盘突破前一个同类枢轴（顺原方向）
  CHoCH ：收盘突破前一个反向枢轴（趋势转折）
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

PIVOT_WINDOW = 5


def find_fvg(df: pd.DataFrame) -> List[Dict]:
    """公允价值缺口（三根 K 线不平衡）。"""
    high = df["high"].to_numpy()
    low = df["low"].to_numpy()
    idx = list(df.index)
    out: List[Dict] = []
    for i in range(2, len(df)):
        if high[i - 2] < low[i]:
            out.append({
                "date": _d(idx[i]), "start": _d(idx[i - 2]), "direction": 1,
                "from": float(high[i - 2]), "to": float(low[i]),
                "filled": bool(_filled_up(low, i, high[i - 2])),
            })
        elif low[i - 2] > high[i]:
            out.append({
                "date": _d(idx[i]), "start": _d(idx[i - 2]), "direction": -1,
                "from": float(low[i - 2]), "to": float(high[i]),
                "filled": bool(_filled_down(high, i, low[i - 2])),
            })
    return out


def _filled_up(low, i: int, level: float) -> bool:
    return bool((low[i + 1:] <= level).any()) if i + 1 < len(low) else False


def _filled_down(high, i: int, level: float) -> bool:
    return bool((high[i + 1:] >= level).any()) if i + 1 < len(high) else False


def find_ob(df: pd.DataFrame, window: int = PIVOT_WINDOW) -> List[Dict]:
    """订单块：显著突破前最后一根反向 K 线。"""
    o = df["open"].to_numpy()
    c = df["close"].to_numpy()
    h = df["high"].to_numpy()
    lw = df["low"].to_numpy()
    idx = list(df.index)
    out: List[Dict] = []
    for i in range(window + 1, len(df)):
        prior_high = h[i - window:i].max()
        prior_low = lw[i - window:i].min()
        if c[i] > prior_high:
            for j in range(i - 1, max(i - 6, -1), -1):
                if c[j] < o[j]:
                    out.append({"date": _d(idx[j]), "direction": 1, "from": float(lw[j]), "to": float(h[j]),
                                "broken_at": _d(idx[i])})
                    break
        elif c[i] < prior_low:
            for j in range(i - 1, max(i - 6, -1), -1):
                if c[j] > o[j]:
                    out.append({"date": _d(idx[j]), "direction": -1, "from": float(lw[j]), "to": float(h[j]),
                                "broken_at": _d(idx[i])})
                    break
    return out


def find_bos_choch(df: pd.DataFrame, window: int = PIVOT_WINDOW) -> List[Dict]:
    """BOS（顺向突破）/ CHoCH（反向突破）。"""
    h = df["high"].to_numpy()
    lw = df["low"].to_numpy()
    c = df["close"].to_numpy()
    idx = list(df.index)
    out: List[Dict] = []
    trend = 0
    for i in range(window * 2, len(df)):
        prev_high = h[i - window * 2:i - window].max()
        prev_low = lw[i - window * 2:i - window].min()
        if c[i] > prev_high:
            out.append({"date": _d(idx[i]), "kind": "BOS" if trend >= 0 else "CHoCH", "direction": 1,
                        "level": float(prev_high)})
            trend = 1
        elif c[i] < prev_low:
            out.append({"date": _d(idx[i]), "kind": "BOS" if trend <= 0 else "CHoCH", "direction": -1,
                        "level": float(prev_low)})
            trend = -1
    return out


def build(df: pd.DataFrame) -> Dict:
    if df.empty:
        return {"fvg": [], "ob": [], "structure": [], "params": {"pivot_window": PIVOT_WINDOW}}
    return {
        "fvg": find_fvg(df),
        "ob": find_ob(df),
        "structure": find_bos_choch(df),
        "params": {"pivot_window": PIVOT_WINDOW},
    }


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
