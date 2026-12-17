"""FR-PF-Q02 (v7.42): README 测试数口径统一, 消除 5337/5318/5400+/5412 漂移.

判据 (PRD FR-PF-Q02): README 不再出现多个互相矛盾的测试数硬编码;
统一为「以 CI gate:unit 实测为准」的动态口径说明.
"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def test_readme_no_stale_test_counts():
    """README 不得残留 5337/5318/5400+/5412 等互相矛盾的测试数."""
    with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as f:
        txt = f.read()
    stale = ['5337', '5318', '5400+', '5412']
    found = []
    for line in txt.splitlines():
        # 历史版本行必须带「历史值」标注才允许保留数字
        if any(s in line for s in stale) and '历史值' not in line:
            found.append(line.strip()[:80])
    assert not found, f"README 残留无标注的过时测试数: {found}; 应统一为 CI 实测口径"


def test_readme_points_to_ci_gate():
    """README 测试数处应指向 CI gate 实测口径."""
    with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as f:
        txt = f.read()
    assert re.search(r'CI\s*gate:unit|以\s*CI\s*为准|实测为准', txt), \
        "README 应说明测试数以 CI gate:unit 实测为准"
