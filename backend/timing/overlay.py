#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""择时 Overlay (v7.5 FR-7.5-1/2)

择时输出仓位系数(0~1)注入持仓矩阵, 共用单一回测引擎, 不新增执行引擎。
- buy/add → 1.0 (放行满仓)
- reduce → 0.5 (半仓)
- sell → 0.0 (空仓)
- hold → 1.0 (无信号不改原决策)
"""
import pandas as pd

from timing.base import TimingSignal

_EXPOSURE = {"buy": 1.0, "add": 1.0, "reduce": 0.5, "sell": 0.0, "hold": 1.0}


def action_to_exposure(action: str, strength: float = 0.0) -> float:
    base = _EXPOSURE.get(action, 1.0)
    # reduce 可按强度进一步下调(0.5→0.25), 其余保持档位
    if action == "reduce":
        return round(base * (1.0 - 0.5 * min(max(strength, 0.0), 1.0)), 4)
    return base


def signal_to_exposure(sig: TimingSignal) -> float:
    """优先用策略声明的 target_exposure, 否则按 action 映射"""
    if sig is None:
        return 1.0
    if sig.action == "hold":
        return 1.0
    return sig.target_exposure if sig.target_exposure is not None else action_to_exposure(sig.action, sig.strength)


def apply_timing_overlay(holdings: pd.DataFrame, exposure: float) -> pd.DataFrame:
    """把仓位系数乘到持仓矩阵的权重上(值>0的cell缩放; 二值化前保留比例供PTrade导出)"""
    if holdings is None or holdings.empty:
        return holdings
    out = holdings.copy()
    return out * float(exposure)


def _norm(d) -> str:
    return str(d).replace('-', '').replace('/', '')[:8]


def build_exposure_series(points, dates, default=1.0, shift=1):
    """买卖点序列 → 逐日仓位系数，**动作一直保持到下一个动作**。

    v7.33 修复：原实现只在"有买卖点的那一天"赋值，其余日期留在 ``default``（满仓）。
    于是 ``sell`` 只在当天有效，第二天自动满仓 —— 那不是"择时"，是"当天躲一下"。
    实测症状：顺势宝改成金叉事件买入后，回测结果与状态口径**一个数字都不差**，
    因为买入点对仓位毫无影响（本来就是满仓）。

    正确语义（与 Overlay 的 ``hold = 不改原决策`` 一致）= 保持上一个动作：
    卖出后一直是 0，直到出现买入点。

    Args:
        shift: 位移天数。``1`` = 信号次日生效（旧口径，配合收盘价近似回测）；
            ``0`` = 不位移，交给撮合层的 T+1 执行（``api_bridge`` 用这个，
            否则会滞后两次）。
    """
    by_date = {}
    for p in points or []:
        d = _norm(p.get("date"))
        if not d:
            continue
        try:
            by_date[d] = max(0.0, min(1.0, float(p.get("exposure", default))))
        except (TypeError, ValueError):
            continue
    idx = [_norm(d) for d in dates]
    out, cur = [], float(default)
    for d in idx:
        if d in by_date:
            cur = by_date[d]
        out.append(cur)          # ← 没有新动作就保持上一个动作，这是关键
    series = pd.Series(out, index=idx, dtype=float)
    if shift:
        series = series.shift(int(shift))
        series.iloc[:int(shift)] = float(default)
    return series


def apply_exposure_series(holdings, exposure):
    """按日期对齐把仓位系数乘到持仓矩阵 (兼容 YYYY-MM-DD / YYYYMMDD)"""
    if holdings is None or holdings.empty:
        return holdings
    out = holdings.copy()
    lookup = {str(d).replace("-", "")[:8]: float(v) for d, v in exposure.items()}
    for d in out.index:
        key = str(d).replace("-", "")[:8]
        if key in lookup:
            out.loc[d] = out.loc[d] * lookup[key]
    return out
