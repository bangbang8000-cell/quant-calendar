# -*- coding: utf-8 -*-
"""v7.31 FR-A11：结果带引擎/口径版本，历史双轨可区分。

覆盖 TC-A11-01。
"""
from backtest import BacktestEngine, BacktestResult


def test_tc_a11_01_summary_exposes_versions():
    r = BacktestResult(strategy_id='s', start_date='', end_date='',
                       engine_version='7.31.0', caliber_version='7.31')
    summary = BacktestEngine().get_backtest_summary(r)
    assert summary['engine_version'] == '7.31.0'
    assert summary['caliber_version'] == '7.31'


def test_tc_a11_01_history_persists_versions(monkeypatch):
    import backtest_history_store as hs

    captured = {}

    def fake_save(record):
        captured.update(record)
        return 'exp_1'

    monkeypatch.setattr('research_store.save_experiment', fake_save)
    ok = hs.save_backtest_result(
        'multi_factor',
        {'engine_version': '7.31.0', 'caliber_version': '7.31'})
    assert ok is True
    assert captured['params']['engine_version'] == '7.31.0'
    assert captured['params']['caliber_version'] == '7.31'
    assert captured['summary']['caliber_version'] == '7.31'
