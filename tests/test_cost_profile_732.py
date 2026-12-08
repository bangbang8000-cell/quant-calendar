#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.32 FR-1（TC-732-1-*）: 资金/税费/滑点单一档案

背景（EVAL-7.32 §3.10）: 同一份持仓在四条回测路径上能算出四种成本 ——
资金默认 2 套（10 万 / 100 万）、滑点默认 2 套（千 1 / 万 5）、全站缺过户费、
择时域干脆零成本。本文件锁住"收拢成一份档案"这件事，防止再裂开。
"""
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BE = os.path.join(ROOT, "backend")
if BE not in sys.path:
    sys.path.insert(0, BE)

from cost_model import (COST_PROFILES, DEFAULT_CONFIG, DEFAULT_INITIAL_CAPITAL,
                        PROFILE_CONSERVATIVE, PROFILE_STANDARD, CostConfig,
                        CostModel, get_cost_profile)


# ─── TC-732-1-1 往返成本正确 ─────────────────────────────


def test_tc_1_1_round_trip_rate_standard():
    """标准档满换手单边成本 = 2×佣金 + 印花 + 2×滑点 + 2×冲击 + 2×过户费 ≈ 0.272%"""
    rate = CostModel(DEFAULT_CONFIG).round_trip_rate()
    assert rate == pytest.approx(0.00272, abs=1e-4)


def test_tc_1_1_turnover_rate_includes_transfer_fee():
    """单位换手成本率也必须含过户费，否则"换手一次多少钱"被低估"""
    m = CostModel(DEFAULT_CONFIG)
    expect = (DEFAULT_CONFIG.commission_rate + DEFAULT_CONFIG.slippage
              + DEFAULT_CONFIG.impact + DEFAULT_CONFIG.transfer_fee_rate
              + DEFAULT_CONFIG.stamp_duty_rate / 2)
    assert m.turnover_rate() == pytest.approx(expect)


# ─── TC-732-1-2 过户费已计入 ─────────────────────────────


def test_tc_1_2_transfer_fee_amount_and_total():
    """1 万元买入：过户费 = 10000 × 万0.1 = 0.1 元，且计入合计"""
    c = CostModel(DEFAULT_CONFIG).compute_trade(10000, is_buy=True)
    assert c.transfer_fee == pytest.approx(0.1)
    assert c.total == pytest.approx(
        c.commission + c.stamp_duty + c.slippage + c.impact + c.transfer_fee)
    assert c.total > (c.commission + c.stamp_duty + c.slippage + c.impact)


def test_tc_1_2_transfer_fee_both_sides():
    """过户费双边：买入与卖出都收，且同额"""
    m = CostModel(DEFAULT_CONFIG)
    assert m.compute_trade(10000, True).transfer_fee == pytest.approx(0.1)
    assert m.compute_trade(10000, False).transfer_fee == pytest.approx(0.1)


# ─── TC-732-1-3 资金默认单一 ─────────────────────────────


def test_tc_1_3_single_capital_constant():
    """资金默认值只有一个定义点（cost_model.DEFAULT_INITIAL_CAPITAL）"""
    assert DEFAULT_INITIAL_CAPITAL == 1_000_000.0
    for name, prof in COST_PROFILES.items():
        assert prof.initial_capital == DEFAULT_INITIAL_CAPITAL, name


def test_tc_1_3_no_hardcoded_capital_default():
    """全仓后端不得再出现 `initial_capital: float = 100000.0` 这类第二套默认值"""
    offenders = []
    for fn in os.listdir(BE):
        if not fn.endswith(".py"):
            continue
        path = os.path.join(BE, fn)
        with open(path, "r", encoding="utf-8") as f:
            src = f.read()
        for m in re.finditer(r"initial_capital\s*:\s*float\s*=\s*(100000\.0|100_000\.0|1e5)", src):
            offenders.append(f"{fn}: {m.group(0)}")
    assert not offenders, "资金默认值分裂回潮: " + "; ".join(offenders)


# ─── TC-732-1-4 成本档案回显 ─────────────────────────────


def _synthetic_prices():
    dates = ["20260105", "20260106", "20260107", "20260108"]
    prices = {}
    for code, base in (("600000.SH", 10.0), ("600004.SH", 20.0)):
        prices[code] = {}
        for i, d in enumerate(dates):
            px = base + i * 0.2
            prices[code][d] = {"open": px, "close": px, "high": px * 1.02,
                               "low": px * 0.98, "prev_close": base + max(i - 1, 0) * 0.2}
    return dates, prices


def test_tc_1_4_cost_profile_echoed_by_t1_engine():
    """T+1 撮合分支的结果必须带 cost_profile（9 个口径字段 + 往返成本）"""
    import pandas as pd
    from strategy_sdk.backtest import backtest_holdings

    dates, prices = _synthetic_prices()
    holdings = pd.DataFrame(1.0, index=dates, columns=["600000.SH", "600004.SH"])
    out = backtest_holdings(holdings, prices=prices, initial_capital=1_000_000)
    prof = out.get("cost_profile") or {}
    for key in ("name", "initial_capital", "commission_rate", "stamp_duty_rate",
                "transfer_fee_rate", "slippage", "impact", "min_commission",
                "round_trip_rate", "turnover_rate"):
        assert key in prof, f"cost_profile 缺字段 {key}"
    assert prof["round_trip_rate"] == pytest.approx(0.00272, abs=1e-4)
    assert "constraint_coverage" in out, "约束覆盖率必须随结果回显"


# ─── TC-732-1-6 / 1-7 滑点归一 + 双档披露 ────────────────


def test_tc_1_6_profile_slippage_is_wan5():
    """标准档滑点 = 万5（不是 API 原先实传的千1）"""
    assert get_cost_profile(PROFILE_STANDARD).config.slippage == pytest.approx(0.0005)
    assert CostModel().config.slippage == pytest.approx(0.0005)


def test_tc_1_7_dual_profiles_distinct():
    """双档必须真的不同：standard 0.272% / conservative 0.652%"""
    std = get_cost_profile(PROFILE_STANDARD).describe()
    con = get_cost_profile(PROFILE_CONSERVATIVE).describe()
    assert std["round_trip_rate"] == pytest.approx(0.00272, abs=1e-4)
    assert con["round_trip_rate"] == pytest.approx(0.00652, abs=1e-4)
    assert con["round_trip_rate"] > std["round_trip_rate"]


def test_tc_1_7_unknown_profile_rejected():
    """未知档位抛错（不静默回退到默认档）"""
    with pytest.raises(ValueError):
        get_cost_profile("fantasy")


def test_tc_1_7_cost_model_scaled_includes_transfer_fee():
    """scaled() 必须连过户费一起缩放，否则成本敏感度分析漏项"""
    scaled = CostConfig().scaled(2.0)
    assert scaled.transfer_fee_rate == pytest.approx(CostConfig().transfer_fee_rate * 2)


# ─── TC-732-1-4 / 1-6（API 层）: 档案随响应回显 ────────────


@pytest.fixture(scope="module")
def api_client():
    from fastapi.testclient import TestClient
    from main_new import app
    from auth import create_access_token
    token = create_access_token({"sub": "admin", "role": "admin"})
    c = TestClient(app)
    c.headers.update({"Authorization": "Bearer " + token})
    return c


def _patch_portal(monkeypatch):
    import pandas as pd
    from strategy_sdk.testsupport import FakePortal
    from api.v1 import strategy_research

    def _fake(universe=None, seed=2026):
        dates = pd.date_range("2025-02-03", "2026-11-20", 420).strftime("%Y-%m-%d").tolist()
        symbols = universe or ["%06d.SH" % (600000 + i) for i in range(24)]
        return FakePortal(dates=dates, symbols=symbols, seed=seed), False

    monkeypatch.setattr(strategy_research, "_resolve_portal", _fake)


def test_tc_1_6_api_default_slippage_is_wan5(api_client, monkeypatch):
    """不传 slippage：实际用 0.0005（不是旧默认 0.001），且回显在 cost_profile 里"""
    _patch_portal(monkeypatch)
    r = api_client.post("/api/strategies/multi_factor/backtest", json={})
    assert r.status_code == 200, r.text
    body = r.json()
    prof = (body.get("result") or {}).get("cost_profile") or {}
    assert prof.get("slippage") == pytest.approx(0.0005)
    assert prof.get("name") == "standard"
    assert (body.get("used_params") or {}).get("cost_profile") == "standard"


def test_tc_1_7_api_accepts_conservative_profile(api_client, monkeypatch):
    """传 cost_profile=conservative：往返成本升到 0.652%，且档位回显正确"""
    _patch_portal(monkeypatch)
    r = api_client.post("/api/strategies/multi_factor/backtest",
                        json={"cost_profile": "conservative"})
    assert r.status_code == 200, r.text
    prof = (r.json().get("result") or {}).get("cost_profile") or {}
    assert prof.get("name") == "conservative"
    assert prof.get("round_trip_rate") == pytest.approx(0.00652, abs=1e-4)


def test_tc_1_7_api_rejects_unknown_profile(api_client, monkeypatch):
    _patch_portal(monkeypatch)
    r = api_client.post("/api/strategies/multi_factor/backtest",
                        json={"cost_profile": "no_such_profile"})
    assert r.status_code == 400
