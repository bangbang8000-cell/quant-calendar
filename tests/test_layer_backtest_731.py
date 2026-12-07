# -*- coding: utf-8 -*-
"""v7.31 FR-A2：分层回测 = 每期横截面等权 → 期序列复利。

覆盖 TC-A2-01~03。
"""
import pandas as pd

from strategy_sdk.factor_engine import layer_backtest


def _panel():
    dates = ['d1', 'd2', 'd3']
    symbols = ['a', 'b', 'c']
    # 因子：a 最高、c 最低；3 层时每层 1 只
    fv = pd.DataFrame({'a': [3.0, 3.0, 3.0],
                       'b': [2.0, 2.0, 2.0],
                       'c': [1.0, 1.0, 1.0]}, index=dates)
    rtn = pd.DataFrame({'a': [0.10, 0.10, 0.10],
                        'b': [0.00, 0.00, 0.00],
                        'c': [-0.10, -0.10, -0.10]}, index=dates)
    return fv, rtn


def test_tc_a2_01_equal_weight_period_then_compound():
    """顶层 3 期各 +10% → 1.1^3-1 = 33.1%；底层 -27.1%。"""
    fv, rtn = _panel()
    out = layer_backtest(fv, rtn, n_layers=3)
    assert len(out['layers']) == 3
    assert abs(out['layers'][2]['return'] - 33.1) < 0.05
    assert abs(out['layers'][0]['return'] + 27.1) < 0.05


def test_tc_a2_01_not_long_series_concatenation():
    """旧实现会把 3 只股票 × 3 期收益串成 9 个连乘，新实现每层只有 3 期。"""
    fv, rtn = _panel()
    out = layer_backtest(fv, rtn, n_layers=3)
    for ly in out['layers']:
        assert ly['periods'] == 3


def test_tc_a2_03_period_returns_reproducible():
    """layer_period_returns 可复核：每个日期每层都有值。"""
    fv, rtn = _panel()
    out = layer_backtest(fv, rtn, n_layers=3)
    assert len(out['layer_period_returns']) == 3
    first = out['layer_period_returns'][0]
    assert first['date'] == 'd1'
    assert abs(first['layers'][3] - 10.0) < 1e-6   # a: +10%
    assert abs(first['layers'][1] + 10.0) < 1e-6   # c: -10%


def test_tc_a2_02_monotonic_requires_direction_and_trend():
    """顶层累计高于底层且趋势一致 → monotonic=True。"""
    fv, rtn = _panel()
    out = layer_backtest(fv, rtn, n_layers=3)
    assert out['monotonic'] is True
    assert out['spearman'] is not None and out['spearman'] >= 0.8


def test_tc_a2_02_non_monotonic_when_reversed():
    """收益方向反转 → monotonic=False。"""
    fv, _ = _panel()
    rtn = pd.DataFrame({'a': [-0.10, -0.10, -0.10],
                        'b': [0.00, 0.00, 0.00],
                        'c': [0.10, 0.10, 0.10]},
                       index=['d1', 'd2', 'd3'])
    out = layer_backtest(fv, rtn, n_layers=3)
    assert out['monotonic'] is False
    assert out['spread'] < 0
