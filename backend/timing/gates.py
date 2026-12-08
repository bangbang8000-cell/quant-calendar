#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""择时入场门槛（v7.33 FR-3）

## 为什么门槛要单独成模块

EVAL-7.33 实测：8 个策略的平均附加超额从 **−4.91pp 改善到 −0.49pp**，但改善
**全部来自"少做"**（海龟换手 74→19 笔），不是"看得更准"。也就是说这不是 alpha，
是手续费。既然如此，它就必须是**一个可关闭、可策略级配置的开关**，而不是散落在
8 个 ``evaluate`` 里的 8 份 ``if price > ma60`` —— 那种写法有两个已知后果：

1. 想关掉门槛（RSI 必须关，见下）时无处下刀；
2. 回测和页面各写一份，迟早不一致（v7.32 的 ``timing_exposure`` 就是这么丢的）。

## 为什么最终默认是关（结论被实测推翻过一次）

EVAL-7.33 第一版测出"加门槛把全策略平均超额从 −4.91pp 拉到 −0.49pp"，看起来是
本版最值钱的一条。但那个实验跑在一个**有缺陷的引擎**上：``sell`` 只在当天有效，
第二天自动回满仓（见 ``overlay.build_exposure_series`` 的注释）。在这种口径下，
"禁止买入"等价于"当天空仓"，凭空多出一堆躲跌收益。

修好暴露保持后重测，门槛的正收益**全部集中在样本内，样本外一律变差**（见
``TREND_GATE_FALLBACK`` 的表）。所以：

- **默认关闭**（``TREND_GATE_FALLBACK = False``）；
- 保留开关，**策略级可配**（RSI 这类逆势策略本来就该关，趋势类可试）；
- 页面上必须能看见当前是开是关（``/api/timing/strategies`` 下发 ``trend_gate``）。

## 口径

- 只拦 ``buy`` / ``add``（0→1 的入场），**不动已持仓**（不强制平仓）。
  EVAL-7.33 §1.1 记录过一次错误实现：把"禁止开仓"写成"当日暴露置 0"，撮合层
  当卖出处理，换手 30→72 笔，测出来的是自造抖动。
- 被拦下的信号降级为 ``hold``，并在 ``message`` / ``indicators`` 里留下痕迹，
  页面不会看到"无缘无故没信号"。
"""
from dataclasses import replace
from typing import Dict, Optional

import pandas as pd

from timing.base import TimingSignal, TimingStrategy

#: 策略级默认值。**默认全关**——这是被实测改判的结果，不是保守。
TREND_GATE_DEFAULTS: Dict[str, bool] = {}

#: 未列出的策略默认**不启用**。
#:
#: v7.33 一开始按 EVAL-7.33（旧版）的结论把默认设成开，理由是"6/8 策略靠门槛
#: 减亏 4.4pp"。修掉暴露保持缺陷后重测（12 标的 × 样本内外配对）：
#:
#: | 策略 | 全样本 | 样本内 | 样本外 |
#: |---|---|---|---|
#: | 布林带 | +2.06 | +4.33 | **−4.12** |
#: | RSI | +2.77 | +4.93 | **−1.05** |
#: | 支撑位 | +4.08 | +6.01 | **−5.31** |
#: | 海龟族 | −2.16 | +0.53 | **−2.51** |
#:
#: 全样本的正收益**全部来自样本内**，样本外无一例外变差。也就是说那个 4.4pp
#: 是"在调参区间里挑出来的"，不是可交易的 edge。因此默认关闭，保留开关，
#: 让需要的人自己开、自己承担。
TREND_GATE_FALLBACK = False

DEFAULT_MA_PERIOD = 60
GATE_BLOCK_MSG = "趋势门槛：价格在 MA{period} 下方，不开新仓"


def trend_gate_enabled(sid: str, params: Optional[Dict] = None) -> bool:
    """该策略本次是否启用入场门槛。

    优先级：调用期 ``params['trend_gate']`` > 策略默认表 > 全局默认。
    ``params`` 显式传 ``False`` 必须能关掉——否则前端开关就是装饰。
    """
    if params and "trend_gate" in params and params["trend_gate"] is not None:
        return bool(params["trend_gate"])
    return bool(TREND_GATE_DEFAULTS.get(str(sid), TREND_GATE_FALLBACK))


def _ma(d: pd.DataFrame, pos: int, period: int) -> float:
    lo = max(0, pos - period + 1)
    seg = d["close"].iloc[lo:pos + 1]
    if len(seg) < period:
        return float("nan")
    return float(seg.mean())


def apply_trend_gate(sig: TimingSignal, d: pd.DataFrame, pos: int,
                     sid: str, params: Optional[Dict] = None) -> TimingSignal:
    """把「MA60 下方的买入」降级为 hold。``d`` 必须是**正序**且已 reset_index。

    只作用于 buy/add；sell/reduce/hold 原样返回。
    """
    if sig is None or sig.action not in ("buy", "add"):
        return sig
    if not trend_gate_enabled(sid, params):
        return sig
    period = int((params or {}).get("trend_ma", DEFAULT_MA_PERIOD) or DEFAULT_MA_PERIOD)
    ma = _ma(d, pos, period)
    if ma != ma or ma <= 0:        # 样本不足：不拦（拦了等于让策略在起步期失明）
        return sig
    price = float(d["close"].iloc[pos])
    if price >= ma:
        return sig
    ind = dict(sig.indicators or {})
    ind.update({"gated": True, "ma": round(ma, 4), "price": round(price, 4),
                "blocked_action": sig.action})
    return replace(sig, action="hold", strength=0.0, target_exposure=1.0,
                   indicators=ind, message=GATE_BLOCK_MSG.format(period=period))


def evaluate(st: TimingStrategy, sid: str, d: pd.DataFrame,
             use_prev_day_signal: bool = False,
             params: Optional[Dict] = None) -> TimingSignal:
    """**生产唯一入口**：策略评估 + 门槛后处理。

    ``d`` 必须是正序（最旧在前）的 DataFrame——调用方手里都已经有了
    （``timing_api._ascending`` / 实验台 ``load_bars``），所以这里不再 copy，
    避免在逐日循环里多付一次 DataFrame 复制（单标的 250 根就是 250 次）。

    历史写法是各 API 直接 ``st.evaluate(...)``：门槛无从接入，只能各写一份。
    """
    from timing.base import signal_pos
    sig = st.evaluate(d, use_prev_day_signal=use_prev_day_signal, params=params)
    pos = signal_pos(d, use_prev_day_signal)
    if pos < 0:
        return sig
    return apply_trend_gate(sig, d, pos, sid, params)


def gate_spec(sid: str) -> Dict:
    """给前端/文档用的门槛说明（页面要能解释"为什么这个策略能关"）。"""
    return {
        "sid": sid,
        "enabled_by_default": bool(TREND_GATE_DEFAULTS.get(str(sid), TREND_GATE_FALLBACK)),
        "ma_period": DEFAULT_MA_PERIOD,
        "blocks": ["buy", "add"],
        "note": ("RSI 的 alpha 来自逆势抄底，加门槛实测会削掉（+4.26pp → +1.65pp），"
                 "故默认关闭" if str(sid) == "rsi" else "默认开启：实测靠减少无效入场降低换手"),
    }
