"""
美林时钟引擎单元测试 (v3.10.0)

覆盖 FR-3.10.1:
- 四象限阶段判定（复苏/过热/滞涨/衰退）
- 多维度评分结构
- 信心度三档（高/中/低）
- 下一阶段预测
- 早期预警（边界/流动性/通胀/外部）
- 归一化函数
- determine_stage 端到端字段完整性

约定:
- 所有测试通过 monkeypatch 将 merrill_clock 的 CACHE/HISTORY/SNAPSHOT
  重定向到临时文件，禁止污染 data/ 运行时数据
- 不触发 AKShare 网络调用（始终显式传入 indicators）
"""
from datetime import datetime, timedelta

import pytest

import merrill_clock as mc


# ===== 测试数据构造 =====

def _base_indicators(**overrides):
    """中性指标（growth=0, inflation=0），可按需覆盖"""
    ind = {
        'pmi': 50.0,
        'gdp_growth': 5.0,
        'industrial_added': 5.5,
        'cpi': 1.5,
        'ppi': 1.0,
        'm2_growth': 8.5,
        'social_financing': 10.0,
        'lpr_1y': 3.5,
        'surveyed_unemployment': 5.0,
        'exports_growth': 5.0,
        'imports_growth': 3.0,
    }
    ind.update(overrides)
    return ind


def _recovery_indicators():
    """growth>0, inflation<0 → 复苏"""
    return _base_indicators(pmi=56.0, gdp_growth=6.5, industrial_added=7.5,
                            cpi=1.0, ppi=0.0)


def _overheat_indicators():
    """growth>0, inflation>0 → 过热"""
    return _base_indicators(pmi=56.0, gdp_growth=6.5, industrial_added=7.5,
                            cpi=2.5, ppi=3.0)


def _stagflation_indicators():
    """growth<0, inflation>0 → 滞胀"""
    return _base_indicators(pmi=44.0, gdp_growth=3.5, industrial_added=3.5,
                            cpi=2.5, ppi=3.0)


def _recession_indicators():
    """growth<0, inflation<0 → 衰退"""
    return _base_indicators(pmi=44.0, gdp_growth=3.5, industrial_added=3.5,
                            cpi=1.0, ppi=0.0)


def _dims(growth=0.0, inflation=0.0, liquidity=0.0, external=0.0):
    """构造维度得分字典（用于直接测试预测/预警等）"""
    return {
        'growth': {'score': growth, 'level': '中位', 'details': {}},
        'inflation': {'score': inflation, 'level': '适中', 'details': {}},
        'liquidity': {'score': liquidity, 'level': '中性', 'details': {}},
        'employment': {'score': 0.0, 'level': '中性', 'details': {}},
        'external': {'score': external, 'level': '中性', 'details': {}},
    }


# ===== 固定装置 =====

@pytest.fixture
def clock(tmp_path, monkeypatch):
    """将美林时钟三份数据文件重定向到临时目录，返回干净的时钟实例"""
    monkeypatch.setattr(mc, 'CACHE_FILE', str(tmp_path / 'cache.json'))
    monkeypatch.setattr(mc, 'HISTORY_FILE', str(tmp_path / 'history.json'))
    monkeypatch.setattr(mc, 'SNAPSHOT_FILE', str(tmp_path / 'snapshot.json'))
    c = mc.MerrillClock()
    # 确定性历史：近期开始 + 无既有阶段，避免时间驱动/意外切换干扰
    c.history['current_stage'] = None
    c.history['current_stage_start'] = (datetime.now() - timedelta(days=5)).isoformat()
    c.history['transitions'] = []
    return c


# ===== TC-10.1 四象限判定 =====

@pytest.mark.parametrize('indicators,expected', [
    (_recovery_indicators(), 'recovery'),
    (_overheat_indicators(), 'overheat'),
    (_stagflation_indicators(), 'stagflation'),
    (_recession_indicators(), 'recession'),
])
def test_four_quadrant_stage_detection(clock, indicators, expected):
    """四象限各自判定为正确阶段"""
    dims = clock._compute_dimension_scores(indicators)
    stage, _, _ = clock._determine_stage_from_scores(dims)
    assert stage == expected


@pytest.mark.parametrize('indicators,expected', [
    (_recovery_indicators(), 'recovery'),
    (_overheat_indicators(), 'overheat'),
    (_stagflation_indicators(), 'stagflation'),
    (_recession_indicators(), 'recession'),
])
def test_determine_stage_end_to_end(clock, indicators, expected):
    """determine_stage 端到端返回正确阶段并记录 transition"""
    info = clock.determine_stage(indicators)
    assert info['stage'] == expected
    assert info['name'] == mc.STAGES[expected]['name']
    # 阶段切换被记录
    assert info['recent_transitions'][0]['to_stage'] == expected
    assert info['recent_transitions'][0]['trigger'] in ('boundary', 'time_driven')


def test_determine_stage_default_indicators(clock, monkeypatch):
    """indicators=None 时走 get_economic_indicators（不触发网络）"""
    monkeypatch.setattr(clock, 'get_economic_indicators',
                        lambda: _overheat_indicators())
    info = clock.determine_stage()
    assert info['stage'] == 'overheat'


# ===== 多维度评分结构 =====

def test_dimension_scores_structure(clock):
    dims = clock._compute_dimension_scores(_overheat_indicators())
    assert set(dims.keys()) == {'growth', 'inflation', 'liquidity', 'employment', 'external'}
    for name, d in dims.items():
        assert 'score' in d and 'level' in d and 'details' in d
    # 过热: growth 与 inflation 均为正
    assert dims['growth']['score'] > 0
    assert dims['inflation']['score'] > 0


def test_dimension_scores_neutral(clock):
    dims = clock._compute_dimension_scores(_base_indicators())
    assert dims['growth']['score'] == 0.0
    assert dims['inflation']['score'] == 0.0


def test_weighted_score_matches_weights(clock):
    """综合得分 = Σ SCORING_WEIGHTS[k] * dims[k]['score']"""
    ind = _overheat_indicators()
    info = clock.determine_stage(ind)
    dims = clock._compute_dimension_scores(ind)
    expected = round(sum(mc.SCORING_WEIGHTS[k] * dims[k]['score'] for k in mc.SCORING_WEIGHTS), 2)
    assert info['confidence']['weighted_score'] == expected


# ===== 信心度三档 =====

def test_confidence_high_tier(clock):
    """distance>1.2 → 高信心（强过热）"""
    info = clock.determine_stage(_overheat_indicators())
    assert info['confidence']['distance_from_center'] > 1.2
    assert info['confidence']['level'] == '高'


def test_confidence_mid_tier(clock):
    """0.5<distance<=1.2 → 中信心（中强度）"""
    ind = _base_indicators(pmi=53.0, gdp_growth=6.0, industrial_added=6.5,
                           cpi=1.7, ppi=1.5)
    info = clock.determine_stage(ind)
    d = info['confidence']['distance_from_center']
    assert 0.5 < d <= 1.2
    assert info['confidence']['level'] == '中'


def test_confidence_low_tier(clock):
    """distance<=0.5 → 低信心（近中性）"""
    ind = _base_indicators(pmi=50.5, gdp_growth=5.2, industrial_added=5.7,
                           cpi=1.55, ppi=1.1)
    info = clock.determine_stage(ind)
    d = info['confidence']['distance_from_center']
    assert d <= 0.5
    assert info['confidence']['level'] == '低'


# ===== 下一阶段预测 =====

@pytest.mark.parametrize('stage,expected_next', [
    ('recovery', 'overheat'),
    ('overheat', 'stagflation'),
    ('stagflation', 'recession'),
    ('recession', 'recovery'),
])
def test_next_stage_prediction(clock, stage, expected_next):
    """预测的下一阶段 = STAGES[stage] 定义的 next_stage"""
    pred = clock._compute_next_stage_prediction(_dims(), stage)
    assert pred['next_stage'] == expected_next
    assert pred['next_stage_name'] == mc.STAGES[expected_next]['name']
    assert 0 <= pred['transition_probability'] <= 1
    assert 'boundary_distance' in pred
    assert len(pred['transition_signals']) > 0


def test_next_stage_probability_bounds(clock):
    """转移概率被限制在 [0,1]，boundary_distance 方向正确"""
    # 复苏→过热：通胀越高概率越大
    pred = clock._compute_next_stage_prediction(_dims(inflation=1.5), 'recovery')
    assert pred['transition_probability'] == 1.0
    pred = clock._compute_next_stage_prediction(_dims(inflation=-2.0), 'recovery')
    assert pred['transition_probability'] == 0.0


# ===== 早期预警 =====

def test_early_warning_boundary_proximity(clock):
    warnings = clock._compute_early_warnings(_dims(), 'recovery', boundary_proximity=0.1)
    types = {w['type'] for w in warnings}
    assert 'boundary_proximity' in types
    assert types <= {'boundary_proximity'}


def test_early_warning_no_boundary_when_far(clock):
    warnings = clock._compute_early_warnings(_dims(), 'recovery', boundary_proximity=0.5)
    assert 'boundary_proximity' not in {w['type'] for w in warnings}


def test_early_warning_liquidity_tightening(clock):
    warnings = clock._compute_early_warnings(
        _dims(liquidity=-1.5), 'recovery', boundary_proximity=0.9)
    assert 'liquidity_tightening' in {w['type'] for w in warnings}


def test_early_warning_inflation_surge(clock):
    warnings = clock._compute_early_warnings(
        _dims(inflation=2.0), 'recovery', boundary_proximity=0.9)
    assert 'inflation_surge' in {w['type'] for w in warnings}


def test_early_warning_external_headwind(clock):
    warnings = clock._compute_early_warnings(
        _dims(external=-1.5), 'recovery', boundary_proximity=0.9)
    assert 'external_headwind' in {w['type'] for w in warnings}


def test_early_warnings_empty_when_calm(clock):
    warnings = clock._compute_early_warnings(_dims(), 'recovery', boundary_proximity=0.9)
    assert warnings == []


# ===== 归一化函数 =====

@pytest.mark.parametrize('raw,center,scale,invert,expected', [
    (53, 50, 3, False, 1.0),
    (47, 50, 3, False, -1.0),
    (6.0, 5.0, 1.0, True, -1.0),   # invert: 6.0(高失业) → -1
    (4.0, 5.0, 1.0, True, 1.0),    # invert: 4.0(低失业) → +1
    (50, 50, 3, False, 0.0),
])
def test_normalize_score(raw, center, scale, invert, expected):
    assert mc._normalize_score(raw, center, scale, invert) == expected


# ===== determine_stage 字段完整性 =====

def test_stage_info_fields_complete(clock):
    info = clock.determine_stage(_recovery_indicators())
    for key in ['stage', 'name', 'description', 'dimension_scores',
                'confidence', 'next_stage_prediction', 'early_warnings',
                'recent_transitions', 'timing', 'indicators']:
        assert key in info, f'缺少字段 {key}'
    assert 'level' in info['confidence']
    assert 'duration_days' in info['timing']
    assert 'progress_percent' in info['timing']
    assert 'maturity' in info['timing']
    assert 'predicted_end' in info['timing']


def test_no_transition_when_stage_unchanged(clock):
    """阶段未变化时不产生新 transition"""
    clock.history['current_stage'] = 'recovery'
    clock.history['current_stage_start'] = (datetime.now() - timedelta(days=5)).isoformat()
    clock.history['transitions'] = []
    info = clock.determine_stage(_recovery_indicators())
    assert info['recent_transitions'] == []
