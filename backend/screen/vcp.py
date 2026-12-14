#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VCP 波动收缩选股（v7.43 FR-PS-A05）。

Minervini 口径的可判定子集：
  趋势模板  close > MA50 > MA150 > MA200，且 MA200 上行
  回撤结构  自 52 周高点起 2–6 次回撤，幅度逐次递减，最后一次 < 10%
  量能萎缩  近 10 日均量 < 50 日均量（缩量）
  临近突破  close 距 pivot（最近回撤前高点）≤ 5%
输出每只票的四项明细，便于人工复核；**是否上线由样本内外回测决定**。
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd


def _ma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n, min_periods=n).mean()


def trend_template(df: pd.DataFrame) -> Dict:
    """趋势模板四条件。数据不足时 ok=False 并说明。"""
    if len(df) < 220:
        return {"ok": False, "reason": "样本不足 220 根"}
    c = df["close"]
    ma50, ma150, ma200 = _ma(c, 50), _ma(c, 150), _ma(c, 200)
    last = float(c.iloc[-1])
    conds = {
        "close_above_ma50": last > float(ma50.iloc[-1]),
        "ma50_above_ma150": float(ma50.iloc[-1]) > float(ma150.iloc[-1]),
        "ma150_above_ma200": float(ma150.iloc[-1]) > float(ma200.iloc[-1]),
        "ma200_rising": float(ma200.iloc[-1]) > float(ma200.iloc[-21]),
    }
    return {"ok": all(conds.values()), "conditions": conds}


def contractions(df: pd.DataFrame, lookback: int = 250) -> List[Dict]:
    """自 52 周高点起的回撤序列（高点→低点→新高…）。"""
    sub = df.tail(lookback)
    high = sub["high"].to_numpy()
    low = sub["low"].to_numpy()
    if len(sub) < 30:
        return []

    peak_i = int(high.argmax())
    out: List[Dict] = []
    cur_peak = float(high[peak_i])
    cur_peak_i = peak_i
    trough = None
    trough_i = None
    for i in range(peak_i + 1, len(sub)):
        if trough is None or low[i] < trough:
            trough, trough_i = float(low[i]), i
        # 反弹超过 3% 视为一次回撤结束
        if trough is not None and high[i] > trough * 1.03:
            depth = (cur_peak - trough) / cur_peak
            out.append({"from_date": _d(sub.index[cur_peak_i]), "to_date": _d(sub.index[trough_i]),
                        "depth": round(depth, 4)})
            cur_peak, cur_peak_i = float(high[i]), i
            trough, trough_i = None, None

    if trough is not None and trough_i is not None:
        depth = (cur_peak - trough) / cur_peak
        out.append({"from_date": _d(sub.index[cur_peak_i]), "to_date": _d(sub.index[trough_i]),
                    "depth": round(depth, 4)})
    return out


def volume_dry_up(df: pd.DataFrame) -> Dict:
    if "volume" not in df or len(df) < 60:
        return {"ok": False, "ratio": None}
    v10 = float(df["volume"].tail(10).mean())
    v50 = float(df["volume"].tail(50).mean())
    ratio = v10 / v50 if v50 else None
    return {"ok": bool(ratio is not None and ratio < 0.8), "ratio": round(ratio, 3) if ratio else None}


def evaluate(df: pd.DataFrame) -> Dict:
    """单只票的 VCP 评估。"""
    tt = trend_template(df)
    cons = contractions(df)
    vdu = volume_dry_up(df)
    pivot = float(df["high"].tail(250).max())
    last = float(df["close"].iloc[-1])
    dist = (pivot - last) / pivot if pivot else None

    decreasing = len(cons) >= 2 and all(
        cons[i]["depth"] >= cons[i + 1]["depth"] for i in range(len(cons) - 1)
    )
    last_shallow = bool(cons and cons[-1]["depth"] < 0.10)
    near_pivot = dist is not None and dist <= 0.05

    ok = bool(tt["ok"] and decreasing and last_shallow and vdu["ok"] and near_pivot)
    return {
        "ok": ok,
        "trend_template": tt,
        "contractions": cons[-6:],
        "contraction_count": len(cons),
        "decreasing": decreasing,
        "last_shallow": last_shallow,
        "volume_dry_up": vdu,
        "pivot": round(pivot, 4),
        "last_close": round(last, 4),
        "distance_to_pivot": round(dist, 4) if dist is not None else None,
        "near_pivot": near_pivot,
    }


def screen(frames: Dict[str, pd.DataFrame]) -> List[Dict]:
    """批量评估（frames: code → df）。"""
    out: List[Dict] = []
    for code, df in frames.items():
        try:
            r = evaluate(df)
            if r["ok"]:
                out.append({"ts_code": code, **r})
        except Exception:  # pragma: no cover - 单只异常不阻塞
            continue
    return out


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
