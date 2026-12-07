# -*- coding: utf-8 -*-
"""v7.31 FR-A1：参数敏感性必须真实重跑，禁止线性缩放伪造。

覆盖 TC-A1-01~04。
"""
from backtest import (BacktestResult, attach_overfitting_analysis,
                      sensitivity_analysis)


def _result(total_return=10.0, days=40):
    rets = [0.002] * days
    return BacktestResult(strategy_id='s', start_date='', end_date='',
                          total_return=total_return, daily_returns=rets)


def test_tc_a1_03_without_evaluate_marks_unavailable():
    """未注入 evaluate → available=False + 原因，不再伪造。"""
    r = _result()
    attach_overfitting_analysis(r)
    ps = r.parameter_sensitivity
    assert ps['available'] is False
    assert ps['variants'] == {}
    assert ps['spread_ratio'] is None
    assert ps['legacy_linear_approximation'] is False
    assert '不再用线性缩放伪造' in ps['reason']


def test_tc_a1_01_evaluate_called_per_point():
    """每个扰动点调用一次真实评估函数。"""
    calls = []

    def evaluate(pct):
        calls.append(pct)
        return 10.0 + pct * 30.0

    r = _result()
    attach_overfitting_analysis(r, evaluate=evaluate)
    assert len(calls) == 4
    assert sorted(calls) == [-0.2, -0.1, 0.1, 0.2]
    assert r.parameter_sensitivity['available'] is True


def test_tc_a1_02_spread_not_constant_04():
    """真实扰动下 spread_ratio 不再恒为 0.4。"""
    def evaluate(pct):
        # 非线性、非对称响应：正扰动衰减更快
        return 10.0 - 40.0 * (pct ** 2) - 5.0 * pct

    r = _result()
    attach_overfitting_analysis(r, evaluate=evaluate)
    spread = r.parameter_sensitivity['spread_ratio']
    assert spread is not None
    assert abs(spread - 0.4) > 0.05


def test_tc_a1_03_none_variant_not_zero():
    """某扰动点不可用时返回 None，不补 0。"""
    def evaluate(pct):
        return None if pct > 0 else 5.0

    r = _result()
    attach_overfitting_analysis(r, evaluate=evaluate)
    variants = r.parameter_sensitivity['variants']
    assert variants[0.1] is None and variants[0.2] is None
    assert variants[-0.1] == 5.0


def test_sensitivity_analysis_ignores_none_values():
    """sensitivity_analysis 的极差只用非 None 值。"""
    out = sensitivity_analysis(10.0, lambda p: None if p > 0 else 8.0)
    assert out['min'] == 8.0 and out['max'] == 8.0
    assert out['spread_ratio'] == 0.0
