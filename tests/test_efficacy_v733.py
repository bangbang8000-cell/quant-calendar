#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.33 雷达×回测效能联动用例（FR-5 / FR-6）

分三层断言，避免"用真实行情跑一遍看数字"这种不可复现的测法：

1. **判定层**：``_verdict`` 是纯函数，四个分支逐个钉死（含"0 笔成交 ≠ 无效"）；
2. **装配层**：``compute_symbols`` 的聚合、缓存、单格失败不阻塞整表；
3. **接口层**：``/api/timing/efficacy`` 字段齐全、未知策略 404、空池 422。
"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'backend'))

from timing import efficacy  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_cache():
    efficacy.clear_cache()
    yield
    efficacy.clear_cache()


def _bars(n=320, seed=5):
    rng = np.random.default_rng(seed)
    closes = 10 + np.cumsum(rng.normal(0.01, 0.16, n))
    closes = np.maximum(closes, 1.0)
    dates = pd.bdate_range('2025-01-02', periods=n).strftime('%Y-%m-%d')
    return pd.DataFrame({
        'date': dates, 'open': closes, 'high': closes * 1.012,
        'low': closes * 0.988, 'close': closes,
        'volume': rng.integers(500_000, 2_000_000, n),
    })


# ─── 1. 判定层 ─────────────────────────────────────────────

def test_tc_5_1_verdict_effective():
    v = efficacy._verdict(5.0, trades=10, days=250)
    assert v['verdict'] == 'effective'


def test_tc_5_2_verdict_ineffective():
    assert efficacy._verdict(-6.0, trades=10, days=250)['verdict'] == 'ineffective'


def test_tc_5_3_verdict_neutral_band():
    assert efficacy._verdict(0.4, trades=10, days=250)['verdict'] == 'neutral'


def test_tc_5_4_zero_trades_is_untested_not_ineffective():
    """0 笔成交意味着"没被检验"，不是"策略无效"——这是最容易写错的判定。"""
    v = efficacy._verdict(0.0, trades=0, days=250)
    assert v['verdict'] == 'insufficient'
    assert '没被检验' in v['reason']


def test_tc_5_5_short_sample_is_insufficient():
    v = efficacy._verdict(9.9, trades=20, days=60)
    assert v['verdict'] == 'insufficient'


# ─── 2. 装配层 ─────────────────────────────────────────────

def test_tc_6_1_compute_cell_uses_engine_and_returns_baseline():
    """单格必须带买入持有基准，否则"超额"无从谈起"""
    cell = efficacy.compute_cell(_bars(), 'bollinger', '600519.SH', months=12)
    assert cell['available'] is True, cell
    for k in ('total_return', 'buy_hold_return', 'excess_return', 'trade_count',
              'max_drawdown', 'verdict', 'start', 'end'):
        assert k in cell
    assert cell['verdict'] in ('effective', 'neutral', 'ineffective', 'insufficient')


def test_tc_6_1b_window_length_matches_months_not_full_range():
    """回归：日期格式不一致会让窗口过滤**静默失效**。

    行情源给 ``YYYYMMDD``，而 ``str(Timestamp)`` 给 ``YYYY-MM-DD``；
    ``'20250425' >= '2025-12-08'`` 为 True（'0' > '-'），于是"近 12 个月"实际
    返回了 19 个月且不报错。这里用 3 年数据 + 12 个月窗口，断言天数落在一年附近。
    """
    df = _bars(n=750, seed=21)
    cell = efficacy.compute_cell(df, 'bollinger', '600519.SH', months=12)
    assert cell['available'] is True, cell
    assert 200 <= cell['days'] <= 300, cell['days']
    assert cell['start'] < cell['end']


def test_tc_6_2_compute_symbols_aggregates_by_sid():
    df = _bars(seed=9)
    res = efficacy.compute_symbols(['A.SH', 'B.SH'], ['bollinger', 'rsi'],
                                   months=12, resolver=lambda s: (df, 'test'))
    assert len(res['cells']) == 4
    assert set(res['by_sid']) == {'bollinger', 'rsi'}
    for sid, agg in res['by_sid'].items():
        assert agg['evaluated'] == 2
        assert agg['effective'] + agg['ineffective'] + agg['neutral'] + agg['insufficient'] == 2
    assert res['gate_thresholds']['effective_excess'] == efficacy.EFFECTIVE_EXCESS


def test_tc_6_3_compute_symbols_cache_hits():
    df = _bars(seed=11)
    resolver = lambda s: (df, 'test')  # noqa: E731
    first = efficacy.compute_symbols(['C.SH'], ['bollinger'], resolver=resolver)
    second = efficacy.compute_symbols(['C.SH'], ['bollinger'], resolver=resolver)
    assert first['cells'][0].get('cached') is None
    assert second['cells'][0].get('cached') is True


def test_tc_6_4_one_bad_symbol_does_not_break_table():
    df = _bars(seed=13)

    def resolver(sym):
        if sym == 'BAD.SH':
            raise RuntimeError('取数炸了')
        return df, 'test'

    res = efficacy.compute_symbols(['OK.SH', 'BAD.SH'], ['bollinger'],
                                   resolver=resolver)
    assert len(res['cells']) == 2
    bad = [c for c in res['cells'] if c['symbol'] == 'BAD.SH'][0]
    assert bad['available'] is False and '取数失败' in bad['reason']
    assert res['by_sid']['bollinger']['evaluated'] == 1


def test_tc_6_5_requires_resolver():
    with pytest.raises(ValueError):
        efficacy.compute_symbols(['X.SH'], ['rsi'])


# ─── 3. 接口层 ─────────────────────────────────────────────

@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from main_new import app
    from auth import create_access_token
    token = create_access_token({"sub": "admin", "role": "admin"})
    c = TestClient(app)
    c.headers.update({"Authorization": "Bearer " + token})
    return c


@pytest.fixture()
def _stub_bars(monkeypatch):
    from api.v1 import timing_api
    df = _bars(seed=17)
    monkeypatch.setattr(timing_api, '_resolve_bars',
                        lambda payload: (df.copy(), 'realtime'))
    return df


def test_tc_7_1_efficacy_endpoint_returns_cells(client, _stub_bars):
    r = client.post('/api/timing/efficacy',
                    json={'symbols': ['600519.SH'], 'sids': ['bollinger', 'rsi'],
                          'months': 12})
    assert r.status_code == 200, r.text
    j = r.json()
    assert len(j['cells']) == 2
    assert set(j['by_sid']) == {'bollinger', 'rsi'}
    assert j['gate_thresholds']['min_days'] == efficacy.MIN_DAYS
    assert j['overlay_only'] is True
    cell = j['cells'][0]
    assert cell['name'] == '600519.SH' or cell['name']


def test_tc_7_2_efficacy_endpoint_rejects_unknown_sid(client, _stub_bars):
    r = client.post('/api/timing/efficacy',
                    json={'symbols': ['600519.SH'], 'sids': ['no_such']})
    assert r.status_code == 404


def test_tc_7_3_efficacy_endpoint_clamps_months(client, _stub_bars):
    """months 夹在 1~36，不能让人传 9999 把服务器拖死"""
    r = client.post('/api/timing/efficacy',
                    json={'symbols': ['600519.SH'], 'sids': ['rsi'], 'months': 9999})
    assert r.status_code == 200, r.text
    assert r.json()['months'] == 36


def test_tc_7_4_matrix_endpoint_unchanged_contract(client, _stub_bars):
    """加了效能接口，矩阵的 Overlay 契约不能被顺手改掉"""
    r = client.post('/api/timing/matrix', json={'symbols': ['600519.SH'],
                                                'sids': ['rsi', 'bollinger']})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j['holdings_matrix'] is None
    assert j['overlay_only'] is True
    row = j['rows'][0]
    assert set(row['signals']) == {'rsi', 'bollinger'}


# ─── 4. 前端接线（源码级断言，与既有 test_frontend_* 同风格） ───

def _read(rel):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, rel), encoding='utf-8') as f:
        return f.read()


def test_tc_8_1_radar_calls_efficacy_endpoint():
    src = _read('frontend/js/components/overlay-radar.js')
    assert '/api/timing/efficacy' in src
    assert 'renderMode' in src and '近12个月效能' in src


def test_tc_8_2_radar_shows_excess_not_only_action():
    src = _read('frontend/js/components/overlay-radar.js')
    # 单元格必须能渲染超额（pp），否则"效能模式"只是换个说法
    assert 'excess_return' in src
    assert 'fmtPP' in src


def test_tc_8_3_radar_declares_gate_thresholds_in_ui():
    """门槛必须写在页面上，不能让用户猜"有效"是几个点"""
    src = _read('frontend/js/components/overlay-radar.js')
    assert '+3pp' in src and '4 笔' in src


def test_tc_8_4_eff_badge_style_exists():
    """类名走语义前缀：design_system 门禁对 `.qc7xx-*` 版本前缀类有数量预算，
    新增带版本的类会直接把 test_design_system_729 打红。"""
    css = _read('frontend/css/components.css')
    assert '.qc-timing-eff-badge' in css
    assert '.qc711-eff-badge' not in css
