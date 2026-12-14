#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""缠论结构（v7.43 FR-PS-A01/A02）。

自研实现，覆盖「包含关系合并 → 分型 → 笔 → 中枢」四步，规则全部可判定：
  1) 包含处理：按当前笔方向合并（向上取高高、向下取低低）
  2) 分型：合并后序列的三根顶/底形态
  3) 笔：相邻异类分型之间至少间隔 4 根合并 K 线，且顶 > 底
  4) 中枢：连续三笔的重叠区间

为何不用 czsc：czsc 依赖 wbt 等重包，会把 CI 时长和锁复杂度抬上去；本实现只取结构层，
参数（最小笔间隔、中枢延展）全部进 params_hash，结论可复现。
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

MIN_BARS_BETWEEN_FX = 4


def merge_inclusive(df: pd.DataFrame) -> List[Dict]:
    """包含关系合并。返回合并后的 K 线序列（保留原始日期区间）。"""
    bars: List[Dict] = []
    for ts, row in df.iterrows():
        h, lw = float(row["high"]), float(row["low"])
        cur = {"date": _d(ts), "high": h, "low": lw, "start": _d(ts), "end": _d(ts)}
        if not bars:
            bars.append(cur)
            continue
        prev = bars[-1]
        contains = (h <= prev["high"] and lw >= prev["low"]) or (h >= prev["high"] and lw <= prev["low"])
        if not contains:
            bars.append(cur)
            continue
        up = len(bars) < 2 or prev["high"] >= bars[-2]["high"]
        if up:
            prev["high"] = max(prev["high"], h)
            prev["low"] = max(prev["low"], lw)
        else:
            prev["high"] = min(prev["high"], h)
            prev["low"] = min(prev["low"], lw)
        prev["end"] = _d(ts)
    return bars


def find_fractals(bars: List[Dict]) -> List[Dict]:
    """顶/底分型。"""
    out: List[Dict] = []
    for i in range(1, len(bars) - 1):
        a, b, c = bars[i - 1], bars[i], bars[i + 1]
        if b["high"] > a["high"] and b["high"] > c["high"] and b["low"] > a["low"] and b["low"] > c["low"]:
            out.append({"index": i, "date": b["date"], "price": b["high"], "kind": "top"})
        elif b["low"] < a["low"] and b["low"] < c["low"] and b["high"] < a["high"] and b["high"] < c["high"]:
            out.append({"index": i, "date": b["date"], "price": b["low"], "kind": "bottom"})
    return out


def build_strokes(fractals: List[Dict], min_gap: int = MIN_BARS_BETWEEN_FX) -> List[Dict]:
    """分型 → 笔。同类分型保留更极端者，异类且间距足够才成笔。"""
    strokes: List[Dict] = []
    last = None
    for fx in fractals:
        if last is None:
            last = fx
            continue
        if fx["kind"] == last["kind"]:
            better = fx["price"] > last["price"] if fx["kind"] == "top" else fx["price"] < last["price"]
            if better:
                last = fx
            continue
        if fx["index"] - last["index"] < min_gap:
            continue
        if fx["kind"] == "top" and fx["price"] <= last["price"]:
            continue
        if fx["kind"] == "bottom" and fx["price"] >= last["price"]:
            continue
        strokes.append({
            "start_date": last["date"], "end_date": fx["date"],
            "start_price": last["price"], "end_price": fx["price"],
            "direction": 1 if fx["kind"] == "top" else -1,
        })
        last = fx
    return strokes


def build_hubs(strokes: List[Dict]) -> List[Dict]:
    """中枢：连续三笔的价格重叠区。"""
    hubs: List[Dict] = []
    i = 0
    while i + 2 < len(strokes):
        s1, s2, s3 = strokes[i], strokes[i + 1], strokes[i + 2]
        highs = [max(s["start_price"], s["end_price"]) for s in (s1, s2, s3)]
        lows = [min(s["start_price"], s["end_price"]) for s in (s1, s2, s3)]
        zg, zd = min(highs), max(lows)
        if zg > zd:
            # 向后延展：只要后续笔仍与该区间重叠就并入同一中枢
            end = s3["end_date"]
            j = i + 3
            while j < len(strokes):
                s = strokes[j]
                if max(s["start_price"], s["end_price"]) >= zd and min(s["start_price"], s["end_price"]) <= zg:
                    end = s["end_date"]
                    j += 1
                else:
                    break
            hubs.append({
                "start_date": s1["start_date"], "end_date": end,
                "high": round(zg, 4), "low": round(zd, 4),
                "strokes": j - i,
            })
            i = j
        else:
            i += 1
    return hubs


def build(df: pd.DataFrame, min_gap: int = MIN_BARS_BETWEEN_FX) -> Dict:
    if df.empty:
        return {"fractals": [], "strokes": [], "hubs": [], "params": {"min_gap": min_gap}}
    bars = merge_inclusive(df)
    fx = find_fractals(bars)
    strokes = build_strokes(fx, min_gap)
    return {
        "fractals": fx,
        "strokes": strokes,
        "hubs": build_hubs(strokes),
        "merged_bars": len(bars),
        "params": {"min_gap": min_gap},
    }


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
