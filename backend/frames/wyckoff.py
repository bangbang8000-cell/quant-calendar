#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""威科夫阶段与信号（v7.44 FR-PS-R02，研究模式）。

阶段判定用「区间位置 + 量能」两条可回溯规则，不引入主观描述：
  吸筹 accumulation：60 日区间振幅 < 20%，价格处于区间下半部，量能萎缩
  拉升 markup      ：价格 > 区间上沿，量能放大
  派发 distribution：60 日区间振幅 < 20%，价格处于区间上半部，量能放大
  下跌 markdown    ：价格 < 区间下沿
信号：
  Spring：跌破区间下沿后 3 根内收回
  SOS   ：放量突破区间上沿
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

WINDOW = 60
RANGE_MAX = 0.20
VOL_UP = 1.3
VOL_DOWN = 0.8


def _stage(i: int, high, low, close, vol, vol_ma) -> str:
    w = slice(max(0, i - WINDOW), i + 1)
    hi, lo = float(high[w].max()), float(low[w].min())
    rng = (hi - lo) / max(lo, 1e-9)
    pos = (close[i] - lo) / max(hi - lo, 1e-9)
    vr = float(vol[i] / vol_ma[i]) if vol_ma[i] else 1.0

    if close[i] > hi * 1.001 and vr >= VOL_UP:
        return "markup"
    if close[i] < lo * 0.999:
        return "markdown"
    if rng < RANGE_MAX and pos <= 0.4 and vr <= VOL_DOWN:
        return "accumulation"
    if rng < RANGE_MAX and pos >= 0.6 and vr >= VOL_UP:
        return "distribution"
    return "range"


def build(df: pd.DataFrame) -> Dict:
    if len(df) < WINDOW + 5:
        return {"segments": [], "signals": [], "note": "研究模式：样本不足"}

    high = df["high"].to_numpy()
    low = df["low"].to_numpy()
    close = df["close"].to_numpy()
    vol = df["volume"].to_numpy() if "volume" in df else None
    if vol is None:
        return {"segments": [], "signals": [], "note": "缺少成交量"}
    vol_ma = df["volume"].rolling(20, min_periods=1).mean().to_numpy()
    idx = list(df.index)

    stages: List[Dict] = []
    for i in range(WINDOW, len(df)):
        stages.append({"date": _d(idx[i]), "stage": _stage(i, high, low, close, vol, vol_ma)})

    # 相邻同阶段合并成色带
    segments: List[Dict] = []
    for s in stages:
        if segments and segments[-1]["stage"] == s["stage"]:
            segments[-1]["end_date"] = s["date"]
        else:
            segments.append({"start_date": s["date"], "end_date": s["date"], "stage": s["stage"]})

    signals: List[Dict] = []
    for i in range(WINDOW + 1, len(df)):
        lo = float(low[max(0, i - WINDOW):i].min())
        hi = float(high[max(0, i - WINDOW):i].max())
        vr = float(vol[i] / vol_ma[i]) if vol_ma[i] else 1.0
        if low[i] < lo and close[i] > lo:
            signals.append({"date": _d(idx[i]), "kind": "spring", "level": round(lo, 4)})
        elif close[i] > hi and vr >= VOL_UP:
            signals.append({"date": _d(idx[i]), "kind": "sos", "level": round(hi, 4)})

    return {"segments": segments, "signals": signals, "note": "研究模式：阶段判定为规则近似"}


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
