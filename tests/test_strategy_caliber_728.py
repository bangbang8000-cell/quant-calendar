# -*- coding: utf-8 -*-
"""v7.28 (PRD FR-7.28-C1~C5): 四策略口径修复守护测试。

覆盖:
  - 指数增强: 动量为区间收益率(非价格水平), 基准可达时取超额动量
  - 行业轮动: 真实行业映射 + 行业区间收益动量(非价格水平)
  - 资金流: 净流入按流通市值归一(小市值高流入优先)
  - 多因子: universe=default 且 top_n > 自带池 → 自动切全市场
"""
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))


def _make_panel(rows):
    """rows: [{'date','symbol','close', ...}] → MultiIndex(date, symbol) DataFrame"""
    df = pd.DataFrame(rows)
    return df.set_index(["date", "symbol"]).sort_index()


class _FakeCtx:
    def __init__(self, panel, params, as_of="2026-03-31"):
        self._panel = panel
        self.params = params
        self.as_of = as_of
        self.universe = None

    def panel(self, fields, start=None, universe=None):
        cols = [f for f in fields if f in self._panel.columns]
        return self._panel[cols].copy()


DATES = ["2026-01-30", "2026-02-27", "2026-03-31"]


def _rows(prices, extra=None):
    """prices: {code: [p1,p2,p3]} → rows, 可附加字段 extra={field: value}"""
    out = []
    for code, ps in prices.items():
        for d, p in zip(DATES, ps):
            row = {"date": d, "symbol": code, "close": p}
            if extra:
                row.update(extra)
            out.append(row)
    return out


# ─── C2 指数增强 ────────────────────────────────────────────

def test_index_enhance_momentum_is_return_based(monkeypatch):
    from strategy_sdk.builtin import index_enhance as mod
    monkeypatch.setattr(mod, "_benchmark_window_return", lambda code, w: 0.0)
    # 高价低涨幅 vs 低价高涨幅: 旧口径(价格水平)会误选 F/A, 新口径应选中 B
    prices = {
        "A.SH": [100, 101, 105],   # +5%
        "B.SZ": [10, 11, 12],      # +20%
        "C.SZ": [20, 20.5, 21],    # +5%
        "D.SZ": [30, 30, 30],      # 0%
        "E.SH": [40, 42, 44],      # +10%
        "F.SH": [50, 50, 50],      # 0%
    }
    panel = _make_panel(_rows(prices))
    ctx = _FakeCtx(panel, {"top_n": 5, "tracking_error_max": 0.5,
                           "industry_neutral": False, "benchmark": "000300.SH"})
    holdings = mod.IndexEnhanceStrategy().generate_signals(ctx)
    picks = set(holdings.columns[holdings.iloc[-1] > 0])
    assert "B.SZ" in picks, f"区间收益最高的 B 应入选, 实际 {sorted(picks)}"
    assert len(picks) == 5


def test_index_enhance_benchmark_unavailable_degrades(monkeypatch, caplog):
    from strategy_sdk.builtin import index_enhance as mod
    monkeypatch.setattr(mod, "_benchmark_window_return", lambda code, w: None)
    panel = _make_panel(_rows({"A.SH": [10, 10, 11], "B.SH": [10, 10, 10.5]}))
    ctx = _FakeCtx(panel, {"top_n": 1, "tracking_error_max": 0.5,
                           "industry_neutral": False})
    holdings = mod.IndexEnhanceStrategy().generate_signals(ctx)
    assert not holdings.empty, "基准缺失时应降级出池, 而不是空结果"


# ─── C3 行业轮动 ────────────────────────────────────────────

def test_sector_rotation_uses_industry_and_returns(monkeypatch):
    import industry_map as im
    from strategy_sdk.builtin import sector_rotation as mod
    monkeypatch.setattr(im, "get_industry_map",
                        lambda codes, allow_fetch=True: {"A.SH": "X", "B.SZ": "X",
                                                         "C.SZ": "Y", "D.SZ": "Y"})
    prices = {
        "A.SH": [100, 100, 100],   # X 行业, 高价但零涨幅
        "B.SZ": [10, 12, 14],      # X 行业, +40%
        "C.SZ": [20, 25, 30],      # Y 行业, +50%
        "D.SZ": [30, 30.5, 31],    # Y 行业, +3%
    }
    panel = _make_panel(_rows(prices))
    ctx = _FakeCtx(panel, {"sector_k": 1, "stock_per_sector": 1, "momentum_window": 60})
    holdings = mod.SectorRotationStrategy().generate_signals(ctx)
    picks = set(holdings.columns[holdings.iloc[-1] > 0])
    assert picks == {"C.SZ"}, f"应选行业动量第一(Y)的最强股 C, 实际 {sorted(picks)}"


# ─── C4 资金流归一 ──────────────────────────────────────────

def test_capital_flow_normalized_by_float_mv(monkeypatch):
    from strategy_sdk.builtin import capital_flow as mod
    rows = []
    # 两只股票净流入相同, 小流通市值(B)归一后更靠前
    for code, mv in (("A.SH", 100000.0), ("B.SZ", 10000.0)):
        for d in DATES:
            rows.append({"date": d, "symbol": code, "close": 10.0,
                         "main_net_inflow": 8000.0, "float_mv": mv, "amount": 1e6})
    panel = _make_panel(rows)
    ctx = _FakeCtx(panel, {"flow_window": 10, "inflow_threshold": 0,
                           "top_n": 1})
    holdings = mod.CapitalFlowStrategy().generate_signals(ctx)
    picks = set(holdings.columns[holdings.iloc[-1] > 0])
    assert picks == {"B.SZ"}, f"归一净流入更高的 B 应入选, 实际 {sorted(picks)}"


# ─── C3 行业映射提供器 ─────────────────────────────────────

def test_industry_map_cache_and_unclassified(monkeypatch, tmp_path):
    import json
    import industry_map as im
    cache = tmp_path / "industry_map.json"
    cache.write_text(json.dumps({"600519.SH": "食品饮料"}, ensure_ascii=False),
                     encoding="utf-8")
    monkeypatch.setattr(im, "_cache_path", lambda: str(cache))
    m = im.get_industry_map(["600519.SH", "999999.SZ"], allow_fetch=False)
    assert m["600519.SH"] == "食品饮料"
    assert m["999999.SZ"] == im.UNCLASSIFIED
    cov = im.industry_coverage(m)
    assert cov["total"] == 2 and cov["unclassified"] == 1


# ─── C1 多因子 universe 守卫 ────────────────────────────────

def test_multi_factor_universe_guard_switches_to_all(monkeypatch):
    import sys
    import strategy_governance as gov
    import strategy_sdk.registry  # noqa: F401
    reg_mod = sys.modules["strategy_sdk.registry"]

    class _FakeStrategy:
        universe = [f"{i:06d}.SZ" for i in range(8)]

        def validate_params(self, params):
            return {"top_n": 20}

        def generate_signals(self, ctx):
            return pd.DataFrame({"000001.SZ": [1.0]}, index=["2026-03-31"])

    fake = _FakeStrategy()
    captured = {}

    def _get(sid):
        captured["sid"] = sid
        return fake

    monkeypatch.setattr(reg_mod.registry, "get", _get)
    import stock_info
    monkeypatch.setattr(stock_info.stock_manager, "stock_map",
                        {f"{i:06d}.SZ": f"股{i}" for i in range(30)})
    import strategy_sdk.data_portal as dp
    monkeypatch.setattr(dp, "RealDataPortal", lambda *a, **k: object())

    holdings, universe = gov._generate_holdings("multi_factor", universe_mode="default")
    assert captured["sid"] == "multi_factor"
    assert len(universe) >= 20, "top_n=20 > 自带 8 只池, 应自动切全市场"
    assert not holdings.empty
