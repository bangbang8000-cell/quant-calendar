# -*- coding: utf-8 -*-
"""v7.31 FR-C3：DSR / PBO(CSCV) / Bootstrap 可信度审计。

覆盖 TC-C3-01~02 的计算部分。
"""
import numpy as np

from credibility_audit import (bootstrap_ci, build_audit_report,
                               deflated_sharpe_ratio, pbo_cscv)


def test_tc_c3_01_dsr_strong_strategy_passes():
    rng = np.random.default_rng(1)
    rets = rng.normal(0.0015, 0.01, 600)
    out = deflated_sharpe_ratio(rets, n_trials=1)
    assert out['dsr'] is not None
    assert out['dsr'] >= 0.95
    assert out['pass'] is True


def test_tc_c3_01_dsr_noise_fails_after_many_trials():
    rng = np.random.default_rng(2)
    rets = rng.normal(0.0, 0.01, 600)
    out = deflated_sharpe_ratio(rets, n_trials=100)
    assert out['dsr'] is not None
    assert out['dsr'] < 0.95


def test_tc_c3_02_pbo_noise_not_low():
    rng = np.random.default_rng(3)
    mat = rng.normal(0.0, 0.01, (400, 8))
    out = pbo_cscv(mat, n_blocks=10)
    assert out['pbo'] is not None
    assert out['pbo'] >= 0.3


def test_tc_c3_02_pbo_real_edge_low():
    rng = np.random.default_rng(4)
    good = rng.normal(0.0020, 0.010, 400)
    bad = rng.normal(0.0000, 0.010, 400)
    out = pbo_cscv(np.column_stack([good, bad]), n_blocks=10)
    assert out['pbo'] is not None
    assert out['pbo'] <= 0.5


def test_tc_c3_01_bootstrap_interval_ordered():
    rng = np.random.default_rng(5)
    rets = rng.normal(0.0005, 0.01, 300)
    out = bootstrap_ci(rets, n_boot=200)
    lo, hi = out['annual_return']
    assert lo <= hi
    dlo, dhi = out['max_drawdown']
    assert dlo <= dhi <= 0


def test_tc_c3_01_report_structure():
    rng = np.random.default_rng(6)
    rets = rng.normal(0.001, 0.01, 300)
    mat = rng.normal(0.0, 0.01, (300, 4))
    rep = build_audit_report(rets, n_trials=10, returns_matrix=mat)
    for key in ('dsr', 'pbo', 'bootstrap', 'overall_pass', 'note'):
        assert key in rep
    assert rep['pbo']['n_blocks'] == 10
