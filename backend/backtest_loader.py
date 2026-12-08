#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""回测取数与区间解析（loading 层）

v7.32-T1（M0 模块拆分）从 ``backtest.py`` 抽出两类"和行情/持仓打交道"的代码：

1. **区间解析**：把用户请求的起点/终点映射到实际交易日。v7.31 用 bisect 解决了
   "日期不存在 → 静默从最早日开始"的问题，这段逻辑含 3 个边界分支，独立出来
   才好单测（``tests/test_backtest_caliber_731.py`` 已直接 import 私有名）。
2. **持仓 → 信号权重**：把 ``data_parser`` 的每日持仓摊成等权目标仓位。

本模块不 import ``backtest``，避免与引擎成环。
"""
from typing import Dict, List, Optional, Set, Tuple
import logging

logger = logging.getLogger(__name__)


def _normalize_date(value) -> str:
    """统一为 YYYYMMDD 字符串。"""
    return str(value or '').replace('-', '').replace('/', '')[:8]


def _resolve_start_date(requested, all_dates):
    """v7.31 (FR-A7): 取 >= requested 的第一个交易日; 超出末端返回 None。

    用 bisect 而非 ``index()``, 避免"日期不存在 → 抛错被吞 → 静默从最早日开始"。
    """
    import bisect
    d = _normalize_date(requested)
    if not d or not all_dates:
        return None
    normed = [_normalize_date(x) for x in all_dates]
    i = bisect.bisect_left(normed, d)
    return all_dates[i] if i < len(normed) else None


def _resolve_end_date(requested, all_dates):
    """v7.31 (FR-A7): 取 <= requested 的最后一个交易日; 早于起点返回 None。"""
    import bisect
    d = _normalize_date(requested)
    if not d or not all_dates:
        return None
    normed = [_normalize_date(x) for x in all_dates]
    i = bisect.bisect_right(normed, d) - 1
    return all_dates[i] if i >= 0 else None


def build_signal_weights(parser, strategy_id: str,
                         backtest_dates: List[str]) -> Tuple[Dict[str, Dict[str, float]], Set[str]]:
    """把 ``parser`` 的每日持仓摊成等权目标仓位。

    Returns:
        (signal_weights, codes)
        - signal_weights: {YYYYMMDD: {code: weight}}，当日持仓等权（1/持仓数）
        - codes: 区间内出现过的全部标的（去重集合）

    语义与原 ``BacktestEngine.run_backtest`` 内联实现逐字一致：
    只取第一个匹配到 ``strategy_id`` 的策略行（``break``），当日无持仓则不写该日
    —— 缺日由撮合层的"未出现在目标仓位里"处理，不在这里补空。
    """
    signal_weights: Dict[str, Dict[str, float]] = {}
    codes: Set[str] = set()
    for date in backtest_dates:
        holdings = parser.get_holdings_by_date(date)
        today_stocks: List[str] = []
        for sid, data in (holdings or {}).items():
            if strategy_id in sid or sid in strategy_id:
                raw = data.get("stocks", [])
                today_stocks = [s.get("code") if isinstance(s, dict) else s
                                for s in raw]
                today_stocks = [c for c in today_stocks if c]
                break
        if today_stocks:
            weight = 1.0 / len(today_stocks)
            signal_weights[_normalize_date(date)] = {c: weight for c in today_stocks}
            codes.update(today_stocks)
    return signal_weights, codes


def next_trading_day(date: str, all_dates: List[str]) -> Optional[str]:
    """查找下一个交易日；找不到返回 None（不猜）。"""
    try:
        idx = all_dates.index(date)
        if idx + 1 < len(all_dates):
            return all_dates[idx + 1]
    except ValueError:
        logger.warning("next_trading_day: %s 不在交易日序列内", date)
    return None


def prev_trading_day(date: str, all_dates: List[str]) -> Optional[str]:
    """查找上一个交易日；找不到返回 None（不猜）。"""
    try:
        idx = all_dates.index(date)
        if idx > 0:
            return all_dates[idx - 1]
    except ValueError:
        logger.warning("prev_trading_day: %s 不在交易日序列内", date)
    return None
