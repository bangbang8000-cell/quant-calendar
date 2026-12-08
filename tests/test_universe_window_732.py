#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.32 FR-9/10/12（TC-732-6-*）: 回测窗口与选股池由请求驱动

背景（EVAL-7.32 §3.6/§3.7）:
- 用户选 18 个月，``multi_factor`` 实测只回测 **39 个交易日** —— 窗口由各策略内部
  硬编码的 60~400 自然日决定，用户的区间只能裁剪不能扩展；16 个策略里 15 个
  结构性地过不了 18 个月门槛，``annual_return`` 恒 null、"结论不可信"横幅常亮。
- ``universe_codes`` 参数**传什么都不生效**；12/16 个策略调 ``ctx.panel`` 不传池，
  而 DataPortal 见空池直接返回空 DataFrame → 这些策略的回测恒空且从不报错。
"""
import os
import sys

import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BE = os.path.join(ROOT, "backend")
if BE not in sys.path:
    sys.path.insert(0, BE)


class _CapturingPortal:
    """记录 get_panel 的入参，并按 universe 裁剪返回列"""

    def __init__(self, dates, symbols):
        self.dates = dates
        self.symbols = symbols
        self.calls = []

    def get_panel(self, fields, start, end, universe=None, max_workers=1):
        self.calls.append({"start": start, "end": end, "universe": universe})
        cols = [c for c in (universe or []) if c in self.symbols]
        idx = pd.MultiIndex.from_product([self.dates, cols], names=["date", "symbol"])
        return pd.DataFrame(0.0, index=idx, columns=list(fields))


# ─── TC-732-6-1 窗口由请求驱动 ───────────────────────────


def test_tc_6_1_panel_start_extends_to_request():
    """策略自带窗口晚于请求起点时，必须用请求起点（否则 18 个月缩成几十天）"""
    from strategy_sdk.base import StrategyContext
    portal = _CapturingPortal(["2025-01-02"], ["600000.SH"])
    ctx = StrategyContext(portal=portal, params={}, as_of="2026-11-28",
                          universe=["600000.SH"], start="2025-05-01")
    ctx.panel(["close"], start="2025-10-16")
    assert portal.calls[0]["start"] == "2025-05-01", "请求起点更早时必须扩展窗口"


def test_tc_6_1_panel_keeps_strategy_start_when_earlier():
    """策略需要更长预热时保留它自己的更早起点（不能把预热窗口砍掉）"""
    from strategy_sdk.base import StrategyContext
    portal = _CapturingPortal(["2025-01-02"], ["600000.SH"])
    ctx = StrategyContext(portal=portal, params={}, as_of="2026-11-28",
                          universe=["600000.SH"], start="2025-05-01")
    ctx.panel(["close"], start="2024-01-01")
    assert portal.calls[0]["start"] == "2024-01-01"


def test_tc_6_1_panel_end_is_always_as_of():
    from strategy_sdk.base import StrategyContext
    portal = _CapturingPortal(["2025-01-02"], ["600000.SH"])
    ctx = StrategyContext(portal=portal, params={}, as_of="2026-11-28",
                          universe=["600000.SH"], start="2025-05-01")
    ctx.panel(["close"], start="2025-10-16")
    assert portal.calls[0]["end"] == "2026-11-28", "取数末端恒为 as_of（防前视）"


# ─── TC-732-6-2 池由上下文兜底 ───────────────────────────


def test_tc_6_2_panel_inherits_ctx_universe():
    """策略不传 universe 时，必须继承上下文的池（历史实现返回空 DataFrame）"""
    from strategy_sdk.base import StrategyContext
    portal = _CapturingPortal(["2025-01-02"], ["600000.SH", "600004.SH"])
    ctx = StrategyContext(portal=portal, params={}, as_of="2026-11-28",
                          universe=["600000.SH", "600004.SH"])
    panel = ctx.panel(["close"])
    assert portal.calls[0]["universe"] == ["600000.SH", "600004.SH"]
    assert not panel.empty, "继承池后不应再返回空面板"


def test_tc_6_2_explicit_universe_wins():
    from strategy_sdk.base import StrategyContext
    portal = _CapturingPortal(["2025-01-02"], ["600000.SH"])
    ctx = StrategyContext(portal=portal, params={}, as_of="2026-11-28",
                          universe=["600000.SH"])
    ctx.panel(["close"], universe=["600000.SH"])
    assert portal.calls[0]["universe"] == ["600000.SH"]


# ─── TC-732-6-3 universe_codes 真的生效 ──────────────────


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from main_new import app
    from auth import create_access_token
    token = create_access_token({"sub": "admin", "role": "admin"})
    c = TestClient(app)
    c.headers.update({"Authorization": "Bearer " + token})
    return c


def _patch_portal(monkeypatch):
    from strategy_sdk.testsupport import FakePortal
    from api.v1 import strategy_research

    def _fake(universe=None, seed=2026):
        dates = pd.date_range("2025-02-03", "2026-11-20", 420).strftime("%Y-%m-%d").tolist()
        symbols = universe or ["%06d.SH" % (600000 + i) for i in range(24)]
        return FakePortal(dates=dates, symbols=symbols, seed=seed), False

    monkeypatch.setattr(strategy_research, "_resolve_portal", _fake)


def test_tc_6_3_universe_codes_changes_result(client, monkeypatch):
    """改股票池必须改结果 —— 历史实现里改与不改完全一样"""
    _patch_portal(monkeypatch)
    codes = "600519.SH,600036.SH"
    r = client.post("/api/strategies/multi_factor/backtest", json={
        "params": {"universe_source": "universe", "universe_codes": codes, "top_n": 5},
        "start_date": "2025-06-02", "end_date": "2026-11-20",
    })
    assert r.status_code == 200, r.text
    body = r.json()
    names = list((body.get("symbol_names") or {}).keys())
    assert set(names) <= set(codes.split(",")), f"池未生效: {names}"


def test_tc_6_3_bad_code_rejected(client, monkeypatch):
    _patch_portal(monkeypatch)
    r = client.post("/api/strategies/multi_factor/backtest", json={
        "params": {"universe_source": "universe", "universe_codes": "600519,ABC"},
    })
    assert r.status_code == 422
    assert "非法代码" in r.json()["detail"]


def test_tc_6_3_index_source_refused_honestly(client, monkeypatch):
    """指数成分池未接入 → 明确 422，不静默回落到自定义池"""
    _patch_portal(monkeypatch)
    r = client.post("/api/strategies/multi_factor/backtest", json={
        "params": {"universe_source": "index", "index_code": "000300.SH"},
    })
    assert r.status_code == 422
    assert "指数成分" in r.json()["detail"]


# ─── TC-732-6-4 样本门槛 ────────────────────────────────


def test_tc_6_4_gate_blocks_when_no_holding_in_range():
    """v7.33 修订：只有「整段区间都没有持仓」才阻断。

    原判据是「起点比请求晚 15 天以上就 422」。实测在 CI 的短数据环境下，请求
    1 个月区间时策略 60 日预热本身就让起点晚 20 天 → 短区间回测永远被拒
    （test_strategy_portfolio 那条 422 就是这么红的）。预热是策略属性，
    不是数据不足，因此改为只拦「区间内根本没有持仓」。
    """
    from api.v1.strategy_research_support import sample_gate
    h = pd.DataFrame(1.0, index=["20260105", "20260205", "20260305"], columns=["600519.SH"])
    gate = sample_gate(h, "20250101", "20251231")      # 请求区间整体早于任何持仓
    assert gate["blocking"], "区间内无持仓必须阻断"


def test_tc_6_4_gate_discloses_start_lag_when_partially_covered():
    """起点晚但在区间内 → 不阻断，披露滞后天数（预热不是数据不足）"""
    from api.v1.strategy_research_support import sample_gate
    h = pd.DataFrame(1.0, index=["20260105", "20260205", "20260305"], columns=["600519.SH"])
    gate = sample_gate(h, "20250101", "20260305")
    assert gate["blocking"] is None
    assert gate["start_lag_days"] > 0


def test_tc_6_4_gate_discloses_end_lag_only():
    """末端滞后只披露不阻断（行情源天然滞后，为此拒绝每次都只是假红灯）"""
    from api.v1.strategy_research_support import sample_gate
    h = pd.DataFrame(1.0, index=["20250105", "20260105", "20260205"], columns=["600519.SH"])
    gate = sample_gate(h, "20250105", "20260305")
    assert gate["blocking"] is None
    assert gate["end_short_days"] == 28


def test_tc_6_4_gate_empty_holdings_not_blocking():
    """空持仓只标记不阻断（v7.33 再修订）。

    判成 422 会把「环境没数据」和「用户参数错」混成一类：CI 不造测试数据，
    那样每一次回测都会红（GitHub CI 的 test_strategy_portfolio 即由此而来）。
    空持仓由引擎返回 success=false + "持仓矩阵为空"，前端照样看得见。
    """
    from api.v1.strategy_research_support import sample_gate
    gate = sample_gate(pd.DataFrame(), "20250101", "20260305")
    assert gate["blocking"] is None
    assert gate.get("empty") is True
    assert "无持仓" in (gate.get("message") or "")


def test_tc_6_4_gate_tolerates_weekend_boundary():
    """请求起点落在非交易日（容差内）不该被拒"""
    from api.v1.strategy_research_support import sample_gate
    h = pd.DataFrame(1.0, index=["20250106", "20260106"], columns=["600519.SH"])
    gate = sample_gate(h, "20250101", "20260106")
    assert gate["blocking"] is None
