# -*- coding: utf-8 -*-
"""v7.31 FR-C3：可信度审计 HTTP 契约。

覆盖 TC-C3-03：接口必须
  - 对合法收益序列返回 DSR/PBO/Bootstrap 三段结构；
  - 对非法输入返回 success=false 且给出可读原因（不抛 500、不伪造通过）；
  - 对样本不足显式说明，而不是返回 0 或空对象。
"""
import numpy as np
import pytest
from fastapi import FastAPI
from starlette.testclient import TestClient

from api.v1 import research as research_api


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(research_api.router, prefix='/api')
    with TestClient(app) as c:
        yield c


def _rets(n=400, mu=0.0015, sigma=0.01, seed=11):
    rng = np.random.default_rng(seed)
    return [float(x) for x in rng.normal(mu, sigma, n)]


def test_tc_c3_03_happy_path_returns_three_sections(client):
    payload = {'returns': _rets(), 'n_trials': 3}
    r = client.post('/api/research/credibility-audit', json=payload)
    assert r.status_code == 200
    d = r.json()
    assert d['success'] is True
    for key in ('dsr', 'pbo', 'bootstrap', 'overall_pass', 'note'):
        assert key in d
    assert d['dsr']['dsr'] is not None
    assert d['n_obs'] == 400
    assert d['n_trials'] == 3
    # 未提供矩阵时 PBO 必须显式为 None + 原因，不能静默当作通过
    assert d['pbo']['pbo'] is None
    assert d['pbo']['reason']


def test_tc_c3_03_more_trials_raises_bar(client):
    """试验次数越多，零假设门槛 SR₀ 越高，DSR 不得上升（多重检验惩罚生效）。

    注：DSR 是 [0,1] 概率且在高样本量下易饱和，故断言「不上升」而非「严格下降」；
    真正可判定的是 SR₀ 单调上升。
    """
    weak = _rets(n=250, mu=0.00035, sigma=0.01, seed=21)
    base = client.post('/api/research/credibility-audit',
                       json={'returns': weak, 'n_trials': 1}).json()
    many = client.post('/api/research/credibility-audit',
                       json={'returns': weak, 'n_trials': 500}).json()
    assert many['dsr']['sr0'] > base['dsr']['sr0']
    assert many['dsr']['dsr'] <= base['dsr']['dsr']


def test_tc_c3_03_pbo_when_matrix_supplied(client):
    rng = np.random.default_rng(12)
    mat = [[float(x) for x in row] for row in rng.normal(0.0, 0.01, (300, 6))]
    d = client.post('/api/research/credibility-audit',
                    json={'returns': _rets(), 'returns_matrix': mat}).json()
    assert d['success'] is True
    assert d['pbo']['pbo'] is not None
    assert 0.0 <= d['pbo']['pbo'] <= 1.0


@pytest.mark.parametrize('payload,needle', [
    ({'returns': 'not-a-list'}, 'returns'),
    ({'returns': [0.01, 'x']}, '非数值'),
    ({'returns': [0.01]}, '样本不足'),
])
def test_tc_c3_03_bad_input_is_explicit(client, payload, needle):
    r = client.post('/api/research/credibility-audit', json=payload)
    assert r.status_code == 200
    d = r.json()
    assert d['success'] is False
    assert needle in d['reason']


def test_tc_c3_03_short_sample_degrades_not_fakes(client):
    """样本 < 30 时 DSR/Bootstrap 必须给 None + 原因，绝不返回伪通过。"""
    d = client.post('/api/research/credibility-audit',
                    json={'returns': _rets(n=12)}).json()
    assert d['success'] is True
    assert d['dsr']['dsr'] is None
    assert d['dsr']['reason']
    assert d['bootstrap']['annual_return'] is None
    assert d['overall_pass'] is False


def test_tc_c4_10_conclusion_present_and_traced(client):
    """FR-C4：带 result 时返回结论句，且判据逐条可追溯。"""
    d = client.post('/api/research/credibility-audit',
                    json={'returns': _rets(), 'n_trials': 2,
                          'result': {'total_return_pct': 18.5, 'sharpe_ratio': 1.3,
                                     'max_drawdown_pct': -9.4}}).json()
    assert d['success'] is True
    c = d['conclusion']
    assert c is not None
    assert c['level'] in ('可用', '观察', '不可用', '不足以判定')
    assert c['headline']
    assert c['criterions'], '结论必须带判据，否则无法追溯'


def test_tc_c4_11_conclusion_without_result_is_inconclusive(client):
    d = client.post('/api/research/credibility-audit',
                    json={'returns': _rets()}).json()
    c = d['conclusion']
    assert c['level'] == '不足以判定'
    assert c['missing']
