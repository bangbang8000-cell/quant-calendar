#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证(临时, 不入库): T-1 判信号 vs T 日收盘判信号, 对 8 个择时策略信号可达性的影响

结论(实测): 切到「T 日收盘判」后海龟族三个策略由 0 信号变为 97~156 个信号
(信号 bar 与窗口右界重合, off-by-one 消失); 布林带/RSI 不受影响;
支撑位只从 0 次卖出变 1~3 次 -> 它的病不只是 off-by-one, 需单独重做。

对应报告: docs/EVAL-7.32-8择时策略-现状与改进报告.md §9.3
"""
import sys

sys.path.insert(0, 'backend')

from strategy_sdk.builtin._pattern_utils import panel_to_desc_df
from strategy_sdk.data_portal import RealDataPortal
from timing.registry import get_timing

FIELDS = ['open', 'high', 'low', 'close', 'volume']
SYMBOLS = ['600519.SH', '600036.SH']
START, END = '2025-01-01', '2026-11-30'
SIDS = ['turtle', 'low_turtle', 'turtle_plus', 'support', 'bollinger', 'rsi']


def count(d, sid, use_prev):
    st = get_timing(sid)
    acts = {}
    for i in range(30, len(d)):
        sig = st.evaluate(d.iloc[:i + 1].copy(), use_prev_day_signal=use_prev)
        if sig.action != 'hold':
            acts[sig.action] = acts.get(sig.action, 0) + 1
    return sum(acts.values()), acts


def main():
    panel = RealDataPortal().get_panel(FIELDS, START, END, universe=SYMBOLS)
    for sym in SYMBOLS:
        d = panel_to_desc_df(panel, sym, FIELDS)
        d['date'] = d['date'].astype(str).str.slice(0, 10)
        d = d.sort_values('date').reset_index(drop=True)
        print('==== %s (%d 根) ====' % (sym, len(d)))
        for sid in SIDS:
            n_prev, a_prev = count(d, sid, True)
            n_cur, a_cur = count(d, sid, False)
            print('  %-13s T-1判(现状) %4d %-22s | T收盘判(新口径) %4d %s'
                  % (sid, n_prev, a_prev, n_cur, a_cur))


if __name__ == '__main__':
    main()
