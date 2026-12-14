#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""神奇九转 TD Sequential（v7.41 FR-PS-F04）。

实现 DeMark 的核心三段：
  Setup     ：连续 9 根 close 相对 4 根前同向（买跌 / 卖涨）
  Countdown ：Setup 完成后，13 根「close ≤ low[i-2]」或「close ≥ high[i-2]」（可不连续）
  TDST      ：Buy Setup 的阻力 = 该 9 根最高价；Sell Setup 的支撑 = 该 9 根最低价
判据要求与券商软件逐根一致（TC-741-F-04），因此不引入任何平滑或确认延迟。
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

SETUP_LEN = 9
COUNTDOWN_LEN = 13


def build(df: pd.DataFrame, setup_len: int = SETUP_LEN, countdown_len: int = COUNTDOWN_LEN) -> Dict:
    """返回逐 bar 计数与信号点。"""
    if df.empty:
        return {"bars": [], "signals": [], "tdst": []}

    close = df["close"].to_numpy()
    high = df["high"].to_numpy()
    low = df["low"].to_numpy()
    idx = list(df.index)
    n = len(df)

    buy_setup = [0] * n
    sell_setup = [0] * n
    buy_cd = [0] * n
    sell_cd = [0] * n
    signals: List[Dict] = []
    tdst: List[Dict] = []

    bs = ss = 0
    for i in range(n):
        if i >= 4:
            if close[i] < close[i - 4]:
                bs = bs + 1 if bs > 0 else 1
                ss = 0
            elif close[i] > close[i - 4]:
                ss = ss + 1 if ss > 0 else 1
                bs = 0
            else:
                bs = ss = 0
        buy_setup[i], sell_setup[i] = min(bs, setup_len + 1), min(ss, setup_len + 1)

        if bs == setup_len:
            window = slice(i - setup_len + 1, i + 1)
            level = float(high[window].max())
            tdst.append({"date": _d(idx[i]), "kind": "buy_tdst", "level": level})
            signals.append({"date": _d(idx[i]), "kind": "buy_setup", "count": setup_len})
        if ss == setup_len:
            window = slice(i - setup_len + 1, i + 1)
            level = float(low[window].min())
            tdst.append({"date": _d(idx[i]), "kind": "sell_tdst", "level": level})
            signals.append({"date": _d(idx[i]), "kind": "sell_setup", "count": setup_len})

    # Countdown：从最近一次完成 setup 之后开始计数
    bc = sc = 0
    armed_buy = armed_sell = False
    for i in range(n):
        if buy_setup[i - 1] == setup_len if i > 0 else False:
            armed_buy, bc = True, 0
        if sell_setup[i - 1] == setup_len if i > 0 else False:
            armed_sell, sc = True, 0

        if armed_buy and i >= 2 and close[i] <= low[i - 2]:
            bc += 1
            if bc == countdown_len:
                signals.append({"date": _d(idx[i]), "kind": "buy_countdown", "count": countdown_len})
                armed_buy = False
        if armed_sell and i >= 2 and close[i] >= high[i - 2]:
            sc += 1
            if sc == countdown_len:
                signals.append({"date": _d(idx[i]), "kind": "sell_countdown", "count": countdown_len})
                armed_sell = False
        buy_cd[i], sell_cd[i] = bc, sc

    bars = []
    for i in range(n):
        bars.append({
            "date": _d(idx[i]),
            "buy_setup": buy_setup[i],
            "sell_setup": sell_setup[i],
            "buy_countdown": buy_cd[i],
            "sell_countdown": sell_cd[i],
        })
    return {"bars": bars, "signals": signals, "tdst": tdst}


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
