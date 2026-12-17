"""FR-PF-I01/I04 (v7.48): AI 降级口径与可观测门禁核清.

判据:
- AI 降级口径门禁在 (test_ai_fallback_633: 结构化失败回退纯文本+标注原因)
- /metrics 暴露 AI 调用次数/失败率
- 禁词门禁在 (智能提示不越界承诺)
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


def test_ai_fallback_gate_present():
    txt = _read(os.path.join('tests', 'test_ai_fallback_633.py'))
    assert 'fallback_reason' in txt
    assert 'data_gaps' in txt


def test_ai_metrics_exposed():
    txt = _read(os.path.join('backend', 'metrics.py'))
    assert 'quant_ai_calls_total' in txt
    assert 'quant_ai_failure_rate' in txt


def test_copy_gate_blocks_promises():
    """智能提示不得承诺收益 (禁词门禁在)."""
    txt = _read(os.path.join('scripts', 'ci', 'gate-pattern-copy.sh'))
    for word in ('保证收益', '必涨', '稳赚'):
        assert word in txt, f"禁词门禁缺 {word}"
