#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断脚本(临时, 不入库): 8 个择时策略在真实数据上的信号密度 / 仓位分布 / 预览口径 vs 成本口径差异"""
import sys, json, math
sys.path.insert(0, 'backend')

import pandas as pd
from strategy_sdk.data_portal import RealDataPortal
from strategy_sdk.builtin._pattern_utils import panel_to_desc_df
from timing.registry import TIMING_REGISTRY

FIELDS = ["open", "high", "low", "close", "volume"]
SYMBOLS = ["600519.SH", "600036.SH", "601318.SH", "000001.SZ", "300750.SZ", "002415.SZ", "601888.SH", "600030.SH"]
START, END = "2025-01-01", "2026-11-30"

portal = RealDataPortal()
panel = portal.get_panel(FIELDS, START, END, universe=SYMBOLS)
print("panel", panel.shape)

COST_RATE = 0.0003 * 2 + 0.0005 + 0.0005 * 2 + 0.0003  # 佣金双边+印花+滑点双边+冲击

rows = []
for sym in SYMBOLS:
    df = panel_to_desc_df(panel, sym, FIELDS)
    if df is None or df.empty:
        continue
    d = df.copy()
    d["date"] = d["date"].astype(str).str.slice(0, 10)
    d = d.sort_values("date").reset_index(drop=True)
    close = pd.to_numeric(d["close"], errors="coerce").reset_index(drop=True)
    for sid, cls in TIMING_REGISTRY.items():
        st = cls()
        points = []
        for i in range(30, len(d)):
            sig = st.evaluate(d.iloc[: i + 1].copy(), use_prev_day_signal=True)
            if sig.action != "hold":
                points.append((i, sig.action, float(sig.target_exposure)))
        # exposure 序列: 与 _simple_performance 同口径(信号次日生效)
        exp = [1.0] * len(d)
        cur = 1.0
        for (i, act, e) in points:
            cur = e
            if i + 1 < len(exp):
                exp[i + 1] = cur
                for j in range(i + 2, len(exp)):
                    exp[j] = cur
        rets = close.pct_change().fillna(0.0).tolist()
        # 预览口径(无成本)
        eq = 1.0
        for r, x in zip(rets, exp):
            eq *= 1 + x * r
        prev = 1.0
        turnover = 0.0
        for x in exp:
            turnover += abs(x - prev)
            prev = x
        cost = turnover * COST_RATE
        bh = 1.0
        for r in rets:
            bh *= 1 + r
        n_sig = len(points)
        buys = sum(1 for p in points if p[1] == "buy")
        sells = sum(1 for p in points if p[1] == "sell")
        adds = sum(1 for p in points if p[1] == "add")
        rows.append({
            "symbol": sym, "sid": sid, "days": len(d),
            "signals": n_sig, "buy": buys, "sell": sells, "add": adds,
            "avg_exposure": round(sum(exp) / len(exp), 4),
            "time_in_market": round(sum(1 for x in exp if x > 0) / len(exp), 4),
            "turnover": round(turnover, 2),
            "preview_ret": round((eq - 1) * 100, 2),
            "cost_drag_pp": round(cost * 100, 2),
            "net_ret": round((eq - 1 - cost) * 100, 2),
            "buy_hold": round((bh - 1) * 100, 2),
            "excess_net_vs_bh": round((eq - 1 - cost) * 100 - (bh - 1) * 100, 2),
        })

df_out = pd.DataFrame(rows)
df_out.to_csv("_diag_timing_out.csv", index=False, encoding="utf-8-sig")
print("\n=== 按策略汇总 (8 只样本股均值) ===")
agg = df_out.groupby("sid").agg(
    signals=("signals", "mean"), avg_exp=("avg_exposure", "mean"),
    in_mkt=("time_in_market", "mean"), turnover=("turnover", "mean"),
    preview=("preview_ret", "mean"), cost=("cost_drag_pp", "mean"),
    net=("net_ret", "mean"), bh=("buy_hold", "mean"), excess=("excess_net_vs_bh", "mean"),
).round(2).sort_values("excess")
print(agg.to_string())
print("\n=== 全样本 buy&hold 均值 ===", round(df_out['buy_hold'].mean(), 2))
print("=== 信号数为 0 的组合数 ===", int((df_out['signals'] == 0).sum()), "/", len(df_out))
print("=== avg_exposure 恒为 1.0 的组合数(等于买入持有) ===",
      int(((df_out['avg_exposure'] >= 0.999) & (df_out['signals'] <= 2)).sum()))
