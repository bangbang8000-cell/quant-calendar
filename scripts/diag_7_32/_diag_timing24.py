#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断(临时): 24 只样本股 × 8 择时策略, 平台成本率口径, 输出按策略汇总 + 逐股胜率"""
import sys
sys.path.insert(0, 'backend')
import pandas as pd
from strategy_sdk.data_portal import RealDataPortal
from strategy_sdk.builtin._pattern_utils import panel_to_desc_df
from cost_model import CostModel
from timing.registry import TIMING_REGISTRY

FIELDS = ["open", "high", "low", "close", "volume"]
SYMBOLS = [
    "600519.SH", "600036.SH", "601318.SH", "601166.SH", "600030.SH", "600000.SH", "601888.SH", "600004.SH",
    "000001.SZ", "000002.SZ", "000651.SZ", "002415.SZ", "002594.SZ", "300750.SZ", "300059.SZ", "300760.SZ",
    "601899.SH", "601012.SH", "600887.SH", "603288.SH", "688111.SH", "688981.SH", "002230.SZ", "000725.SZ",
]
START, END = "2025-01-01", "2026-11-30"
RATE = CostModel().turnover_rate()

portal = RealDataPortal()
panel = portal.get_panel(FIELDS, START, END, universe=SYMBOLS)
print("panel", panel.shape, flush=True)
have = sorted(set(panel.index.get_level_values(1)))
print("实际取到", len(have), "只", flush=True)

rows = []
for sym in have:
    df = panel_to_desc_df(panel, sym, FIELDS)
    if df is None or df.empty:
        continue
    d = df.copy()
    d["date"] = d["date"].astype(str).str.slice(0, 10)
    d = d.sort_values("date").reset_index(drop=True)
    close = pd.to_numeric(d["close"], errors="coerce").reset_index(drop=True)
    rets = close.pct_change().fillna(0.0).tolist()
    bh = 1.0
    for r in rets:
        bh *= 1 + r
    for sid, cls in TIMING_REGISTRY.items():
        st = cls()
        pts = []
        for i in range(30, len(d)):
            sig = st.evaluate(d.iloc[: i + 1].copy(), use_prev_day_signal=True)
            if sig.action != "hold":
                pts.append((i, sig.action, float(sig.target_exposure)))
        exp = [1.0] * len(d)
        for (i, act, e) in pts:
            if i + 1 < len(exp):
                for j in range(i + 1, len(exp)):
                    exp[j] = e
        eq, prev, to = 1.0, 1.0, 0.0
        for r, x in zip(rets, exp):
            eq *= 1 + x * r
        for x in exp:
            to += abs(x - prev)
            prev = x
        cost = to * RATE
        rows.append({"symbol": sym, "sid": sid, "signals": len(pts),
                     "avg_exp": round(sum(exp) / len(exp), 4), "turnover": round(to, 2),
                     "preview": round((eq - 1) * 100, 2), "cost": round(cost * 100, 2),
                     "net": round((eq - 1 - cost) * 100, 2),
                     "bh": round((bh - 1) * 100, 2),
                     "excess": round((eq - 1 - cost) * 100 - (bh - 1) * 100, 2)})

o = pd.DataFrame(rows)
o.to_csv("_diag_timing24.csv", index=False, encoding="utf-8-sig")
g = o.groupby("sid").agg(
    n=("symbol", "count"), signals=("signals", "mean"), avg_exp=("avg_exp", "mean"),
    turnover=("turnover", "mean"), preview=("preview", "mean"), cost=("cost", "mean"),
    net=("net", "mean"), bh=("bh", "mean"), excess=("excess", "mean"),
    beat=("excess", lambda s: round((s > 0).mean() * 100, 1)),
).round(2).sort_values("excess", ascending=False)
print("\n=== 按策略汇总 ({} 只, {}~{}) ===".format(len(have), START, END))
print(g.to_string())
print("\nB&H 均值 %.2f%%  |  零信号组合数 %d/%d" % (o.bh.mean(), int((o.signals == 0).sum()), len(o)))
