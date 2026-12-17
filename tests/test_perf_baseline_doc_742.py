"""FR-PF-E01 (v7.42): PERF-BASELINE.md 与门禁常量一致, 防文档数字漂移.

判据:
- 文档记载的 P95 上限 == test_perf_hot_apis_611.P95_LIMIT_MS
- 文档记载的首屏预算 == test_bundle_budget_v534.FIRST_SCREEN_JS_BUDGET
- 文档存在且列出热点表
"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DOC = os.path.join(ROOT, 'docs', 'PERF-BASELINE.md')


def _doc():
    with open(DOC, encoding='utf-8') as f:
        return f.read()


def test_p95_limit_matches_gate():
    txt = _doc()
    m = re.search(r'P95_LIMIT_MS\s*=\s*(\d+)', txt) or re.search(r'上限\s*`?P95_LIMIT_MS\s*=\s*(\d+)', txt)
    assert m, "文档未写明 P95_LIMIT_MS 来源"
    doc_val = int(m.group(1))
    # 从权威测试读取真值
    import sys
    sys.path.insert(0, os.path.join(ROOT, 'tests'))
    import test_perf_hot_apis_611 as perf
    assert doc_val == perf.P95_LIMIT_MS, f"文档 {doc_val} ≠ 门禁 {perf.P95_LIMIT_MS}"


def test_budget_matches_gate():
    txt = _doc()
    assert '1,400,000' in txt, "文档未写明首屏预算 1,400,000"
    import sys
    sys.path.insert(0, os.path.join(ROOT, 'tests'))
    import test_bundle_budget_v534 as bud
    assert '1,400,000' == f"{bud.FIRST_SCREEN_JS_BUDGET:,}"


def test_hotspot_table_present():
    txt = _doc()
    for name in ('eval_struct', 'attribution_trend', 'import_parse'):
        assert name in txt, f"热点表缺少 {name}"
