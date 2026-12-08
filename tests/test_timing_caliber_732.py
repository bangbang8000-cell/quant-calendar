#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.32 FR-4/5/6（TC-732-4-*）: 信号口径统一 + 海龟/支撑位可达性

背景（EVAL-7.32 §3.1/§3.2）: 4 个用「idx 窗口」的策略（海龟×3 + 支撑位）
在数学上不可能出信号 —— 窗口把信号 bar 自己圈了进去：
  - 海龟：``entry_high = max(high[窗口])``，而 ``close ≤ high ≤ max`` ⇒ 突破永假；
  - 支撑位：``support = min(low[窗口]) ≤ 今日最低 ≤ 今日收盘`` ⇒ ``price < support*0.98`` 永假。

原契约测试 100% 通过，因为它只断言"返回 TimingSignal 且 action 合法"，而 hold 合法。
本文件补的正是那句缺失的断言：**策略必须可能产生信号**（构造必然触发序列 → 必出对应动作）。
"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BE = os.path.join(ROOT, "backend")
if BE not in sys.path:
    sys.path.insert(0, BE)

from timing.base import _signal_bar, signal_pos  # noqa: E402
from timing.registry import TIMING_REGISTRY  # noqa: E402
from timing.strategies import (SupportTiming, TurtleTiming,  # noqa: E402
                               LowTurtleTiming, TurtlePlusTiming)

ALL_SIDS = ("turtle", "low_turtle", "turtle_plus", "support",
            "bollinger", "rsi", "uptrend_pullback", "macd_bollinger")


def _df(closes, highs=None, lows=None, volumes=None):
    n = len(closes)
    highs = highs if highs is not None else [c * 1.01 for c in closes]
    lows = lows if lows is not None else [c * 0.99 for c in closes]
    volumes = volumes if volumes is not None else [1_000_000] * n
    return pd.DataFrame({
        "date": pd.bdate_range("2025-01-01", periods=n).strftime("%Y-%m-%d"),
        "open": closes, "high": highs, "low": lows, "close": closes,
        "volume": volumes,
    })


# ─── TC-732-4-1 信号位置单一来源 ─────────────────────────


def test_tc_4_1_signal_pos_contract():
    df = _df([10.0] * 10)
    assert signal_pos(df, False) == 9      # 默认：最后一根（T 日收盘）
    assert signal_pos(df, True) == 8       # 兼容模式：倒数第二根
    assert signal_pos(df.iloc[:1], True) == 0
    assert signal_pos(df.iloc[:0], False) == -1
    assert _signal_bar(df, False)["date"] == df.iloc[-1]["date"]
    assert _signal_bar(df, True)["date"] == df.iloc[-2]["date"]


def test_tc_4_1_no_strategy_uses_index_based_hack():
    """全仓禁止再出现 `idx = d.index[-1] if use_prev ...`（reset_index 后两种写法恒等，是 bug 根源）"""
    path = os.path.join(BE, "timing", "strategies.py")
    with open(path, "r", encoding="utf-8") as f:
        src = f.read()
    assert "d.index[-1]" not in src, "窗口索引必须走 signal_pos，不得自算"
    assert src.count("signal_pos(") >= 3


# ─── TC-732-4-2 海龟族突破可达 ───────────────────────────


@pytest.mark.parametrize("cls,jump", [(TurtleTiming, 12.0),
                                       (LowTurtleTiming, 10.25),
                                       (TurtlePlusTiming, 12.0)])
def test_tc_4_2_turtle_breakout_reachable(cls, jump):
    """横盘后最后一根突破 → 必须给出 buy/add（而不是 hold）

    低位海龟多一层 ``price > MA20*1.05`` 过滤（设计如此），故用温和突破幅度构造；
    其余两个用大突破，确保"突破条件本身"可达。
    """
    closes = [10.0 + 0.01 * i for i in range(20)] + [jump]
    highs = [c + 0.02 for c in closes]
    lows = [c - 0.02 for c in closes]
    df = _df(closes, highs, lows)
    sig = cls().evaluate(df, use_prev_day_signal=False)
    assert sig.action in ("buy", "add"), f"{cls.id} 突破日未给信号: {sig.action} {sig.message}"


@pytest.mark.parametrize("cls", [TurtleTiming, LowTurtleTiming, TurtlePlusTiming])
def test_tc_4_2_turtle_window_excludes_signal_bar(cls):
    """窗口必须闭合在信号 bar 之前：把最后一根的 high 抬到天上也不该影响 entry_high

    做法：同一段历史，末根 high=999 时若 entry_high 里含末根，突破就不可能成立。
    """
    closes = [10.0] * 20 + [10.05]
    highs = [10.02] * 20 + [999.0]
    lows = [9.98] * 21
    df = _df(closes, highs, lows)
    sig = cls().evaluate(df, use_prev_day_signal=False)
    # entry_high 若含末根 → 恒 999 → 不可能 buy；正确实现下 entry_high≈10.02, price 10.05 → 突破
    assert sig.action in ("buy", "add"), f"窗口把信号 bar 圈进去了: {sig.message}"


def test_tc_4_2_turtle_has_both_sides():
    """同一段真实形态序列里买与卖都应出现（不再恒 0）"""
    rng = np.random.default_rng(7)
    closes = list(10 + np.cumsum(rng.normal(0, 0.15, 120)))
    df = _df([float(c) for c in closes])
    st = TurtleTiming()
    actions = {st.evaluate(df.iloc[:i + 1], False).action for i in range(15, len(df))}
    assert "buy" in actions and "sell" in actions, actions


# ─── TC-732-4-3 支撑位破位可达 ───────────────────────────


def test_tc_4_3_support_breakout_reachable():
    """横盘 20 日后跌破前低 → 必须 sell（历史实现永不出卖）"""
    closes = [10.0] * 20 + [9.5]
    lows = [9.9] * 20 + [9.45]
    highs = [10.1] * 21
    df = _df(closes, highs, lows)
    sig = SupportTiming().evaluate(df, use_prev_day_signal=False)
    assert sig.action == "sell", f"破位未出卖信号: {sig.action} {sig.message}"


def test_tc_4_3_support_snapshot_not_moving():
    """支撑是"过去 20 日最低"的快照，不随当日创新低下移"""
    closes = [10.0] * 20 + [9.5]
    lows = [9.9] * 20 + [9.45]
    highs = [10.1] * 21
    df = _df(closes, highs, lows)
    sig = SupportTiming().evaluate(df, use_prev_day_signal=False)
    assert sig.support == pytest.approx(9.9), "支撑应取信号 bar 之前窗口的最低价"


def test_tc_4_3_support_both_sides_and_partial_exposure():
    """buy/sell 都出现，且平均仓位落在 (0,1) —— 不再恒 1.0（=买入持有）"""
    rng = np.random.default_rng(11)
    closes = list(10 + np.cumsum(rng.normal(0, 0.2, 150)))
    df = _df([float(c) for c in closes])
    st = SupportTiming()
    sigs = [st.evaluate(df.iloc[:i + 1], False) for i in range(25, len(df))]
    acts = {s.action for s in sigs}
    assert "buy" in acts and "sell" in acts, acts
    avg_exp = sum(s.target_exposure for s in sigs) / len(sigs)
    assert 0 < avg_exp < 1, f"平均仓位 {avg_exp} 说明仍等价买入持有"


# ─── TC-732-4-4 8 策略可达性总表（回归门） ───────────────


@pytest.mark.parametrize("sid", ALL_SIDS)
def test_tc_4_4_every_strategy_can_signal_on_some_series(sid):
    """每个策略在"足够折腾"的随机游走上至少能产生一次非 hold —— 反"死策略"门禁"""
    rng = np.random.default_rng(hash(sid) % 2**32)
    if sid == "rsi":
        # RSI 需要明确超买/超卖：先单边下跌 80 根再单边上涨 80 根
        closes = list(np.linspace(20, 12, 80)) + list(np.linspace(12, 20, 80))
    else:
        closes = list(10 + np.cumsum(rng.normal(0, 0.25, 200)))
    vols = [1_000_000 * float(x) for x in rng.uniform(0.4, 1.6, len(closes))]
    df = _df([float(c) for c in closes], volumes=vols)
    st = TIMING_REGISTRY[sid]()
    acts = {st.evaluate(df.iloc[:i + 1], False).action for i in range(30, len(df))}
    assert acts - {"hold"}, f"{sid} 在 200 根随机游走上从未产生非 hold 信号：{acts}"
