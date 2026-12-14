#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VSA 量价观察点（v7.44 FR-PS-R04，研究模式）。

三类信号均为「观察点」，不是买卖建议（文案门禁 Q04 会扫措辞）：
  No Demand      ：上涨日量能显著低于前两日均量（缺乏买盘跟进）
  No Supply      ：下跌日量能显著低于前两日均量（抛压枯竭）
  Stopping Volume：大幅下跌 + 巨量 + 收盘明显收回（承接出现）
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

VOL_DRY = 0.7
VOL_HUGE = 1.8
BIG_DROP = 0.03
CLOSE_RECOVER = 0.5


def build(df: pd.DataFrame) -> Dict:
    if len(df) < 25:
        return {"signals": [], "note": "研究模式：样本不足"}

    o = df["open"].to_numpy()
    h = df["high"].to_numpy()
    lw = df["low"].to_numpy()
    c = df["close"].to_numpy()
    v = df["volume"].to_numpy()
    idx = list(df.index)

    sig: List[Dict] = []
    for i in range(2, len(df)):
        base = float(v[i - 2:i].mean())
        if base <= 0:
            continue
        vr = float(v[i] / base)
        rng = max(h[i] - lw[i], 1e-9)
        close_pos = (c[i] - lw[i]) / rng

        if c[i] > o[i] and vr <= VOL_DRY:
            sig.append({"date": _d(idx[i]), "kind": "no_demand", "vol_ratio": round(vr, 2)})
        elif c[i] < o[i] and vr <= VOL_DRY:
            sig.append({"date": _d(idx[i]), "kind": "no_supply", "vol_ratio": round(vr, 2)})
        elif (c[i] - c[i - 1]) / max(c[i - 1], 1e-9) <= -BIG_DROP and vr >= VOL_HUGE and close_pos >= CLOSE_RECOVER:
            sig.append({"date": _d(idx[i]), "kind": "stopping_volume", "vol_ratio": round(vr, 2)})

    return {"signals": sig, "note": "研究模式：量价观察点，非买卖建议"}


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
