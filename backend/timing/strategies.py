#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""8 个择时策略 (v7.5 FR-7.5-1, 移植自 KHunter timing 系列)

全部基于 T1 OHLCV, T-1 信号防前视, 输出 TimingSignal(Overlay), 不产矩阵。
- 均值回归: 布林(触下轨买/上轨卖)、RSI(超卖买/超买卖)、支撑位(近低支撑买/破位卖)
- 海龟族: 唐奇安通道突破入场 + ATR 加仓 + 通道离场(turtle/low_turtle/turtle_plus)
- 组合: 趋势回调缩量、顺势宝(MACD+布林)
"""

import numpy as np
import pandas as pd

from timing.base import TimingSignal, TimingStrategy, _signal_bar, signal_pos


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def _atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    h, lo, c = df["high"], df["low"], df["close"]
    prev_c = c.shift(1)
    tr = pd.concat([h - lo, (h - prev_c).abs(), (lo - prev_c).abs()], axis=1).max(axis=1)
    return tr.rolling(period).mean()


def _boll(close: pd.Series, period: int, mult: float):
    mid = close.rolling(period).mean()
    std = close.rolling(period).std()
    return mid, mid + mult * std, mid - mult * std


class BollingerTiming(TimingStrategy):
    id = "bollinger"
    name = "布林带择时"
    def evaluate(self, df, use_prev_day_signal=False, params=None):
        p = self._params(params)
        d = self._ascending(df)
        period, mult, buf = int(p.get("period", 20)), float(p.get("multiplier", 2.0)), float(p.get("buy_buffer", 0.02))
        mid, up, low = _boll(d["close"], period, mult)
        d["boll_mid"], d["boll_upper"], d["boll_lower"] = mid, up, low
        bar = _signal_bar(d, use_prev_day_signal)
        if bar.empty or pd.isna(bar.get("boll_lower")):
            return TimingSignal(message="数据不足")
        price = float(bar["close"])
        lower_t = float(bar["boll_lower"]) * (1 + buf)
        if price <= lower_t:
            s = min(abs((float(bar["boll_lower"]) - price) / float(bar["boll_lower"])), 1.0)
            return TimingSignal("buy", s, 1.0, support=float(bar["boll_lower"]),
                                resistance=float(bar["boll_upper"]), message="触及布林下轨")
        if price >= float(bar["boll_upper"]):
            s = min((price - float(bar["boll_upper"])) / float(bar["boll_upper"]), 1.0)
            return TimingSignal("sell", s, 0.0, support=float(bar["boll_lower"]),
                                resistance=float(bar["boll_upper"]), message="触及布林上轨")
        return TimingSignal("hold", 0.0, 1.0, support=float(bar["boll_lower"]),
                            resistance=float(bar["boll_upper"]))


class RSITiming(TimingStrategy):
    id = "rsi"
    name = "RSI择时"
    def evaluate(self, df, use_prev_day_signal=False, params=None):
        p = self._params(params)
        d = self._ascending(df)
        period = int(p.get("period", 14))
        oversold, overbought = float(p.get("oversold", 30)), float(p.get("overbought", 70))
        d["rsi"] = _rsi(d["close"], period)
        bar = _signal_bar(d, use_prev_day_signal)
        rsi = float(bar.get("rsi", 50)) if not pd.isna(bar.get("rsi")) else 50.0
        if rsi < oversold:
            return TimingSignal("buy", min((oversold - rsi) / oversold, 1.0), 1.0,
                                indicators={"rsi": rsi}, message="RSI超卖")
        if rsi > overbought:
            return TimingSignal("sell", min((rsi - overbought) / (100 - overbought), 1.0), 0.0,
                                indicators={"rsi": rsi}, message="RSI超买")
        return TimingSignal("hold", 0.0, 1.0, indicators={"rsi": rsi})


class SupportTiming(TimingStrategy):
    id = "support"
    name = "支撑位择时"

    def evaluate(self, df, use_prev_day_signal=False, params=None):
        """支撑位：回踩支撑买、跌破支撑卖（v7.32 FR-5 重做）

        历史缺陷（EVAL-7.32 §3.2）：支撑取「近 window 日最低价」，但窗口右端
        包含了信号 bar 自己 → 支撑 = min(…, 今日最低) ≤ 今日最低 ≤ 今日收盘，
        而卖条件是 ``price < support * 0.98``，等价于要求「收盘比今日自己的最低价
        还低 2%」，**数学上永不成立**。实测：2 年 133~213 次买入、**0 次卖出**、
        换手 0.00、仓位恒 1.0 —— 界面却显示有买卖点。

        修法（不是简单切口径）：支撑改为**信号 bar 之前的闭合窗口快照**
        （``iloc[pos-window:pos]``），卖条件改为**固定破位阈值**（默认 0，
        即跌破快照支撑就卖）。这样支撑不会因当日创新低而下移，
        buy（回踩）与 sell（破位）也互斥。
        """
        p = self._params(params)
        d = self._ascending(df)
        window = int(p.get("lookback", 20))
        cooldown = int(p.get("cooldown", 10))
        recover = float(p.get("recover", 0.05))
        pos = signal_pos(d, use_prev_day_signal)
        if pos < 1:
            return TimingSignal(message="数据不足")
        bar = _signal_bar(d, use_prev_day_signal)
        # 闭合窗口：严格不含信号 bar，支撑是"过去的低点"，不随当日新低下移
        hist = d.iloc[max(0, pos - window):pos]
        if hist.empty:
            return TimingSignal(message="数据不足")
        support = float(hist["low"].min())
        if not support > 0:
            return TimingSignal(message="数据不足")
        price = float(bar["close"])
        buf = float(p.get("buffer", 0.03))
        break_buf = float(p.get("break_buffer", 0.0))

        # v7.33 FR-4: 破位后冷静期。
        # 支撑取的是滚动窗口最低价，**破位当天这根大阴线会把支撑一起拉低**，
        # 于是次日"价格 < 新支撑*1.03"又成立 → 刚刚止损又买回，来回打水漂。
        # 所以要用「破位前的支撑」（把冷却期排除在窗口外）来判断"最近是否破过位"，
        # 破过就必须先收复 ref*(1+recover) 才允许再买。
        _ref_end = max(0, pos - cooldown)
        ref_hist = d.iloc[max(0, _ref_end - window):_ref_end]
        ref_support = float(ref_hist["low"].min()) if len(ref_hist) else support
        recent_close = d["close"].iloc[max(0, pos - cooldown):pos]
        broke_recently = bool((recent_close < ref_support).any()) if len(recent_close) and ref_support > 0 else False

        if price < support * (1 - break_buf):
            return TimingSignal("sell", 0.8, 0.0, support=round(support, 2),
                                indicators={"support": round(support, 2), "price": round(price, 2),
                                            "broke_recently": broke_recently},
                                message="跌破支撑")
        if price <= support * (1 + buf) and price >= support * (1 - break_buf):
            if broke_recently and price < ref_support * (1 + recover):
                return TimingSignal("hold", 0.0, 1.0, support=round(support, 2),
                                    indicators={"support": round(support, 2),
                                                "ref_support": round(ref_support, 2),
                                                "price": round(price, 2),
                                                "broke_recently": True},
                                    message="破位冷静期（需收复 %.1f）" % (ref_support * (1 + recover)))
            strength = round(min(1.0, (support * (1 + buf) - price)
                                 / max(support * buf, 1e-9)), 4)
            return TimingSignal("buy", max(0.2, 0.6 * strength), 1.0, support=round(support, 2),
                                indicators={"support": round(support, 2), "price": round(price, 2),
                                            "broke_recently": broke_recently},
                                message="回踩支撑")
        return TimingSignal("hold", 0.0, 1.0, support=round(support, 2),
                            indicators={"support": round(support, 2), "price": round(price, 2),
                                        "broke_recently": broke_recently})


class TurtleTiming(TimingStrategy):
    id = "turtle"
    name = "海龟择时"
    def evaluate(self, df, use_prev_day_signal=False, params=None):
        return _turtle_core(self, df, use_prev_day_signal, params, low=False, plus=False)


class LowTurtleTiming(TimingStrategy):
    id = "low_turtle"
    name = "低位海龟"
    def evaluate(self, df, use_prev_day_signal=False, params=None):
        return _turtle_core(self, df, use_prev_day_signal, params, low=True, plus=False)


class TurtlePlusTiming(TimingStrategy):
    id = "turtle_plus"
    name = "海龟plus"
    def evaluate(self, df, use_prev_day_signal=False, params=None):
        return _turtle_core(self, df, use_prev_day_signal, params, low=False, plus=True)


def _turtle_core(st, df, use_prev, params, low, plus):
    """海龟族核心: 唐奇安通道突破入场, ATR 加仓, 通道/ATR 离场

    v7.33 的结论是**维持原口径**，但把 ATR 接进风控并留成开关：

    1. 原实现 ``atr_v`` 只用来算 ``strength``（一个展示值），完全没参与买卖判定
       —— 这仍是缺陷，现已接入吊灯离场 ``近 n_out 日最高 − k*ATR``。
    2. 但把它**设为默认是被实测否决的**：12 标的 2 年配对检验，吊灯离场比原通道
       离场**平均差 6.2pp、10/12 标的不如原来**（样本内 −5.0 / 样本外 −1.1）。
       原因是本样本（2025-2026 大盘蓝筹）里"快离场"起的是减仓作用，不是止损。

    所以默认仍是 ``exit_mode='channel'`` + ``n_exit=5/6``；``'atr'`` / ``'both'``
    是**可选实验档**。改默认前必须重跑 ``scripts/diag_7_33/_ab_v733.py``：
    12 标的 × 样本内外 × 配对比较，不接受"换个样本就更好"。
    """
    p = st._params(params)
    d = st._ascending(df)
    n_in = int(p.get("n_entry", 10 if not low else 1))
    # v7.33 实测否决：曾把默认改成 max(2*n_in,10)（"离场通道不得窄于入场"），
    # 12 标的 2 年配对检验 **10/12 更差、均值 −6.2pp**（样本内 −5.0 / 样本外 −1.1）。
    # 原判断"74 笔成交=churn"来自一个引擎缺陷（暴露不保持，见 overlay.py），
    # 修好之后海龟本来就只有 22 笔/2 年，并不高换手。故维持原口径，ATR 只作开关。
    _exit_default = 6 if low else 5
    n_out = int(p.get("n_exit", _exit_default))
    atr_p = int(p.get("atr_period", 10 if not low else 12))
    k_atr = float(p.get("exit_atr", 2.5))
    if len(d) < max(n_in, n_out, atr_p, 20) + 1:
        return TimingSignal(message="数据不足")
    idx = signal_pos(d, use_prev)
    bar = _signal_bar(d, use_prev)  # _turtle_core 内参数名为 use_prev
    entry_high = float(d["high"].iloc[max(0, idx - n_in):idx].max())  # 前n_in日最高(不含当日)
    win = d.iloc[max(0, idx - n_out):idx]
    exit_low = float(win["low"].min()) if len(win) else float(bar["low"])
    recent_high = float(win["high"].max()) if len(win) else float(bar["high"])
    atr_s = _atr(d, atr_p)
    atr_v = float(atr_s.iloc[idx]) if not pd.isna(atr_s.iloc[idx]) else 0.0
    price = float(bar["close"])

    exit_mode = str(p.get("exit_mode", "channel"))   # v7.33: 默认维持通道离场，ATR 为可选
    chandelier = recent_high - k_atr * atr_v if atr_v > 0 else exit_low
    if exit_mode == "channel":
        exit_line = exit_low
    elif exit_mode == "both":
        exit_line = min(chandelier, exit_low)   # 两者都破才走 → 更宽的离场
    else:
        exit_line = chandelier
    # 离场优先
    if price < exit_line:
        return TimingSignal("sell", 0.8, 0.0, support=round(exit_line, 2),
                            indicators={"exit_line": round(exit_line, 2),
                                        "exit_low": round(exit_low, 2),
                                        "atr": round(atr_v, 3), "exit_mode": exit_mode},
                            message="跌破海龟离场线(%s)" % exit_mode)
    # 入场(突破n_in日高点); low 变体额外要求不高于MA20(低位)
    if price > entry_high:
        if low and "close" in d.columns:
            ma20 = float(d["close"].iloc[max(0, idx - 19):idx + 1].mean())
            if price > ma20 * 1.05:
                return TimingSignal("hold", 0.0, 1.0, message="低位海龟: 价格过高过滤")
        strength = min((price - entry_high) / max(atr_v, 1e-6) * 0.1, 1.0)
        if plus:
            # turtle_plus 只做第二买点: 有持仓则加仓(此处以突破强度代理)
            return TimingSignal("add", strength, 1.0, add_count=1, message="海龟plus突破加仓")
        return TimingSignal("buy", strength, 1.0, message="海龟通道突破")
    return TimingSignal("hold", 0.0, 1.0, message="海龟无信号")


class UptrendPullbackTiming(TimingStrategy):
    id = "uptrend_pullback"
    name = "趋势回调缩量"
    def evaluate(self, df, use_prev_day_signal=False, params=None):
        p = self._params(params)
        d = self._ascending(df)
        ma_n = int(p.get("ma_period", 20))
        vol_ratio = float(p.get("vol_ratio", 0.8))
        bar = _signal_bar(d, use_prev_day_signal)
        if bar.empty or len(d) < ma_n + 1:
            return TimingSignal(message="数据不足")
        idx = signal_pos(d, use_prev_day_signal)
        ma = float(d["close"].iloc[idx - ma_n + 1:idx + 1].mean())
        vol_now = float(bar["volume"])
        vol_avg = float(d["volume"].iloc[max(0, idx - 5):idx].mean())
        price = float(bar["close"])
        trend_up = price > ma and d["close"].iloc[idx] > d["close"].iloc[max(0, idx - ma_n)]
        if trend_up and vol_avg > 0 and vol_now < vol_avg * vol_ratio and price < d["high"].iloc[max(0, idx - 5):idx + 1].max():
            return TimingSignal("add", 0.6, 1.0, add_count=1, message="上升趋势回调缩量")
        if price < ma * 0.95:
            return TimingSignal("sell", 0.7, 0.0, message="跌破趋势均线")
        return TimingSignal("hold", 0.0, 1.0)


class ShunShiBaoTiming(TimingStrategy):
    id = "macd_bollinger"
    name = "顺势宝(MACD+布林)"

    def evaluate(self, df, use_prev_day_signal=False, params=None):
        """MACD + 布林：**金叉事件买入**，空头破中轨卖出（v7.33 FR-2）

        历史缺陷（EVAL-7.33 §3 C3）：买入条件是 ``dif > dea`` —— 那是**状态**
        不是**事件**。462 个交易日里 337 天（73%）都满足，于是"信号"等于
        "每天都在喊买"，换手 40 笔全靠成本堆出来（毛 +4.0pp，净 −1.5pp）。
        真正的金叉一年只有 5~10 次。

        修法：买入改判**当日金叉**（前一日 dif ≤ dea 且当日 dif > dea）；
        卖出保留状态判定（``dif < dea`` 且跌破中轨）——离场用状态是对的，
        否则死叉那天没卖成，要等下一次死叉才能走。

        ``entry_mode='state'`` 可回退到旧行为（仅供对比实验）。
        """
        p = self._params(params)
        d = self._ascending(df)
        period, mult = int(p.get("period", 20)), float(p.get("multiplier", 2.0))
        mid, up, low = _boll(d["close"], period, mult)
        d["mid"], d["up"], d["low"] = mid, up, low
        ef = d["close"].ewm(span=12, adjust=False).mean()
        es = d["close"].ewm(span=26, adjust=False).mean()
        d["dif"] = ef - es
        d["dea"] = d["dif"].ewm(span=9, adjust=False).mean()
        pos = signal_pos(d, use_prev_day_signal)
        bar = _signal_bar(d, use_prev_day_signal)
        if bar.empty or pd.isna(bar.get("mid")) or pos < 1:
            return TimingSignal(message="数据不足")
        price = float(bar["close"])
        dif, dea = float(bar["dif"]), float(bar["dea"])
        diff_p = float(d["dif"].iloc[pos - 1])
        dea_p = float(d["dea"].iloc[pos - 1])
        golden_cross = diff_p <= dea_p and dif > dea
        dead_cross = diff_p >= dea_p and dif < dea
        macd_up = dif > dea

        entry_mode = str(p.get("entry_mode", "event"))
        can_buy = golden_cross if entry_mode == "event" else macd_up
        if can_buy and price > float(bar["mid"]) and price <= float(bar["up"]):
            msg = "MACD金叉+站中轨" if entry_mode == "event" else "MACD多头+站中轨"
            return TimingSignal("buy", 0.7, 1.0,
                                indicators={"dif": round(dif, 4), "dea": round(dea, 4),
                                            "golden_cross": bool(golden_cross)},
                                message=msg)
        # 卖出仍用状态：死叉当日 + 破中轨，或空头趋势中跌破中轨 2%
        if (dead_cross and price < float(bar["mid"])) or (
                not macd_up and price < float(bar["mid"]) * 0.98):
            return TimingSignal("sell", 0.7, 0.0,
                                indicators={"dif": round(dif, 4), "dea": round(dea, 4)},
                                message="MACD死叉+破中轨")
        return TimingSignal("hold", 0.0, 1.0)
