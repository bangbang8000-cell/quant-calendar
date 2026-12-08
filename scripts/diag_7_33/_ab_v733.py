#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.33 策略改进 A/B 实验台（改前 vs 改后，同一样本同引擎）

## 怎么保证"不是自欺"

1. **同一批标的、同一区间、同一引擎**（``timing.api_bridge`` → ``backtest_holdings``
   → T+1 开盘价 + 五项成本 + 涨跌停），只有"策略参数/逻辑"一个变量在动。
2. **样本内/样本外分开看**。EVAL-7.33 已经证明：只看全区间，任何改动都容易"变好"。
   全区间数字只用于说明机制，结论必须看样本外。
3. **门槛关掉**（``trend_gate=False``）。门槛是 FR-3 的独立变量，混在一起就分不清
   "是策略改好了还是少做了"。门槛的效果由 ``gate`` 变体单独测。
4. **记录成交笔数**。EVAL-7.33 §2.3 的核心发现是"亏损里大半是手续费"，
   所以笔数必须和净超额一起看：笔数降了但净超额没动 = 只是少付手续费，不是 alpha。

## 变体

| 变体 | 含义 |
|---|---|
| ``old`` | 改动前的逻辑（海龟 n_exit=5 通道离场 / 顺势宝状态买入 / 支撑位无冷静期） |
| ``new`` | 本次改动后的默认（海龟吊灯 2.5ATR+n_exit=2×n_in / 金叉事件 / 冷静期 10 日） |
| ``new_ch`` | 海龟改用宽通道（n_exit=20、纯通道离场），用来分辨"是 ATR 还是通道宽度在起作用" |
| ``new_both`` | 海龟吊灯与通道取较宽者（两者都破才走） |
| ``new_gate`` | new + MA60 入场门槛（FR-3） |

跑法：``.venv/Scripts/python.exe scripts/diag_7_33/_ab_v733.py``
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'backend'))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SYMBOLS = [
    '600519.SH', '600036.SH', '601318.SH', '600030.SH',
    '000001.SZ', '000651.SZ', '600276.SH', '601888.SH',
    '600000.SH', '002415.SZ', '600887.SH', '601166.SH',
]
START, END = '2025-01-01', '2026-11-30'
WARMUP = 60          # 与生产 warmup 一致（MA60 门槛需要 60 根）
OOS_SPLIT = 0.70

#: 改动前的参数（等价于旧逻辑）
OLD_PARAMS = {
    'turtle': {'n_exit': 5, 'exit_mode': 'channel'},
    'low_turtle': {'n_exit': 6, 'exit_mode': 'channel'},
    'turtle_plus': {'n_exit': 5, 'exit_mode': 'channel'},
    'macd_bollinger': {'entry_mode': 'state'},
    'support': {'cooldown': 0},
}

VARIANTS = {
    'old':      {'__old__': True},
    'old_gate': {'__old__': True, '__gate__': True},
    'new':      {},
    'new_ch':   {'turtle': {'n_exit': 20, 'exit_mode': 'channel'},
                 'turtle_plus': {'n_exit': 20, 'exit_mode': 'channel'}},
    'new_both': {'turtle': {'exit_mode': 'both'},
                 'turtle_plus': {'exit_mode': 'both'}},
    'new_gate': {'__gate__': True},
}

ORDER = ['old', 'old_gate', 'new', 'new_ch', 'new_both', 'new_gate']


def load_bars(symbol):
    from strategy_sdk.builtin._pattern_utils import panel_to_desc_df
    from strategy_sdk.data_portal import RealDataPortal
    fields = ['open', 'high', 'low', 'close', 'volume']
    try:
        panel = RealDataPortal().get_panel(fields, START, END, universe=[symbol])
    except Exception:
        return None
    if panel is None or panel.empty:
        return None
    df = panel_to_desc_df(panel, symbol, fields)
    df['date'] = df['date'].astype(str).str[:10]
    df = df.sort_values('date').reset_index(drop=True)
    for c in fields:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df = df.dropna(subset=['close']).reset_index(drop=True)
    if len(df) <= WARMUP + 60:
        return None
    return df


def variant_params(sid, variant):
    """返回 (策略 params, 是否启用门槛)

    注意：**不要**对 ``VARIANTS`` 里的 dict 做 pop/del 之类的"顺手清理"——
    这个函数会被调 8×5 次，第一次 pop 掉之后其余四次就拿不到门槛开关了。
    """
    v = VARIANTS[variant]
    gate = bool(v.get('__gate__', False))
    if v.get('__old__'):
        p = dict(OLD_PARAMS.get(sid, {}))
    else:
        p = dict(v.get(sid, {}))
    # **必须显式写 trend_gate**：漏写会落到策略默认值（多数为 True），
    # 于是"旧逻辑"其实是"旧逻辑+门槛"，和"新逻辑"比的就不是一个变量了。
    # 第一版就是这么错的：old 与 new_gate 的信号数完全一致。
    p['trend_gate'] = gate
    return p, gate


def build_points(sid, asc, params):
    """逐日切片评估（与生产同口径：第 i 日只看 [:i+1]）"""
    from timing import gates
    from timing.registry import get_timing
    st = get_timing(sid)
    pts = []
    for i in range(WARMUP, len(asc)):
        sig = gates.evaluate(st, sid, asc.iloc[:i + 1],
                             use_prev_day_signal=False, params=params)
        if sig.action in ('buy', 'sell', 'add', 'reduce'):
            pts.append({'date': str(asc['date'].iloc[i]),
                        'exposure': float(sig.target_exposure)})
    return pts


def run(asc, points, symbol):
    from timing.api_bridge import run_timing_backtest
    perf = run_timing_backtest(asc, points, 'x', symbol=symbol)
    if not perf.get('available'):
        return None
    return {'ret': perf['total_return'], 'bh': perf['buy_hold_return'],
            'excess': perf['excess_return'], 'trades': perf['trade_count'],
            'mdd': perf['max_drawdown']}


def split_excess(asc, points, symbol, cut):
    from timing.api_bridge import run_timing_backtest
    out = []
    for sub in (asc[asc['date'].astype(str) <= cut].reset_index(drop=True),
                asc[asc['date'].astype(str) > cut].reset_index(drop=True)):
        if len(sub) < 60:
            out.append(None)
            continue
        ds = set(sub['date'].astype(str))
        perf = run_timing_backtest(sub, [p for p in points if p['date'] in ds],
                                   'x', symbol=symbol)
        out.append(perf.get('excess_return') if perf.get('available') else None)
    return out


def main():
    from timing.registry import TIMING_REGISTRY
    cache = {}
    rows = []
    for symbol in SYMBOLS:
        asc = load_bars(symbol)
        if asc is None:
            print(f'[skip] {symbol}', flush=True)
            continue
        cut = str(asc['date'].astype(str).iloc[int(len(asc) * OOS_SPLIT)])
        print(f'[data] {symbol} {len(asc)} 根  cut={cut}', flush=True)
        for sid in TIMING_REGISTRY:
            for variant in VARIANTS:
                params, gate_on = variant_params(sid, variant)
                key = (symbol, sid, json.dumps(params, sort_keys=True))
                if key not in cache:
                    try:
                        cache[key] = build_points(sid, asc, params)
                    except Exception as e:  # noqa: BLE001
                        print(f'  [err] {sid}/{variant}: {e}', flush=True)
                        cache[key] = None
                pts = cache[key]
                if pts is None:
                    continue
                r = run(asc, pts, symbol)
                if not r:
                    continue
                is_e, oos_e = split_excess(asc, pts, symbol, cut)
                rows.append({'symbol': symbol, 'sid': sid, 'variant': variant,
                             'gate': gate_on, 'signals': len(pts), **r,
                             'excess_is': is_e, 'excess_oos': oos_e})
            print(f'  [ok] {sid}', flush=True)

    df = pd.DataFrame(rows)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_ab_v733.csv')
    df.to_csv(out, index=False, encoding='utf-8-sig')

    g = df.groupby(['sid', 'variant']).agg(
        n=('ret', 'size'), ret=('ret', 'mean'), excess=('excess', 'mean'),
        win=('excess', lambda x: round(float((x > 0).mean()), 2)),
        trades=('trades', 'mean'), mdd=('mdd', 'mean'),
        is_ex=('excess_is', 'mean'), oos_ex=('excess_oos', 'mean')).round(2)
    order = ORDER
    print(f'\nB&H 均值 = {df.bh.mean():.2f}%')
    for sid in ['turtle', 'low_turtle', 'turtle_plus', 'macd_bollinger', 'support']:
        if sid in g.index.get_level_values(0):
            print(f'\n== {sid}')
            print(g.loc[sid].reindex(ORDER).dropna(how='all').to_string())
    print('\n==== 变体在全策略上的均值（12 标的 × 8 策略等权）====')
    print(g.groupby('variant').agg(excess=('excess', 'mean'),
                                   is_ex=('is_ex', 'mean'),
                                   oos_ex=('oos_ex', 'mean'),
                                   trades=('trades', 'mean')).round(2)
          .reindex(ORDER).to_string())
    print(f'\n明细已写入 {out}')


if __name__ == '__main__':
    main()
