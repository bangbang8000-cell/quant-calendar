#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""择时域核心契约 (v7.5 FR-7.5-1)

设计决策(PRD §8.2): 择时是 Overlay, 不是独立执行引擎, 不产持仓矩阵、不进日历。
TimingSignal 只输出 {action, strength, target_exposure, support/resistance},
经 overlay.apply_timing_overlay 注入 generate_signals 的目标仓位, 共用单一回测引擎,
避免 KHunter "回测与实盘双份逻辑" 反模式(L2)。

信号时点（v7.32 FR-4 口径统一，2026-12-08 大师确认）：
- **默认 `use_prev_day_signal=False`**：用**最后一根 K 线（T 日收盘）**判信号，
  由撮合层在 T+1 交易日 09:30 开盘价成交 —— 这就是真实可执行的时点，
  不存在"用未来数据"的问题，因为成交发生在下一根 K 线。
- `use_prev_day_signal=True` 仅保留给"今天能看到的最新一根 K 线是昨日"的场景
  （例如盘中实时页避免用当日未收盘数据）。

v7.32 前默认是 True，叠加"信号次日生效"后**实际滞后 2 个交易日**，与撮合层的
T+1 口径不一致；且它会让 `_signal_bar` 取 iloc[-2]，而策略内 `idx` 仍指向 iloc[-1]，
窗口把信号 bar 自己圈进去 → 海龟族突破条件在数学上永不成立（EVAL-7.32 §3.1）。

因此本模块新增 :func:`signal_pos` 作为**唯一**的信号 bar 位置来源：
策略只允许 `pos = signal_pos(d, use_prev)`，然后用 `iloc[pos-n:pos]` 取闭合窗口，
禁止再写 `idx = d.index[-1] if use_prev else len(d)-1`（`d` 已被 reset_index，
两种写法恒等，这正是历史 bug 的根源）。
"""
from dataclasses import dataclass, field
from typing import Dict, Optional

import pandas as pd

VALID_ACTIONS = ("buy", "sell", "add", "reduce", "hold")


@dataclass
class TimingSignal:
    action: str = "hold"              # buy/sell/add/reduce/hold
    strength: float = 0.0             # 信号强度 0-1
    target_exposure: float = 1.0      # 建议目标仓位系数 0-1
    support: float = 0.0
    resistance: float = 0.0
    add_count: int = 0
    indicators: Dict = field(default_factory=dict)
    message: str = ""

    def __post_init__(self):
        if self.action not in VALID_ACTIONS:
            raise ValueError(f"非法 action {self.action!r}, 允许 {VALID_ACTIONS}")
        self.strength = max(0.0, min(1.0, float(self.strength)))
        self.target_exposure = max(0.0, min(1.0, float(self.target_exposure)))


def signal_pos(df: pd.DataFrame, use_prev_day_signal: bool = False) -> int:
    """信号 bar 在 df 中的**整数位置**（iloc 口径），-1 表示空表。

    v7.32 FR-4: 这是全仓唯一的"信号用哪根 K 线"定义。此前各策略自己写
    ``idx = d.index[-1] if use_prev else len(d) - 1``，而 ``_ascending`` 已
    ``reset_index``，`d.index[-1]` 恒等于 `len(d)-1` —— 于是 use_prev=True 时
    信号价取自 ``iloc[-2]``，窗口却按 ``iloc[-1]`` 圈，off-by-one 由此而来。
    """
    if df is None or len(df) == 0:
        return -1
    n = len(df)
    if use_prev_day_signal and n >= 2:
        return n - 2
    return n - 1


def _signal_bar(df: pd.DataFrame, use_prev_day_signal: bool = False) -> pd.Series:
    """返回用于判信号的 K 线（默认 T 日收盘那根）。"""
    pos = signal_pos(df, use_prev_day_signal)
    if pos < 0:
        return pd.Series(dtype=float)
    return df.iloc[pos]


class TimingStrategy:
    """择时策略基类: 子类实现 evaluate(df, use_prev_day_signal) -> TimingSignal

    支持两种传参: 构造期默认值 TimingStrategy(oversold=25) 与调用期 params 覆盖。
    """
    id = ""
    name = ""
    version = "0.1.0"

    def __init__(self, **defaults):
        self.defaults = defaults

    def _params(self, params: Optional[Dict]) -> Dict:
        merged = dict(self.defaults)
        if params:
            merged.update(params)
        return merged

    def evaluate(self, df: pd.DataFrame, use_prev_day_signal: bool = False,
                 params: Optional[Dict] = None) -> TimingSignal:
        raise NotImplementedError

    @staticmethod
    def _ascending(df: pd.DataFrame) -> pd.DataFrame:
        """统一正序(最旧在前); 兼容 date 列或 DatetimeIndex"""
        d = df.copy()
        if "date" in d.columns:
            d["date"] = d["date"].astype(str).str.slice(0, 10)
            return d.sort_values("date").reset_index(drop=True)
        return d
