# -*- coding: utf-8 -*-
"""v7.31 FR-A3 / FR-A9：多窗口未来收益用 shift(-N)；IC 统计升级。

覆盖 TC-A3-01~03、TC-A9-01~03。
"""
import pandas as pd

from factor_ic import (build_detail_panels, evaluate_ic_series, fdr_reject,
                       multiple_testing_warning)


def _price_panel():
    dates = [f'd{i}' for i in range(6)]
    prices = pd.DataFrame({'a': [10.0, 11.0, 12.0, 13.0, 14.0, 15.0]}, index=dates)
    factor = pd.DataFrame({'a': [1.0] * 6}, index=dates)
    returns = prices.pct_change()
    return prices, factor, returns


def _multi_symbol_panel():
    """两只股票才能算横截面 IC。"""
    dates = [f'd{i}' for i in range(10)]
    prices = pd.DataFrame(
        {'a': [10, 11, 12, 13, 14, 15, 16, 17, 18, 19],
         'b': [10, 10, 11, 11, 12, 12, 13, 13, 14, 14]}, index=dates,
        dtype=float)
    factor = pd.DataFrame({'a': [2.0] * 10, 'b': [1.0] * 10}, index=dates)
    returns = prices.pct_change()
    return prices, factor, returns


# ---------- FR-A3 ----------

def test_tc_a3_01_n5_is_price_shift_not_multiplied():
    prices, factor, returns = _price_panel()
    out = build_detail_panels(factor, returns, n_layers=2,
                              windows=('n1', 'n5'), prices_df=prices)
    fr = out['ic_panel'][0]['stocks'][0]['future_return']
    assert abs(fr['n5'] - 0.5) < 1e-9          # P[d5]/P[d0]-1 = 1.5-1
    assert out['multi_window_supported'] is True


def test_tc_a3_02_no_multiply_fallback():
    """未传 prices 时只保留 n1，n5 为 None，绝不 rt*5。"""
    prices, factor, returns = _price_panel()
    out = build_detail_panels(factor, returns, n_layers=2, windows=('n1', 'n5'))
    fr0 = out['ic_panel'][0]['stocks'][0]['future_return']
    assert fr0['n5'] is None          # 首日 n1 本身为 NaN，n5 更不得伪造
    fr1 = out['ic_panel'][1]['stocks'][0]['future_return']
    assert fr1['n1'] is not None
    assert fr1['n5'] is None
    assert out['multi_window_supported'] is False


def test_tc_a3_03_decay_not_strict_linear():
    """真实多窗口下 IC 可计算，且不再用 rt*w 近似。"""
    prices, factor, returns = _multi_symbol_panel()
    out = build_detail_panels(factor, returns, n_layers=2,
                              windows=('n1', 'n3', 'n5'), prices_df=prices)
    windows = out['decay_report']['windows']
    assert len(windows) == 3
    assert any(w['ic_mean'] is not None for w in windows)


# ---------- FR-A9 ----------

def test_tc_a9_01_ic_precision_at_least_4dp():
    ics = [0.0312, 0.0321, 0.0287, 0.0334, 0.0305] * 6
    ev = evaluate_ic_series(ics)
    assert ev['ic_mean'] == round(ev['ic_mean'], 4)
    assert ev['ic_mean'] != round(ev['ic_mean'], 2)


def test_tc_a9_02_newey_west_differs_from_naive():
    # 强自相关序列：naive t 与 NW t 不应相同
    ics = [0.001 * i for i in range(1, 41)]
    ev = evaluate_ic_series(ics)
    assert ev['ic_t_stat_nw'] != ev['ic_t_stat_naive']
    assert ev['nw_lags'] >= 1


def test_tc_a9_03_bonferroni_uses_normal_quantile():
    w = multiple_testing_warning(10, [3.0] * 10)
    # α = 0.05/10 = 0.005 → 双尾 z ≈ 2.8076
    assert abs(w['t_crit'] - 2.8076) < 0.01
    assert w['t_crit'] != 1.96


def test_tc_a9_03_fdr_reject_and_threshold():
    out = fdr_reject([0.001, 0.02, 0.5], alpha=0.05)
    assert out[0]['reject'] is True
    assert out[2]['reject'] is False
    assert all('threshold' in x for x in out)
