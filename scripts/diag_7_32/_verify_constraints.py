#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证(临时, 不入库): 涨跌停约束在生产路径是否生效 + constraint_coverage 是否谎报

结论(实测): panel_to_returns_and_prices 只产出 open/high/low/close,
涨跌停价算不出来 -> 一字涨停照买; constraint_coverage 因 constraint_source 缺失被漏计成 1.0。

对应报告: docs/EVAL-7.32-8择时策略-现状与改进报告.md §3.11 / §9
"""
import sys

sys.path.insert(0, 'backend')

import pandas as pd

from backtest_execution import (ExecutionConfig, panel_to_returns_and_prices,
                                run_execution)


def main():
    # 第 2 个交易日开盘即一字涨停(open=high=low=close=110, 前收 100)
    idx = pd.MultiIndex.from_product(
        [['20260105', '20260106', '20260107'], ['600519.SH']],
        names=['date', 'symbol'])
    panel = pd.DataFrame({
        'open': [100, 110, 121],
        'high': [101, 110, 121],
        'low': [99, 110, 121],
        'close': [100, 110, 121],
    }, index=idx)

    _, prices = panel_to_returns_and_prices(panel)
    fields = sorted(prices['600519.SH']['20260106'].keys())
    print('bar 字段        =', fields)
    print('缺 prev_close?  =', 'prev_close' not in fields)
    print('缺 limit_up?    =', 'limit_up' not in fields)

    res = run_execution({'20260105': {'600519.SH': 1.0}}, prices,
                        ExecutionConfig(initial_capital=1_000_000))
    buys = [t for t in res.trades if t['side'] == 'buy']
    print()
    print('一字涨停日的买入成交笔数 =', len(buys))
    print('首笔成交 =', buys[0] if buys else None)
    print('constraint_coverage      =', res.constraint_coverage)
    print('warnings                 =', res.warnings)
    print()
    print('判定: 买入未被拒 =', len(buys) > 0, '(期望 False)')
    print('判定: 覆盖率谎报 =', res.constraint_coverage >= 1.0, '(期望 False)')


if __name__ == '__main__':
    main()
