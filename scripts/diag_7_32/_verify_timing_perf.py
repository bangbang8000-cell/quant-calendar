#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.32 证据脚本：择时绩效「自建预览 vs 共用引擎」对比（FR-8 验收用）

用法：
    cd quant-calendar-dev && .venv/Scripts/python.exe scripts/diag_7_32/_verify_timing_perf.py

产出（stdout）：
- 每个择时策略在同一标的、同一区间下的：信号数、自建预览口径收益、共用引擎口径收益
  （含成本/涨跌停/T+1 开盘）、买入持有基准、超额；
- 一张显式的口径差值表 —— 差值就是"零成本预览"的水分。

注意：本脚本只用真实前复权数据；真实数据不可用时**直接失败**，不降级模拟
（否则又变成"看起来很专业的假数"）。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'backend'))

import pandas as pd  # noqa: E402

SYMBOLS = ['600519.SH', '600036.SH']
WARMUP = 30


def _bars(symbol: str):
    from strategy_sdk.builtin._pattern_utils import panel_to_desc_df
    from strategy_sdk.data_portal import RealDataPortal
    fields = ['open', 'high', 'low', 'close', 'volume']
    panel = RealDataPortal().get_panel(fields, '2025-01-01', '2026-11-30', universe=[symbol])
    if panel is None or panel.empty:
        raise SystemExit(f'真实数据不可用: {symbol}')
    df = panel_to_desc_df(panel, symbol, fields)
    df['date'] = df['date'].astype(str).str[:10]
    return df.sort_values('date').reset_index(drop=True)


def _points(st, asc):
    from timing.signal_dict import signal_display  # noqa: F401
    pts = []
    for i in range(WARMUP, len(asc)):
        sig = st.evaluate(asc.iloc[:i + 1].copy(), use_prev_day_signal=False)
        if sig.action in ('buy', 'sell', 'add', 'reduce'):
            pts.append({'date': str(asc['date'].iloc[i]),
                        'exposure': float(sig.target_exposure),
                        'action': sig.action})
    return pts


def _legacy_perf(asc, points):
    """v7.31 的 _simple_performance 同构重实现（零成本、收盘平移），用于对比"""
    close = pd.to_numeric(asc['close'], errors='coerce').reset_index(drop=True)
    rets = close.pct_change().fillna(0.0).tolist()
    by_date = {p['date']: p['exposure'] for p in points}
    exposure, pending, equity = 1.0, None, 1.0
    for i, r in enumerate(rets):
        if pending is not None:
            exposure, pending = pending, None
        equity *= (1.0 + exposure * float(r))
        sig = by_date.get(str(asc['date'].iloc[i]))
        if sig is not None:
            pending = sig
    return round((equity - 1.0) * 100, 2)


def main():
    from timing.api_bridge import run_timing_backtest
    from timing.registry import TIMING_REGISTRY

    for symbol in SYMBOLS:
        asc = _bars(symbol)
        print(f'\n==== {symbol}  {len(asc)} 根  {asc["date"].iloc[0]} ~ {asc["date"].iloc[-1]} ====')
        header = ('策略'.ljust(14), '信号', '旧预览%', '新引擎%', '买持%', '超额pp', '成交', '覆盖')
        print('%-14s %5s %8s %8s %8s %8s %5s %6s' % header)
        for sid, st in TIMING_REGISTRY.items():
            try:
                pts = _points(st(), asc)
                old = _legacy_perf(asc, pts)
                perf = run_timing_backtest(asc, pts, sid, symbol=symbol)
                if not perf.get('available'):
                    print('%-14s %5d %8s %8s  —— %s' % (sid, len(pts), old, '不可用',
                                                        perf.get('note')))
                    continue
                print('%-14s %5d %8.2f %8.2f %8.2f %8.2f %5d %6.2f' % (
                    sid, len(pts), old, perf['total_return'] or 0.0,
                    perf['buy_hold_return'] or 0.0, perf['excess_return'] or 0.0,
                    perf['trade_count'], perf['constraint_coverage'] or 0.0))
            except Exception as e:  # noqa: BLE001
                print('%-14s  ERR %s' % (sid, e))


if __name__ == '__main__':
    main()
