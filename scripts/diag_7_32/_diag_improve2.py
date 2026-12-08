#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.32 策略改进实验台 · 第二组：风控 / 入场门槛变体（状态机口径，修正版）

## 为什么有第二组

第一组（``_diag_improve.py``）测「趋势过滤」时犯了一个实现错误：把"价格在 MA60
下方禁止**开仓**"写成了"把当天的暴露置 0"，而撮合层把目标 0 当成卖出 → 已经持仓
的仓位被强平，第二天信号回到 hold 又买回来 —— **换手从 30 笔涨到 72 笔**，
测出来的不是趋势过滤，是自造的抖动。本文件用状态机口径重做：

- ``gate``      价格在 MA60 下方时**只禁止 0→1 的入场**，已持仓不动（干净的趋势门槛）
- ``stop``      ATR 移动止损（回撤 3×ATR 离场）+ 硬止损 8%（策略本身没有止损）
- ``gate_stop`` 两者叠加
- ``volsize``   按 20 日波动率缩放仓位（目标年化 20%），不改时点

## 口径

- base 暴露序列 = 策略信号点 → 逐日（信号当日收盘生效，位移由引擎 T+1 完成）
- 所有变体都是**在 base 暴露序列上做状态机变换**，不改策略代码，避免"改了所以好了"
"""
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
WARMUP = 30
OOS_SPLIT = 0.70
VARIANTS = ['base', 'gate', 'stop', 'gate_stop', 'volsize']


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
    if len(df) <= 60:
        return None
    h, l, c = df['high'], df['low'], df['close']
    tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()],
                   axis=1).max(axis=1)
    df['atr'] = tr.rolling(14).mean()
    df['vol20'] = c.pct_change().rolling(20).std() * np.sqrt(252)
    df['ma60'] = c.rolling(60).mean()
    return df


def build_points(st, asc):
    pts = []
    for i in range(WARMUP, len(asc)):
        sig = st.evaluate(asc.iloc[:i + 1].copy(), use_prev_day_signal=False)
        if sig.action in ('buy', 'sell', 'add', 'reduce'):
            pts.append({'date': str(asc['date'].iloc[i]),
                        'exposure': float(sig.target_exposure)})
    return pts


def to_daily(points, asc):
    by = {p['date']: p['exposure'] for p in points}
    out, cur = [], 1.0
    for d in asc['date'].astype(str):
        if d in by:
            cur = by[d]
        out.append(cur)
    return out


def daily_to_points(dates, series):
    pts, prev = [], None
    for d, e in zip(dates, series):
        if prev is None or abs(e - float(prev)) > 1e-9:
            pts.append({'date': d, 'exposure': float(e)})
            prev = e
    return pts


def apply_gate(series, asc):
    """MA60 下方只禁止入场（0→1），已持仓不强制平仓"""
    out, in_pos = [], False
    for e, c, m in zip(series, asc['close'], asc['ma60']):
        up = pd.notna(m) and float(c) > float(m)
        if e >= 1.0 and not in_pos and not up:
            out.append(0.0)
            continue
        out.append(e)
        in_pos = e >= 1.0
    return out


def apply_stop(series, asc, k_atr=3.0, hard=0.08):
    """ATR 移动止损 + 硬止损（带"再入场锁"）。

    关键：止损出场后**不允许次日自动买回** —— 必须等策略信号先回到空仓
    （0），再次出现 0→1 才允许入场。否则止损只是"卖一天再买回"，既没降风险
    又白付一次往返成本（第一版就是这么写的，gate_stop 与 gate 结果完全一样，
    即"止损从未真正生效"）。触发当日仍记为持仓（收盘判、次日开盘卖）。
    """
    close = asc['close'].astype(float).tolist()
    atr = asc['atr'].tolist()
    out, in_pos, peak, entry, locked = [], False, 0.0, 0.0, False
    for i, e in enumerate(series):
        px, a = close[i], atr[i]
        if e <= 0.0:
            # 策略自己要求空仓 → 解锁，允许下一次重新入场
            locked = False
            in_pos = False
            out.append(0.0)
            continue
        if not in_pos and not locked:
            in_pos, entry, peak = True, px, px
        elif in_pos:
            peak = max(peak, px)
            trail = peak - (k_atr * a if a == a and a > 0 else peak * 0.05)
            floor = entry * (1 - hard)
            if px < max(floor, trail):
                out.append(1.0)          # 当日仍持有，次日开盘卖
                in_pos, locked = False, True
                continue
        out.append(1.0 if in_pos else 0.0)
    return out


def apply_volsize(series, asc, target=0.20, cap=1.0, step=0.25, deadband=0.24):
    """波动率目标化仓位：**量化到 step 档 + 死区**，否则每天微调仓位会制造
    大量再平衡成交（第一版 176 笔成交，成本反而更高）。"""
    out, cur = [], None
    for i, e in enumerate(series):
        if e <= 0.0:
            out.append(0.0)
            cur = None
            continue
        v = asc['vol20'].iloc[i]
        if pd.isna(v) or float(v) <= 0 or cur is None:
            want = e
        else:
            raw = min(cap, target / float(v))
            want = max(step, round(raw / step) * step)
            if cur is not None and abs(want - cur) < deadband:
                want = cur
        out.append(want)
        cur = want
    return out


def make(variant, points, asc):
    dates = asc['date'].astype(str).tolist()
    base = to_daily(points, asc)
    if variant == 'base':
        return points
    if variant == 'gate':
        s = apply_gate(base, asc)
    elif variant == 'stop':
        s = apply_stop(base, asc)
    elif variant == 'gate_stop':
        s = apply_stop(apply_gate(base, asc), asc)
    elif variant == 'volsize':
        s = apply_volsize(base, asc)
    else:
        raise ValueError(variant)
    return daily_to_points(dates, s)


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
    res = []
    for sub in (asc[asc['date'].astype(str) <= cut].reset_index(drop=True),
                asc[asc['date'].astype(str) > cut].reset_index(drop=True)):
        if len(sub) < 60:
            res.append(None)
            continue
        ds = set(sub['date'].astype(str))
        pts = [p for p in points if p['date'] in ds]
        perf = run_timing_backtest(sub, pts, 'x', symbol=symbol)
        res.append(perf.get('excess_return') if perf.get('available') else None)
    return res


def main():
    from timing.registry import TIMING_REGISTRY
    rows = []
    for symbol in SYMBOLS:
        asc = load_bars(symbol)
        if asc is None:
            print(f'[skip] {symbol}', flush=True)
            continue
        cut = str(asc['date'].astype(str).iloc[int(len(asc) * OOS_SPLIT)])
        print(f'[data] {symbol} {len(asc)} 根', flush=True)
        for sid, st in TIMING_REGISTRY.items():
            try:
                pts = build_points(st(), asc)
            except Exception as e:  # noqa: BLE001
                print(f'  [err] {sid}: {e}', flush=True)
                continue
            for v in VARIANTS:
                pp = make(v, pts, asc)
                r = run(asc, pp, symbol)
                if not r:
                    continue
                is_e, oos_e = split_excess(asc, pp, symbol, cut)
                rows.append({'symbol': symbol, 'sid': sid, 'variant': v,
                             'signals': len(pp), **r,
                             'excess_is': is_e, 'excess_oos': oos_e})
            print(f'  [ok] {sid}', flush=True)

    df = pd.DataFrame(rows)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_diag_improve2.csv')
    df.to_csv(out, index=False, encoding='utf-8-sig')
    g = df.groupby(['sid', 'variant']).agg(
        n=('ret', 'size'), ret=('ret', 'mean'), excess=('excess', 'mean'),
        win=('excess', lambda x: round(float((x > 0).mean()), 2)),
        trades=('trades', 'mean'), mdd=('mdd', 'mean'),
        is_ex=('excess_is', 'mean'), oos_ex=('excess_oos', 'mean')).round(2)
    print('\n==== 汇总：策略 × 风控变体（12 标的等权）====')
    print(f'B&H 均值 = {df.bh.mean():.2f}%')
    print(g.to_string())
    print('\n==== 变体平均超额 ====')
    print(g.groupby('variant')['excess'].mean().round(2).sort_values(ascending=False).to_string())
    print(f'\n明细已写入 {out}')


if __name__ == '__main__':
    main()
