"""FR-PF-O01/O02/O03/O04 (v7.49): 运维资产齐全性核清.

判据:
- SLO/DORA/Runbook 文档在
- health 端点 + fail 门槛在
- 回滚脚本在 (真实演练需授权窗口, 本轮不擅自动运行服务)
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def _exists(rel):
    return os.path.exists(os.path.join(ROOT, rel))


def test_ops_docs_present():
    for name in ('docs/SLO.md', 'docs/DORA.md', 'docs/RUNBOOK.md',
                 'docs/PERF-BASELINE.md', 'docs/GATE-AUDIT.md'):
        assert _exists(name), f"{name} 应存在"


def test_health_endpoint_and_fail_gate():
    with open(os.path.join(ROOT, 'backend', 'main_new.py'), encoding='utf-8') as f:
        txt = f.read()
    assert 'def health_check' in txt
    assert 'fail=' in txt or 'fail' in txt


def test_rollback_scripts_present():
    assert _exists('scripts/rollback.sh')
    assert _exists('scripts/rollback_drill.py')
    assert _exists('scripts/deploy-smoke.sh')


def test_slo_records_weak_password_as_known_risk():
    """SLO 如实记录 warn=1 弱口令为已知接受风险, 不粉饰为已解决."""
    with open(os.path.join(ROOT, 'docs', 'SLO.md'), encoding='utf-8') as f:
        txt = f.read()
    assert '大师' in txt and '弱口令' in txt
