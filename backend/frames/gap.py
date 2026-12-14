#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""缺口识别、分类与回补统计（v7.41 FR-PS-F06/F07）。

判定纯几何：相邻两根 K 线的区间不重叠即为缺口。
四分类用「前置形态 + 量能」两条可判定规则，不引入主观描述。
回补口径：价格回到缺口起始价（向上缺口＝回到前一根 high 之下）。
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

LOOKBACK = 20
FLAT_AMP = 0.08        # 缺口前 20 日振幅 < 8% 视为横盘
STRONG_MOVE = 0.15     # 缺口前 20 日涨跌幅 > 15% 视为已走完
VOL_MULT = 1.5


def detect(df: pd.DataFrame) -> List[Dict]:
    """识别全部缺口并分类。"""
    if len(df) < LOOKBACK + 2:
        return []
    high = df["high"].to_numpy()
    low = df["low"].to_numpy()
    close = df["close"].to_numpy()
    vol = df["volume"].to_numpy() if "volume" in df else None
    idx = list(df.index)

    gaps: List[Dict] = []
    for i in range(LOOKBACK, len(df)):
        up = low[i] > high[i - 1]
        down = high[i] < low[i - 1]
        if not (up or down):
            continue

        window = slice(i - LOOKBACK, i)
        amp = (high[window].max() - low[window].min()) / max(close[i - 1], 1e-9)
        move = (close[i - 1] - close[i - LOOKBACK]) / max(close[i - LOOKBACK], 1e-9)
        vol_ratio = 1.0
        if vol is not None:
            base = vol[max(0, i - 10):i].mean()
            vol_ratio = float(vol[i] / base) if base > 0 else 1.0

        if amp < FLAT_AMP and vol_ratio >= VOL_MULT:
            kind = "breakaway"
        elif abs(move) > STRONG_MOVE and vol_ratio < 1.0:
            kind = "exhaustion"
        elif (up and move > 0) or (down and move < 0):
            kind = "runaway"
        else:
            kind = "common"

        gaps.append({
            "date": _d(idx[i]),
            "direction": 1 if up else -1,
            "kind": kind,
            "from": float(high[i - 1] if up else low[i - 1]),
            "to": float(low[i] if up else high[i]),
            "size_pct": round(abs((low[i] if up else high[i]) - (high[i - 1] if up else low[i - 1]))
                              / max(close[i - 1], 1e-9) * 100, 2),
            "vol_ratio": round(vol_ratio, 2),
            "index": i,
        })
    return gaps


def fill_status(df: pd.DataFrame, gaps: List[Dict]) -> List[Dict]:
    """回补状态与所需天数。"""
    if not gaps:
        return []
    low = df["low"].to_numpy()
    high = df["high"].to_numpy()
    idx = list(df.index)
    out = []
    for g in gaps:
        start = g["index"] + 1
        filled_i = None
        if g["direction"] > 0:
            for j in range(start, len(df)):
                if low[j] <= g["from"]:
                    filled_i = j
                    break
        else:
            for j in range(start, len(df)):
                if high[j] >= g["from"]:
                    filled_i = j
                    break
        g2 = {k: v for k, v in g.items() if k != "index"}
        g2["filled"] = filled_i is not None
        g2["filled_date"] = _d(idx[filled_i]) if filled_i is not None else None
        g2["filled_days"] = (filled_i - g["index"]) if filled_i is not None else None
        out.append(g2)
    return out


def stats(gaps: List[Dict]) -> Dict:
    """回补概率 / 平均天数 / 未回补清单（FR-PS-F07）。"""
    if not gaps:
        return {"count": 0, "filled": 0, "fill_rate": None, "avg_days": None, "open": []}
    filled = [g for g in gaps if g.get("filled")]
    days = [g["filled_days"] for g in filled if g.get("filled_days") is not None]
    return {
        "count": len(gaps),
        "filled": len(filled),
        "fill_rate": round(len(filled) / len(gaps), 4),
        "avg_days": round(sum(days) / len(days), 1) if days else None,
        "by_kind": _by_kind(gaps),
        "open": [g for g in gaps if not g.get("filled")],
    }


def _by_kind(gaps: List[Dict]) -> Dict:
    out: Dict[str, Dict] = {}
    for g in gaps:
        b = out.setdefault(g["kind"], {"count": 0, "filled": 0})
        b["count"] += 1
        b["filled"] += 1 if g.get("filled") else 0
    for b in out.values():
        b["fill_rate"] = round(b["filled"] / b["count"], 4) if b["count"] else None
    return out


def build(df: pd.DataFrame) -> Dict:
    gaps = fill_status(df, detect(df))
    return {"gaps": gaps, "stats": stats(gaps)}


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
