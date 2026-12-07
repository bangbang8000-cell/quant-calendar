# -*- coding: utf-8 -*-
"""v7.31 FR-C4：研究结论句（可判定、可追溯、不乐观外推）。

覆盖 TC-C4-01~04：
  - 达标 → 可用
  - 单项不达标 → 观察（不得判死）
  - 多项不达标 → 不可用
  - 证据缺失 → 不足以判定（绝不给乐观结论）
  - 回测：DSR 未过 → 不可用，即使收益为正
"""
from research_conclusion import backtest_conclusion, factor_conclusion


def _ic(**kw):
    base = {'count': 120, 'ic_mean': 0.045, 'icir': 0.82, 'win_rate': 0.62, 'grade': '有效'}
    base.update(kw)
    return base


def test_tc_c4_01_all_pass_is_usable():
    out = factor_conclusion(_ic())
    assert out['level'] == '可用'
    assert 'IC 均值' in out['headline']
    assert out['missing'] == []
    assert all(c['passed'] is not None for c in out['criterions'])


def test_tc_c4_02_single_fail_is_watch():
    out = factor_conclusion(_ic(icir=0.2))
    assert out['level'] == '观察'
    assert 'ICIR' in out['headline']
    # 观察不是判死：结论里必须仍给出可用场景
    assert '辅助' in out['headline'] or '观察' in out['headline']


def test_tc_c4_03_multi_fail_is_unusable():
    out = factor_conclusion(_ic(ic_mean=0.005, icir=0.1, win_rate=0.48))
    assert out['level'] == '不可用'
    assert '停用' in out['headline']


def test_tc_c4_04_missing_evidence_never_optimistic():
    out = factor_conclusion({})
    assert out['level'] == '不足以判定'
    assert out['missing']
    assert '不足以' in out['headline'] or '不足' in out['headline']


def test_tc_c4_04_small_sample_blocks_conclusion():
    out = factor_conclusion(_ic(count=5))
    assert out['level'] == '不足以判定'
    assert any('样本' in m for m in out['missing'])


def test_tc_c4_05_layer_and_cost_added_as_evidence():
    out = factor_conclusion(_ic(), layer_result={'monotonic': True, 'spread': 0.12},
                            detail={'turnover': {'cost_drag_pct': 2.5}})
    names = [c['name'] for c in out['criterions']]
    assert '分层单调性' in names
    assert '分层多空价差' in names
    assert '年化成本拖累' in names
    assert out['level'] == '可用'


def test_tc_c4_06_backtest_without_dsr_is_inconclusive():
    out = backtest_conclusion({'total_return': 0.35, 'sharpe_ratio': 1.8, 'max_drawdown': -0.12})
    assert out['level'] == '不足以判定'
    assert any('DSR' in m for m in out['missing'])


def test_tc_c4_07_backtest_low_dsr_is_unusable_despite_profit():
    out = backtest_conclusion(
        {'total_return': 0.35, 'sharpe_ratio': 1.8, 'max_drawdown': -0.12},
        {'dsr': {'dsr': 0.62, 'sr0': 0.85}, 'pbo': {'pbo': 0.3}})
    assert out['level'] == '不可用'
    assert 'DSR' in out['headline']


def test_tc_c4_08_backtest_all_pass_is_usable():
    out = backtest_conclusion(
        {'total_return': 0.30, 'sharpe_ratio': 1.4, 'max_drawdown': -0.15},
        {'dsr': {'dsr': 0.97, 'sr0': 0.2}, 'pbo': {'pbo': 0.2}})
    assert out['level'] == '可用'
    assert '可信度检验' in out['headline']


def test_tc_c4_09_high_drawdown_is_watch_not_usable():
    out = backtest_conclusion(
        {'total_return': 0.55, 'sharpe_ratio': 1.5, 'max_drawdown': -0.45},
        {'dsr': {'dsr': 0.97, 'sr0': 0.2}})
    assert out['level'] == '观察'
    assert '最大回撤' in out['headline']
