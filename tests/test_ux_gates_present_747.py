"""FR-PF-U02/U03/U04 (v7.47): 体验门禁齐全性核清.

判据:
- 四态一致门禁在 (test_four_state_631)
- 命令直达门禁在 (test_convenience_631)
- 移动端冒烟/手势测试在 (实跑需浏览器, 降级; 文件在即锁住不该被删)
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def test_four_state_gate_present():
    p = os.path.join(ROOT, 'tests', 'test_four_state_631.py')
    assert os.path.exists(p)
    with open(p, encoding='utf-8') as f:
        txt = f.read()
    assert 'empty' in txt and 'error' in txt


def test_command_shortcut_gate_present():
    """每个子页有命令直达 (门禁6)."""
    paths = ['tests/test_convenience_631.py', 'tests/test_behavior_parity_630.py']
    found = any(os.path.exists(os.path.join(ROOT, p)) for p in paths)
    assert found, "命令直达门禁文件应在"


def test_mobile_smoke_tests_present():
    """移动端冒烟/手势测试文件在 (实跑需浏览器, 本轮降级)."""
    for name in ('test_mobile_e2e_smoke.py', 'test_mobile_gestures.py'):
        assert os.path.exists(os.path.join(ROOT, 'tests', name)), f"{name} 应存在"
