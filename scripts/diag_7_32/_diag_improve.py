#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.32 策略改进评估实验台（多标的 × 样本内外 × 结构变体）

目的：回答"策略代码/关键参数能否改进、能否提升回测收益"，并用**可复现数据**
而不是"我调了一下感觉更好"来回答。

设计原则（防自欺）：
1. **多标的**：单只票的结论会被个股行情主导（评估报告已证明 8 只 vs 24 只样本结论会翻）；
2. **样本内外分开报**：前半段调、后半段验，只在 IS 好 OOS 崩的改进一律判"不可用"；
3. **只做"结构变体"，不做单点最优参数**：变体必须能用一句话说清机制
   （冷却期 / 趋势过滤 / 最小持有），才有可能是真效应；
4. **超额 vs 买入持有**：牛市里所有多头策略都赚，"赚了"不等于"有 alpha"。

变体（都由同一份信号点后处理得到，**不改策略代码**，避免"改了所以好了"）：
- ``base``           现状
- ``cd5``            动作冷却 5 个交易日（抑制来回打脸 / 砍换手成本）
- ``trend``          价格在 MA60 下方时禁止开仓（只做顺势）
- ``cd5_trend``      两者叠加
- ``cd10_trend``     冷却加到 10 天

用法：
    cd quant-calendar-dev && .venv/Scripts/python.exe scripts/diag_7_32/_diag_improve.py
产出：
    scripts/diag_7_32/_diag_improve.csv（逐标的逐变体明细）
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'backend'))

import pandas as pd  # noqa: E402

SYMBOLS = [
    '600519.SH', '600036.SH', '601318.SH', '600030.SH',
    '000001.SZ', '000651.SZ', '600276.SH', '601888.SH',
    '600000.SH', '002415.SZ', '600887.SH', '601166.SH',
]
START, END = '2025-01-01', '2026-11-30'
WARMUP = 30
COST_RATE = 0.00272          # CostProfile(standard) 往返成本
OOS_SPLIT = 0.70             # 前 70% 交易日为样本内


# ─── 取数 ────────────────────────────────────────────────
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
    for c in ('open', 'high', 'low', 'close', 'volume'):
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df = df.dropna(subset=['close']).reset_index(drop=True)
    return df if len(df) > 60 else None


# ─── 信号点 ──────────────────────────────────────────────
def build_points(st, asc):
    pts = []
    for i in range(WARMUP, len(asc)):
        sig = st.evaluate(asc.iloc[:i + 1].copy(), use_prev_day_signal=False)
        if sig.action in ('buy', 'sell', 'add', 'reduce'):
            pts.append({'date': str(asc['date'].iloc[i]),
                        'exposure': float(sig.target_exposure),
                        'action': sig.action})
    return pts


# ─── 变体：后处理 ────────────────────────────────────────
def v_cooldown(points, asc, n=5):
    """任意两次动作之间至少隔 n 个交易日（抑制来回打脸）"""
    if n <= 0:
        return list(points)
    dates = list(asc['date'].astype(str))
    pos = {d: i for i, d in enumerate(dates)}
    out, last = [], -10 ** 9
    for p in points:
        i = pos.get(p['date'])
        if i is None or i - last < n:
            continue
        out.append(p)
        last = i
    return out


def v_trend(points, asc, ma=60):
    """价格在 MA{ma} 下方时禁止开仓（buy/add 转 hold，即暴露 0）"""
    close = asc['close'].astype(float)
    ma_s = close.rolling(ma).mean()
    ok = {str(d): (float(c) > float(m)) if pd.notna(m) else False
          for d, c, m in zip(asc['date'].astype(str), close, ma_s)}
    out = []
    for p in points:
        q = dict(p)
        if q['action'] in ('buy', 'add') and not ok.get(q['date'], False):
            q['exposure'] = 0.0
            q['blocked'] = True
        out.append(q)
    return out


# ─── 回测 ────────────────────────────────────────────────
def run_variant(asc, points, symbol):
    from timing.api_bridge import run_timing_backtest
    perf = run_timing_backtest(asc, points, 'x', symbol=symbol)
    if not perf.get('available'):
        return None
    turnovers = None
    trades = perf.get('trade_count') or 0
    return {
        'ret': perf['total_return'],
        'bh': perf['buy_hold_return'],
        'excess': perf['excess_return'],
        'trades': trades,
        'cost_pp': round(trades * COST_RATE / 2 * 100, 2),   # 每次成交近似半程换手
    }


def split_excess(asc, points, symbol, split_idx):
    """样本内 / 样本外 各自的超额（用同一套参数，只换区间）"""
    from timing.api_bridge import run_timing_backtest
    d = list(asc['date'].astype(str))
    cut = d[min(split_idx, len(d) - 1)]
    sub_in = asc[asc['date'].astype(str) <= cut].reset_index(drop=True)
    sub_out = asc[asc['date'].astype(str) > cut].reset_index(drop=True)
    res = []
    for sub in (sub_in, sub_out):
        if len(sub) < 60:
            res.append(None)
            continue
        pts = [p for p in points if str(p['date']) in set(sub['date'].astype(str))]
        perf = run_timing_backtest(sub, pts, 'x', symbol=symbol)
        res.append(perf.get('excess_return') if perf.get('available') else None)
    return res


VARIANTS = ['base', 'cd5', 'trend', 'cd5_trend', 'cd10_trend']


def make_points(variant, points, asc):
    if variant == 'base':
        return list(points)
    if variant == 'cd5':
        return v_cooldown(points, asc, 5)
    if variant == 'trend':
        return v_trend(points, asc, 60)
    if variant == 'cd5_trend':
        return v_trend(v_cooldown(points, asc, 5), asc, 60)
    if variant == 'cd10_trend':
        return v_trend(v_cooldown(points, asc, 10), asc, 60)
    raise ValueError(variant)


def main():
    from timing.registry import TIMING_REGISTRY

    rows = []
    for symbol in SYMBOLS:
        asc = load_bars(symbol)
        if asc is None:
            print(f'[skip] {symbol} 无数据', flush=True)
            continue
        split_idx = int(len(asc) * OOS_SPLIT)
        print(f'[data] {symbol} {len(asc)} 根 {asc["date"].iloc[0]}~{asc["date"].iloc[-1]}', flush=True)
        for sid, st in TIMING_REGISTRY.items():
            try:
                base_pts = build_points(st(), asc)
            except Exception as e:  # noqa: BLE001
                print(f'  [err] {sid} {symbol}: {e}', flush=True)
                continue
            for v in VARIANTS:
                pts = make_points(v, base_pts, asc)
                r = run_variant(asc, pts, symbol)
                if not r:
                    continue
                is_e, oos_e = split_excess(asc, pts, symbol, split_idx)
                rows.append({'symbol': symbol, 'sid': sid, 'variant': v,
                             'signals': len(pts), **r,
                             'excess_is': is_e, 'excess_oos': oos_e})
            print(f'  [ok] {sid} 信号 {len(base_pts)}', flush=True)

    df = pd.DataFrame(rows)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_diag_improve.csv')
    df.to_csv(out, index=False, encoding='utf-8-sig')

    print('\n==== 汇总：按策略 × 变体（12 标的等权）====')
    g = df.groupby(['sid', 'variant']).agg(
        n=('ret', 'size'),
        ret=('ret', 'mean'),
        bh=('bh', 'mean'),
        excess=('excess', 'mean'),
        win=('excess', lambda s: round(float((s > 0).mean()), 2)),
        trades=('trades', 'mean'),
        is_ex=('excess_is', 'mean'),
        oos_ex=('excess_oos', 'mean'),
    ).round(2)
    print(g.to_string())
    print(f'\n明细已写入 {out}')


if __name__ == '__main__':
    main()
