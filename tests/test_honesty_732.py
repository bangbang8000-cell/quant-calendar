#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.32 FR-11（TC-732-7-*）: 结论诚实化

三件事：
1. T+1 路径补齐样本内外 / 盈亏比 / Kelly / 月度 / 基准 —— 否则"同一策略在两条
   路径上结论丰富度不同"，用户看到的永远是缺项最多的那个版本；
2. 参数敏感性**不再线性伪造**（旧实现 ``lambda pct: base*(1+pct)`` 的极差恒等于
   0.4×|base|，等于没有这个指标）；
3. 择时矩阵补 `看多 / 无信号` 两列 —— `hold` 与 `buy` 的仓位系数都是 1.0，
   只报平均仓位等于把"3 个策略没信号"说成"3 个策略满仓"。
"""
import os
import sys

import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BE = os.path.join(ROOT, "backend")
FE = os.path.join(ROOT, "frontend")
if BE not in sys.path:
    sys.path.insert(0, BE)


def _prices(days=45, base=100.0):
    dates = pd.bdate_range("2026-01-05", periods=days).strftime("%Y%m%d").tolist()
    prices = {"600519.SH": {}}
    for i, d in enumerate(dates):
        px = base + i * 0.4
        prices["600519.SH"][d] = {
            "open": px, "close": px + 0.2, "high": px + 1, "low": px - 1,
            "prev_close": px - 0.4, "constraint_source": "pit",
        }
    return dates, prices


def _holdings(dates):
    return pd.DataFrame(1.0, index=dates, columns=["600519.SH"])


# ─── TC-732-7-1 T+1 路径指标补齐 ─────────────────────────


def test_tc_7_1_t1_path_has_full_metrics():
    from strategy_sdk.backtest import backtest_holdings
    dates, prices = _prices()
    out = backtest_holdings(_holdings(dates), prices=prices)
    for key in ("sortino_ratio", "profit_factor", "profit_loss_ratio",
                "kelly_suggestion", "insample_total_return", "outsample_total_return",
                "out_sample_ratio", "monthly_returns", "parameter_sensitivity",
                "overfit_warning", "overfit_reason"):
        assert key in out, f"T+1 路径缺 {key}"


def test_tc_7_1_monthly_keys_are_yyyy_mm():
    """撮合层给的是 YYYYMMDD，旧实现 date[:7] 会切出 '2026010' 这种假月份"""
    from backtest_metrics import compute_monthly_returns
    curve = [
        {"date": "20260105", "equity": 1.0},
        {"date": "20260120", "equity": 1.1},
        {"date": "20260203", "equity": 1.2},
    ]
    monthly = compute_monthly_returns(curve)
    assert set(monthly) == {"2026-01", "2026-02"}, monthly


# ─── TC-732-7-2 敏感性不再伪造 ───────────────────────────


def test_tc_7_2_t1_sensitivity_is_real_rerun():
    """扰动成本后必须重跑撮合：极差比例不应恒等于旧伪实现的 0.4"""
    from strategy_sdk.backtest import backtest_holdings
    dates, prices = _prices(days=60)
    out = backtest_holdings(_holdings(dates), prices=prices)
    sens = out["parameter_sensitivity"]
    assert sens["available"] is True
    assert sens["legacy_linear_approximation"] is False
    assert sens["variants"], "扰动点为空 = 没真跑"
    if sens.get("spread_ratio") is not None:
        assert abs(sens["spread_ratio"] - 0.4) > 1e-6, "极差比例等于 0.4，说明还是线性伪造"


def test_tc_7_2_fallback_sensitivity_not_linear():
    """降级路径（无 prices）的敏感性也必须真实重算，而不是 base*(1+pct)"""
    from strategy_sdk.backtest import backtest_holdings
    dates = pd.bdate_range("2025-01-06", periods=60).strftime("%Y%m%d").tolist()
    idx = pd.Index(dates)
    holdings = pd.DataFrame(1.0, index=idx, columns=["600519.SH"])
    returns = pd.DataFrame(
        [[0.01 if i % 2 == 0 else -0.004] for i in range(len(dates))],
        index=idx, columns=["600519.SH"])
    out = backtest_holdings(holdings, returns=returns)
    assert out["success"] is True
    sens = out["parameter_sensitivity"]
    assert sens.get("available") is True
    assert sens.get("legacy_linear_approximation") is False
    if sens.get("spread_ratio") is not None:
        assert abs(sens["spread_ratio"] - 0.4) > 1e-6


def test_tc_7_2_short_sample_marks_unavailable():
    """样本太短时宁可标不可用，也不用噪声造结论"""
    from strategy_sdk.backtest import backtest_holdings
    dates, prices = _prices(days=8)
    out = backtest_holdings(_holdings(dates), prices=prices)
    sens = out["parameter_sensitivity"]
    assert sens["available"] is False
    assert "样本不足" in sens.get("reason", "")


# ─── TC-732-7-3 矩阵两列 ────────────────────────────────


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from main_new import app
    from auth import create_access_token
    token = create_access_token({"sub": "admin", "role": "admin"})
    c = TestClient(app)
    c.headers.update({"Authorization": "Bearer " + token})
    return c


def test_tc_7_3_matrix_exposes_bullish_and_no_signal(client):
    r = client.post("/api/timing/matrix", json={"symbols": ["600519.SH"],
                                                "sids": ["bollinger", "rsi"]})
    assert r.status_code == 200, r.text
    body = r.json()
    row = body["rows"][0]
    if row.get("error"):
        pytest.skip(f"该环境无行情: {row['error']}")
    assert "bullish_count" in row and "no_signal_count" in row
    for sid in ("bollinger", "rsi"):
        agg = body["aggregate"][sid]
        assert "no_signal_count" in agg and "bullish_pct" in agg


def test_tc_7_3_hold_is_not_counted_as_bullish():
    """hold 的仓位系数是 1.0，但绝不能算进"看多" """
    from api.v1.timing_api import _signal_cell
    from timing.base import TimingSignal
    cell = _signal_cell(TimingSignal("hold", 0.0, 1.0))
    assert cell["exposure"] == 1.0
    assert cell["is_no_signal"] is True
    assert cell["is_bullish"] is False


def test_tc_7_3_frontend_has_two_columns():
    path = os.path.join(FE, "js", "components", "overlay-radar.js")
    with open(path, "r", encoding="utf-8") as f:
        src = f.read()
    assert "看多" in src and "无信号" in src
    assert "bullish_count" in src and "no_signal_count" in src
