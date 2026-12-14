#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形态上下文过滤（v7.40 FR-PS-C01 ~ C03）。

三层，逐层独立可测：
  L1 位置：形态出现在 MA60±1.5ATR、或前 60 日高/低点 ±0.5ATR、或缺口边缘
  L2 趋势：MA20 在 MA120 上方且 20 日斜率 > 0（可选叠加 ADX≥25，默认关）
  L3 量能：形态当根成交量 ≥ 前 10 周期均量 × 1.5

level = l1 + l2 + l3（0~3）。前端按 level==3 实心、<3 空心（FR-PS-U04）。
"""

from __future__ import annotations

import logging
from typing import Dict

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

ATR_PERIOD = 14
MA_POSITION = 60
POS_ATR_MULT = 1.5
SWING_LOOKBACK = 60
SWING_ATR_MULT = 0.5
VOLUME_LOOKBACK = 10
VOLUME_MULT = 1.5
ADX_THRESHOLD = 25.0


def _atr(df: pd.DataFrame, period: int = ATR_PERIOD) -> pd.Series:
    high, low, close = df["high"], df["low"], df["close"]
    prev = close.shift(1)
    tr = pd.concat([(high - low).abs(), (high - prev).abs(), (low - prev).abs()], axis=1).max(axis=1)
    return tr.rolling(period, min_periods=1).mean()


def _adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """简化 ADX（Wilder 平滑），仅用于 L2 可选门限；不参与默认口径。"""
    high, low, close = df["high"], df["low"], df["close"]
    up = high.diff()
    down = -low.diff()
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    tr = pd.concat([(high - low).abs(), (high - close.shift(1)).abs(), (low - close.shift(1)).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / period, adjust=False).mean()
    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(alpha=1 / period, adjust=False).mean() / atr
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(alpha=1 / period, adjust=False).mean() / atr
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.ewm(alpha=1 / period, adjust=False).mean().fillna(0.0)


def build_context(
    df: pd.DataFrame,
    use_adx_gate: bool = False,
    gate_mode: str = "ma_slope",
) -> Dict[str, dict]:
    """为每根 bar 计算 {date: {l1,l2,l3,level}}。

    gate_mode="ma_slope"（默认）：MA20>MA120 且 MA20 20 日斜率为正。
    gate_mode="adx"：MA 条件 + ADX≥25（FR-PS-F03，默认关）。
    """
    if df.empty:
        return {}
    close = df["close"]
    atr = _atr(df)
    ma60 = close.rolling(MA_POSITION, min_periods=1).mean()
    ma20 = close.rolling(20, min_periods=1).mean()
    ma120 = close.rolling(120, min_periods=1).mean()
    slope20 = ma20.diff(20)

    swing_high = df["high"].rolling(SWING_LOOKBACK, min_periods=1).max()
    swing_low = df["low"].rolling(SWING_LOOKBACK, min_periods=1).min()

    vol_ma = df["volume"].rolling(VOLUME_LOOKBACK, min_periods=1).mean() if "volume" in df else None

    # 缺口边缘：当根 low > 前根 high 或 high < 前根 low
    prev_high = df["high"].shift(1)
    prev_low = df["low"].shift(1)
    near_gap = ((df["low"] > prev_high) | (df["high"] < prev_low)).fillna(False)

    adx_ok = _adx(df) >= ADX_THRESHOLD if gate_mode == "adx" else None

    out: Dict[str, dict] = {}
    for i, ts in enumerate(df.index):
        c = float(close.iloc[i])
        a = float(atr.iloc[i]) if not np.isnan(atr.iloc[i]) else 0.0

        l1 = False
        if a > 0:
            if abs(c - float(ma60.iloc[i])) <= POS_ATR_MULT * a:
                l1 = True
            elif abs(c - float(swing_high.iloc[i])) <= SWING_ATR_MULT * a:
                l1 = True
            elif abs(c - float(swing_low.iloc[i])) <= SWING_ATR_MULT * a:
                l1 = True
        if bool(near_gap.iloc[i]):
            l1 = True

        l2 = bool(ma20.iloc[i] > ma120.iloc[i] and slope20.iloc[i] > 0)
        if gate_mode == "adx" and adx_ok is not None:
            l2 = bool(l2 and abool(adx_ok.iloc[i]))

        l3 = False
        if vol_ma is not None:
            vm = float(vol_ma.iloc[i])
            if vm > 0:
                l3 = float(df["volume"].iloc[i]) >= VOLUME_MULT * vm

        level = int(l1) + int(l2) + int(l3)
        out[_d(ts)] = {"l1": l1, "l2": l2, "l3": l3, "level": level}
    return out


def abool(v) -> bool:
    return bool(v) if v is not None and not (isinstance(v, float) and np.isnan(v)) else False


def _d(ts) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y%m%d")
    return str(ts).replace("-", "")[:8]
