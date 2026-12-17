"""FR-PF-Q01/Q05 (v7.42): 文档口径与代码真值同源.

背景: 代码 APP_VERSION=7.40.1, 但 README 正文(:40) 写 v7.39.0、
AGENTS.md(:11) 写 v7.40.0; 预算门禁真值 1,400,000B, 债表却写 1.70 MB.
版本治理门禁(test_version_governance_610)只查历史表首行/HANDOVER, 漏掉这两处.

判据:
- README 正文「当前版本」与 APP_VERSION 一致
- AGENTS.md 「当前版本」与 APP_VERSION 一致
- DEV-HANDOVER 不再出现与门禁冲突的 1.70 MB 表述
"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def _app_version() -> str:
    with open(os.path.join(ROOT, 'backend', 'main_new.py'), encoding='utf-8') as f:
        m = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', f.read(), re.MULTILINE)
    assert m, "APP_VERSION 未找到"
    return m.group(1)


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


def test_readme_prose_version_matches_app():
    """README 正文「当前版本 **vX**」必须与 APP_VERSION 一致."""
    v = _app_version()
    txt = _read('README.md')
    hits = re.findall(r'当前版本\s*\*\*v([0-9]+\.[0-9]+\.[0-9]+)\*\*', txt)
    assert hits, "README 正文未找到「当前版本 **vX**」表述"
    assert all(h == v for h in hits), f"README 正文版本 {hits} ≠ APP_VERSION {v}"


def test_agents_version_matches_app():
    """AGENTS.md 「当前版本 **vX**」必须与 APP_VERSION 一致."""
    v = _app_version()
    txt = _read('AGENTS.md')
    hits = re.findall(r'当前版本\s*\*\*v([0-9]+\.[0-9]+\.[0-9]+)\*\*', txt)
    assert hits, "AGENTS.md 未找到「当前版本 **vX**」表述"
    assert all(h == v for h in hits), f"AGENTS.md 版本 {hits} ≠ APP_VERSION {v}"


def test_budget_doc_no_stale_170mb():
    """DEV-HANDOVER 不得保留与门禁冲突的 1.70 MB 过时表述."""
    txt = _read(os.path.join('docs', 'DEV-HANDOVER.md'))
    assert '1.70 MB' not in txt, "预算债表残留过时的 1.70 MB (门禁真值 1,400,000B)"
