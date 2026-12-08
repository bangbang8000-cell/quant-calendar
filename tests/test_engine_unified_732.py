#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.32 FR-7/8（TC-732-5-*）: 择时改走单一回测引擎

背景（EVAL-7.32 §3.3）:
- 择时域的"回测"是自建的 ``_simple_performance``：单标的、收盘平移、**零成本**、
  无基准、不校验涨跌停。顺势宝预览 +0.73%，计成本后 −2.91%。
- 与此同时 `timing_exposure` 在真正的引擎里被**静默丢弃**：``backtest_holdings``
  的 ``if prices:`` 分支提前 return，传与不传结果都是 3.27%，且无 warning。

本文件锁三件事：① 择时暴露在 T+1 路径真的生效；② 择时绩效走同一引擎（口径可回显）；
③ 择时绩效带基准与超额，不再只有 total_return。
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

from strategy_sdk.backtest import backtest_holdings  # noqa: E402
from timing.api_bridge import (bars_to_prices, exposure_from_points,  # noqa: E402
                               run_timing_backtest)


def _prices(days=6, base=100.0):
    dates = pd.bdate_range("2026-01-05", periods=days).strftime("%Y%m%d").tolist()
    prices = {"600519.SH": {}}
    for i, d in enumerate(dates):
        px = base + i
        prices["600519.SH"][d] = {"open": px, "close": px + 0.5,
                                  "high": px + 1, "low": px - 1,
                                  "prev_close": px - 1,
                                  "limit_up": round((px - 1) * 1.1, 2),
                                  "limit_down": round((px - 1) * 0.9, 2),
                                  "constraint_source": "pit"}
    return dates, prices


# ─── TC-732-5-1 择时暴露在 T+1 路径生效 ──────────────────


def test_tc_5_1_timing_exposure_applied_on_t1_path():
    dates, prices = _prices()
    h = pd.DataFrame(1.0, index=dates, columns=["600519.SH"])
    full = backtest_holdings(h, prices=prices)
    empty_half = backtest_holdings(
        h, prices=prices,
        timing_exposure={d: (0.0 if i >= 3 else 1.0) for i, d in enumerate(dates)})
    assert empty_half.get("timing_applied") is True
    assert full.get("timing_applied") is False
    assert empty_half["total_return"] != full["total_return"], \
        "择时暴露被静默丢弃（传与不传结果相同 = FR-7 未生效）"


def test_tc_5_1_zero_exposure_means_no_market_risk():
    """全程空仓系数 0 → 收益≈0（不该还有持仓收益）"""
    dates, prices = _prices()
    h = pd.DataFrame(1.0, index=dates, columns=["600519.SH"])
    out = backtest_holdings(h, prices=prices,
                            timing_exposure={d: 0.0 for d in dates})
    assert abs(float(out["total_return"])) < 1e-6


def test_tc_5_1_exposure_not_double_lagged():
    """暴露按信号日对齐，位移由引擎 T+1 撮合完成 —— 不得二次位移。

    构造：第 2 日起空仓。若实现里又自己 +1 天，则第 2 日仍会吃到当日收益。
    """
    dates, prices = _prices(days=5)
    h = pd.DataFrame(1.0, index=dates, columns=["600519.SH"])
    # 第 3、4、5 日空仓（index 2,3,4）
    exp = {dates[0]: 1.0, dates[1]: 1.0, dates[2]: 0.0, dates[3]: 0.0, dates[4]: 0.0}
    out = backtest_holdings(h, prices=prices, timing_exposure=exp)
    exp_late = {dates[0]: 1.0, dates[1]: 0.0, dates[2]: 0.0, dates[3]: 0.0, dates[4]: 0.0}
    out_late = backtest_holdings(h, prices=prices, timing_exposure=exp_late)
    assert out["total_return"] > out_late["total_return"], \
        "两种暴露时点必须给出不同结果（相同说明位移被吞掉或重复）"


# ─── TC-732-5-2 桥：字段契约 ─────────────────────────────


def test_tc_5_2_bars_to_prices_fills_limit_fields():
    df = pd.DataFrame({
        "date": ["2026-01-05", "2026-01-06", "2026-01-07"],
        "open": [10.0, 10.2, 10.4], "high": [10.3, 10.5, 10.6],
        "low": [9.9, 10.1, 10.3], "close": [10.2, 10.4, 10.5],
        "volume": [1e6, 1e6, 1e6],
    })
    prices = bars_to_prices(df, "600519.SH")
    bars = prices["600519.SH"]
    assert list(bars) == ["20260105", "20260106", "20260107"]
    assert bars["20260106"]["prev_close"] == pytest.approx(10.2)
    assert bars["20260106"]["limit_up"] == pytest.approx(11.22)
    assert bars["20260105"]["constraint_source"] == "unknown"  # 首日无前收


def test_tc_5_2_exposure_from_points_no_shift():
    pts = [{"date": "2026-01-06", "exposure": 0.0}, {"date": "2026-01-07", "exposure": 1.0}]
    exp = exposure_from_points(pts)
    assert exp == {"20260106": 0.0, "20260107": 1.0}, "不得在此处做 +1 日位移"


# ─── TC-732-5-3 择时绩效走同一引擎 ───────────────────────


def _series(n=60):
    closes = [10 + 0.05 * i for i in range(n)]
    return pd.DataFrame({
        "date": pd.bdate_range("2025-12-01", periods=n).strftime("%Y-%m-%d"),
        "open": closes, "high": [c * 1.01 for c in closes],
        "low": [c * 0.99 for c in closes], "close": closes,
        "volume": [1_000_000] * n,
    })


def test_tc_5_3_bridge_goes_through_shared_engine():
    df = _series()
    pts = [{"date": df["date"].iloc[20], "exposure": 0.0},
           {"date": df["date"].iloc[40], "exposure": 1.0}]
    perf = run_timing_backtest(df, pts, "bollinger", symbol="600519.SH")
    assert perf["available"] is True
    assert perf["execution_mode"] == "T+1_open"
    assert perf["timing_applied"] is True
    assert "cost_profile" in perf and perf["cost_profile"]["round_trip_rate"] > 0
    assert perf["buy_hold_return"] is not None
    assert perf["excess_return"] is not None
    assert perf["trade_count"] >= 1, "至少要有一笔成交，否则说明撮合没跑"


def test_tc_5_3_bridge_rejects_bad_bars():
    df = _series(10)
    df.loc[3, "close"] = None
    perf = run_timing_backtest(df, [], "rsi", symbol="600519.SH")
    assert perf["available"] is False
    assert "非法价" in (perf.get("note") or "")


def test_tc_5_3_no_legacy_simple_performance_left():
    """自建零成本预览函数必须已删除（防止两条口径又并存）"""
    path = os.path.join(BE, "api", "v1", "timing_api.py")
    with open(path, "r", encoding="utf-8") as f:
        src = f.read()
    assert "def _simple_performance" not in src
    assert "run_timing_backtest" in src


# ─── TC-732-5-4 API 层：绩效块可回显 ─────────────────────


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from main_new import app
    from auth import create_access_token
    token = create_access_token({"sub": "admin", "role": "admin"})
    c = TestClient(app)
    c.headers.update({"Authorization": "Bearer " + token})
    return c


def test_tc_5_4_evaluate_returns_engine_performance(client):
    df = _series(80)
    body = {"sid": "bollinger", "symbol": "600519.SH", "warmup": 30,
            "bars": df.to_dict("records")}
    r = client.post("/api/timing/evaluate", json=body)
    assert r.status_code == 200, r.text
    perf = r.json().get("performance") or {}
    assert perf.get("available") is True, perf
    assert perf.get("execution_mode") == "T+1_open"
    assert "cost_profile" in perf
    assert perf.get("buy_hold_return") is not None
