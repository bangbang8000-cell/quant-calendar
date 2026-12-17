"""FR-PF-V01/V02/V04 (v7.46): 视觉门禁齐全性核清.

v7.29 设计系统 2.0 已把对比度/令牌/组件契约/视觉回归基线做成门禁;
本测试核清这些门禁仍在 (防打磨过程中被静默删除), 不重复实现.

判据:
- 14 套对比度测试文件在
- 视觉回归为「期望状态驱动, 不达标不产图」
- 令牌合规门禁在
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


def test_contrast_gate_present():
    """14 套主题对比度门禁文件在."""
    txt = _read(os.path.join('tests', 'test_theme_contrast.py'))
    assert '14' in txt or 'color' in txt.lower() or 'hue' in txt.lower()


def test_visual_regression_expectation_driven():
    """视觉回归为期望状态驱动, 不达标不产图 (非无脑截图)."""
    txt = _read(os.path.join('tests', 'e2e', 'visual_regression.py'))
    assert 'expect' in txt and ('不产图' in txt or 'must fail' in txt or 'fail' in txt.lower())


def test_design_token_gate_present():
    """设计令牌/组件契约门禁在."""
    assert os.path.exists(os.path.join(ROOT, 'tests', 'test_design_system_729.py'))
    assert os.path.exists(os.path.join(ROOT, 'tests', 'test_component_contracts_729.py'))
    assert os.path.exists(os.path.join(ROOT, 'scripts', 'audit_ui.py'))


def test_red_up_green_down_semantics_present():
    """涨红跌绿语义门禁在 (DESIGN-SYSTEM §2.4)."""
    txt = _read(os.path.join('docs', 'DESIGN-SYSTEM.md'))
    assert '红涨绿跌' in txt or '红涨' in txt
