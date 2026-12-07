# -*- coding: utf-8 -*-
"""v7.31 FR-A4/A5/A6/A7/A8/A10：基准、撮合约束、成本、日期、指标、幸存者。

覆盖 TC-A4-01~03、TC-A5-01~03、TC-A6-01、TC-A7-01、TC-A8-01~02、TC-A10-01。
"""
import statistics

from backtest import _resolve_end_date, _resolve_start_date, compute_period_metrics
from backtest_execution import (ExecutionConfig, limit_pct, run_execution)
from benchmark import attach_benchmark, compare_with_benchmark
from survivorship import coverage


def _bars(close2=10.5, suspended=False, source='pit'):
    return {'600000.SH': {
        '20260105': {'open': 10, 'close': 10, 'high': 10, 'low': 10,
                     'prev_close': 10, 'constraint_source': source},
        '20260106': {'open': 10, 'close': close2, 'high': max(10.6, close2),
                     'low': 9.9, 'prev_close': 10, 'suspended': suspended,
                     'constraint_source': source},
    }}


# ---------- FR-A4 ----------

def test_tc_a4_01_attach_benchmark_first_return_not_huge():
    result = {'equity_curve': [{'equity': 1000000.0},
                               {'equity': 1010000.0},
                               {'equity': 1020000.0}]}
    out = attach_benchmark(result, [0.001, 0.001, 0.001])
    excess = out['benchmark']['excess_total']
    assert excess is not None
    assert abs(excess) < 1.0          # 旧实现会得到 999999 量级


def test_tc_a4_03_benchmark_annual_is_compound():
    cmp = compare_with_benchmark([0.001] * 252, [0.001] * 252)
    assert abs(cmp['benchmark_annual'] - cmp['benchmark_total']) < 1e-6
    half = compare_with_benchmark([0.001] * 126, [0.001] * 126)
    assert half['benchmark_annual'] > half['benchmark_total']


def test_tc_a4_02_date_join_not_positional():
    s = [0.01, 0.02, 0.03]
    b = [0.99, 0.01, 0.02, 0.03]
    cmp = compare_with_benchmark(
        s, b, strat_dates=['d2', 'd3', 'd4'],
        bench_dates=['d1', 'd2', 'd3', 'd4'])
    assert cmp['benchmark_total'] < 0.1    # 0.99 那个错位值未参与


# ---------- FR-A5 ----------

def test_tc_a5_02_st_limit_pct():
    assert limit_pct('600000.SH', is_st=True) == 0.05
    assert limit_pct('300001.SZ') == 0.20
    assert limit_pct('830001.BJ') == 0.30


def test_tc_a5_01_suspended_blocks_buy():
    r = run_execution({'20260105': {'600000.SH': 1.0}},
                      _bars(suspended=True))
    assert all(t['side'] != 'buy' for t in r.trades)
    assert r.constraint_coverage == 1.0


def test_tc_a5_03_unknown_constraints_warn():
    r = run_execution({'20260105': {'600000.SH': 1.0}},
                      _bars(source='unknown'))
    assert r.constraint_coverage == 0.0
    assert any('PIT' in w for w in r.warnings)


# ---------- FR-A6 ----------

def test_tc_a6_01_cost_levels_change_result():
    signals = {'20260105': {'600000.SH': 1.0}}
    low = run_execution(signals, _bars(), ExecutionConfig(
        initial_capital=100000, commission_rate=0.0, slippage=0.0,
        stamp_duty_rate=0.0, impact=0.0, min_commission=0.0))
    high = run_execution(signals, _bars(), ExecutionConfig(
        initial_capital=100000, commission_rate=0.01, slippage=0.01,
        stamp_duty_rate=0.005, impact=0.005, min_commission=5.0))
    assert low.metrics['total_return'] > high.metrics['total_return']


# ---------- FR-A7 ----------

def test_tc_a7_01_bisect_resolve():
    dates = ['2026-01-05', '2026-01-06', '2026-01-07']
    assert _resolve_start_date('2026-01-06', dates) == '2026-01-06'
    assert _resolve_start_date('2026-01-05 09:30', dates) == '2026-01-05'
    assert _resolve_start_date('2026-02-01', dates) is None
    assert _resolve_end_date('2026-01-06', dates) == '2026-01-06'
    assert _resolve_end_date('2026-01-01', dates) is None


# ---------- FR-A8 ----------

def test_tc_a8_01_sharpe_uses_arithmetic_mean():
    rets = [0.10, -0.09] * 10
    m = compute_period_metrics(rets)
    mean = statistics.fmean(rets)
    std = statistics.pstdev(rets)
    expected = (mean - 0.03 / 252) / std * (252 ** 0.5)
    assert abs(m['sharpe_ratio'] - round(expected, 2)) < 0.01
    # 旧口径 total/n 会显著低估
    total = 1.0
    for r in rets:
        total *= (1 + r)
    old_sharpe = ((total - 1) / len(rets) - 0.03 / 252) / std * (252 ** 0.5)
    assert abs(m['sharpe_ratio'] - round(old_sharpe, 2)) > 0.01


def test_tc_a8_02_sortino_present():
    m = compute_period_metrics([0.10, -0.09] * 10)
    assert 'sortino_ratio' in m
    assert m['sortino_ratio'] != 0.0


# ---------- FR-A10 ----------

def test_tc_a10_01_coverage_disclosed():
    c = coverage(5577)
    assert c['registry_count'] == 8
    assert c['coverage'] < 0.8
    assert c['governed'] is False
    assert '部分治理' in c['note']
    assert '已治理' not in c['note']


def test_tc_a10_01_coverage_unknown_is_honest():
    c = coverage(None)
    assert c['coverage'] is None
    assert '未知' in c['note']
