#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.32 FR-2/FR-3（TC-732-2-* / TC-732-3-*）: 涨跌停约束与覆盖率诚实化

背景（EVAL-7.32 §3.11）: 撮合层的涨跌停判断代码写了也测了，但生产路径
``panel_to_returns_and_prices`` 只产出 OHLC 四字段 → ``_bar_limits`` 恒返回
(None, None) → **一字涨停照样买入**；同时覆盖率因为字段"值为 None"漏计成 1.0，
对外宣称"所有约束都校验过了"。本文件同时锁"拦得住"和"不谎报"两件事。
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

from backtest_execution import (ExecutionConfig, _bar_limits, _constraint_unknown,
                                limit_pct, panel_to_returns_and_prices,
                                run_execution)


def _panel(codes, rows):
    """rows: [(date, code, open, close, high, low)] → MultiIndex 面板"""
    idx = pd.MultiIndex.from_tuples([(d, c) for d, c, *_ in rows], names=["date", "symbol"])
    df = pd.DataFrame([{"open": o, "close": cl, "high": h, "low": lo}
                       for _, _, o, cl, h, lo in rows], index=idx)
    return df


# ─── TC-732-2-1 一字涨停不可买 ───────────────────────────


def test_tc_2_1_one_word_limit_up_blocks_buy():
    """前收 100 → 次日一字涨停 110；面板路径必须拒买且记 rejected"""
    panel = _panel(None, [
        ("20260105", "600519.SH", 100.0, 100.0, 100.5, 99.5),
        ("20260106", "600519.SH", 110.0, 110.0, 110.0, 110.0),
        ("20260107", "600519.SH", 112.0, 112.0, 113.0, 111.0),
    ])
    _, prices = panel_to_returns_and_prices(panel)
    bar = prices["600519.SH"]["20260106"]
    assert bar["limit_up"] == pytest.approx(110.0)
    assert bar["prev_close"] == pytest.approx(100.0)

    res = run_execution({"20260105": {"600519.SH": 1.0}}, prices,
                        ExecutionConfig(initial_capital=1_000_000))
    # 一字涨停当日不得成交（顺延到下一可成交日才是设计行为）
    assert not [t for t in res.trades if t["side"] == "buy" and t["date"] == "20260106"], \
        "一字涨停当日不应成交"
    # 顺延后若成交，成交价必须是 112（次日开盘），不能是涨停价 110
    later = [t for t in res.trades if t["side"] == "buy"]
    if later:
        assert later[0]["price"] == pytest.approx(112.0)


# ─── TC-732-2-2 一字跌停不可卖 ───────────────────────────


def test_tc_2_2_one_word_limit_down_blocks_sell():
    """持仓后次日一字跌停 → 卖出被拒（顺延），不能装作卖掉"""
    panel = _panel(None, [
        ("20260105", "600519.SH", 100.0, 100.0, 100.5, 99.5),
        ("20260106", "600519.SH", 100.0, 100.0, 100.5, 99.5),
        ("20260107", "600519.SH", 90.0, 90.0, 90.0, 90.0),
        ("20260108", "600519.SH", 91.0, 91.0, 92.0, 90.5),
    ])
    _, prices = panel_to_returns_and_prices(panel)
    assert prices["600519.SH"]["20260107"]["limit_down"] == pytest.approx(90.0)
    sig = {"20260105": {"600519.SH": 1.0}, "20260106": {"600519.SH": 0.0}}
    res = run_execution(sig, prices, ExecutionConfig(initial_capital=1_000_000))
    sells = [t for t in res.trades if t["side"] == "sell"]
    assert not [t for t in sells if t["date"] == "20260107"], "跌停日不应卖出"
    # 延后卖出必须按真实开盘价 91 成交，不能假装以跌停价 90 卖掉
    if sells:
        assert sells[0]["price"] == pytest.approx(91.0)


# ─── TC-732-2-3 正常开盘不误拦 ───────────────────────────


def test_tc_2_3_normal_open_not_blocked():
    panel = _panel(None, [
        ("20260105", "600519.SH", 100.0, 100.0, 100.5, 99.5),
        ("20260106", "600519.SH", 101.0, 102.0, 102.5, 100.5),
        ("20260107", "600519.SH", 103.0, 103.5, 104.0, 102.0),
    ])
    _, prices = panel_to_returns_and_prices(panel)
    res = run_execution({"20260105": {"600519.SH": 1.0}}, prices,
                        ExecutionConfig(initial_capital=1_000_000))
    assert [t for t in res.trades if t["side"] == "buy"], "正常开盘应成交"


# ─── TC-732-2-4 板块幅度正确 ─────────────────────────────


@pytest.mark.parametrize("code,is_st,expect", [
    ("600519.SH", False, 0.10),   # 主板
    ("300750.SZ", False, 0.20),   # 创业板
    ("688981.SH", False, 0.20),   # 科创板
    ("430047.BJ", False, 0.30),   # 北交所
    ("600519.SH", True, 0.05),    # ST
])
def test_tc_2_4_limit_pct_by_board(code, is_st, expect):
    assert limit_pct(code, is_st) == pytest.approx(expect)


def test_tc_2_4_bar_limits_use_prev_close_and_st():
    bar = {"prev_close": 10.0, "is_st": True}
    up, down = _bar_limits("600519.SH", bar)
    assert up == pytest.approx(10.5) and down == pytest.approx(9.5)


# ─── TC-732-2-5 停牌顺延与放弃 ───────────────────────────


def test_tc_2_5_suspension_deferred_then_abandoned():
    """连续 6 日缺 bar → 前 5 日顺延，第 6 日放弃并记 rejected"""
    dates = ["20260105", "20260106", "20260107", "20260108", "20260109",
             "20260112", "20260113", "20260114"]
    prices = {"600519.SH": {}}
    for i, d in enumerate(dates):
        if i == 0 or i >= 7:      # 中间 6 个交易日无 bar（停牌）
            px = 100.0 + i
            prices["600519.SH"][d] = {"open": px, "close": px, "high": px,
                                      "low": px, "prev_close": px - 1,
                                      "constraint_source": "pit"}
    res = run_execution({"20260105": {"600519.SH": 1.0}}, prices,
                        ExecutionConfig(initial_capital=1_000_000),
                        trading_dates=dates)
    assert res.rejected, "连续 5 日无法成交后必须记 rejected"
    assert any("停牌" in (r.get("reason") or "") for r in res.rejected), res.rejected


# ─── TC-732-2-6 整手与资金不足 ───────────────────────────


def test_tc_2_6_lot_size_and_cash_limit():
    """资金不足一手 → 不成交；科创板 200 股整数倍"""
    panel = _panel(None, [
        ("20260105", "688981.SH", 1000.0, 1000.0, 1005.0, 995.0),
        ("20260106", "688981.SH", 1000.0, 1000.0, 1005.0, 995.0),
        ("20260107", "688981.SH", 1000.0, 1000.0, 1005.0, 995.0),
    ])
    _, prices = panel_to_returns_and_prices(panel)
    # 15 万资金 / 1000 元 = 150 股 → 不足科创板 200 股一手
    res = run_execution({"20260105": {"688981.SH": 1.0}}, prices,
                        ExecutionConfig(initial_capital=150_000))
    assert not [t for t in res.trades if t["side"] == "buy"]
    # 30 万 → 300 股，必须取整到 200 的倍数
    res2 = run_execution({"20260105": {"688981.SH": 1.0}}, prices,
                         ExecutionConfig(initial_capital=300_000))
    buys = [t for t in res2.trades if t["side"] == "buy"]
    assert buys and buys[0]["shares"] % 200 == 0, buys[:1]


# ─── TC-732-2-7 T+1 不可当日卖 ───────────────────────────


def test_tc_2_7_no_same_day_sell():
    panel = _panel(None, [
        ("20260105", "600519.SH", 100.0, 100.0, 100.5, 99.5),
        ("20260106", "600519.SH", 100.0, 110.0, 111.0, 99.0),
        ("20260107", "600519.SH", 111.0, 111.0, 112.0, 110.0),
    ])
    _, prices = panel_to_returns_and_prices(panel)
    # 06 日买入，06 日同日又要清仓 → 当日买入不可卖
    sig = {"20260105": {"600519.SH": 1.0}, "20260106": {"600519.SH": 0.0}}
    res = run_execution(sig, prices, ExecutionConfig(initial_capital=1_000_000))
    same_day = [t for t in res.trades if t["side"] == "sell" and t["date"] == "20260106"]
    assert not same_day, f"T+1 被违反: {same_day}"


# ─── TC-732-3-1 覆盖率不谎报 ─────────────────────────────


def test_tc_3_1_coverage_not_faked_on_panel_path():
    """面板路径首日无前收 → 覆盖率 < 1.0 且带"约束未知"warning"""
    panel = _panel(None, [
        ("20260105", "600519.SH", 100.0, 100.0, 100.5, 99.5),
        ("20260106", "600519.SH", 101.0, 102.0, 102.5, 100.5),
        ("20260107", "600519.SH", 103.0, 103.5, 104.0, 102.0),
    ])
    _, prices = panel_to_returns_and_prices(panel)
    res = run_execution({"20260105": {"600519.SH": 1.0}}, prices,
                        ExecutionConfig(initial_capital=1_000_000))
    assert res.constraint_coverage < 1.0
    assert any("约束未知" in w for w in res.warnings), res.warnings


def test_tc_3_1_constraint_unknown_treats_none_as_unknown():
    """字段"根本没写"必须算未知 —— v7.31 只认 =='unknown'，None 被漏计成已覆盖"""
    assert _constraint_unknown({"open": 10.0, "close": 10.0}) is True
    assert _constraint_unknown({}) is True
    # 有来源但没前收 → 涨跌停价仍算不出来，依然未知
    assert _constraint_unknown({"constraint_source": "pit"}) is True
    # 齐全 → 已知
    assert _constraint_unknown({"constraint_source": "pit", "prev_close": 10.0}) is False


# ─── TC-732-3-2 齐全字段覆盖率 = 1 ───────────────────────


def test_tc_3_2_full_pit_bars_coverage_one():
    prices = {"600519.SH": {
        d: {"open": 100.0, "close": 101.0, "high": 102.0, "low": 99.0,
            "prev_close": 100.0, "limit_up": 110.0, "limit_down": 90.0,
            "constraint_source": "pit", "suspended": False, "is_st": False}
        for d in ("20260105", "20260106", "20260107")}}
    res = run_execution({"20260105": {"600519.SH": 1.0}}, prices,
                        ExecutionConfig(initial_capital=1_000_000))
    assert res.constraint_coverage == 1.0
    assert not [w for w in res.warnings if "约束未知" in w]


# ─── TC-732-3-3 分母为 0 ────────────────────────────────


def test_tc_3_3_empty_bars_coverage_zero():
    """无 bar 时覆盖率是 0.0（未知），绝不能报 1.0"""
    res = run_execution({"20260105": {"600519.SH": 1.0}}, {},
                        ExecutionConfig(initial_capital=1_000_000))
    assert res.constraint_coverage == 0.0
    assert any("约束" in w for w in res.warnings), res.warnings


# ─── TC-732-3-4 门禁联动 ────────────────────────────────


def test_tc_3_4_credibility_flags_low_coverage():
    """覆盖率 <1 必须在可信度报告里出现软标记 + warning（但不当作致命错）"""
    from credibility_guard import evaluate_backtest_credibility
    rep = evaluate_backtest_credibility({
        "execution_mode": "T+1_open", "adjust_mode": "qfq",
        "annual_return": 12.0, "annual_return_anomaly": False, "total_days": 400,
        "constraint_coverage": 0.67, "warnings": [],
    })
    assert rep["checks"]["constraint_coverage_ok"] is False
    assert any("约束覆盖率" in w for w in rep["warnings"])
    assert rep["credible"] is True, "覆盖率低是披露项，不应单独阻断"


def test_tc_3_4_credibility_ok_when_coverage_full():
    from credibility_guard import evaluate_backtest_credibility
    rep = evaluate_backtest_credibility({
        "execution_mode": "T+1_open", "adjust_mode": "qfq",
        "annual_return": 12.0, "annual_return_anomaly": False, "total_days": 400,
        "constraint_coverage": 1.0, "warnings": [],
    })
    assert rep["checks"]["constraint_coverage_ok"] is True
    assert not [w for w in rep["warnings"] if "约束覆盖率" in w]
