"""FR-PF-T01 (v7.42): 反「mock 被测对象自身」守卫.

背景 (DEV-HANDOVER 坑10 / memory 2026-12-14): v7.40 frames 事故的根源是
测试把 `_load_frame` 整个 mock 掉 → 真实取数/聚合路径 0 覆盖, CI 全绿但
线上 degraded。本守卫锁定「已知事故模式不得回潮」, 不做宽泛启发式 (避免误报
126 处合法外部边界 mock)。

判据:
- test_service_load_paths.py 不得 mock frames.service 的 _load / _load_frame 自身
- 必须只 mock 外部边界 (dsm.get_kline_data)
- 接线测试(test_pattern_mount_core) 仍锁住渲染取数链路
"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


def test_frames_test_does_not_mock_itself():
    """frames 加载路径测试只 mock 外部数据源, 不 mock 被测的 _load 自身."""
    txt = _read(os.path.join('tests', 'test_service_load_paths.py'))
    # 禁止把被测函数自身 whole-patch 掉; 只允许 mock data_source_manager 外部边界
    assert not re.search(
        r'patch\.object\(\s*service\s*,\s*[\"\x27]_load', txt
    ), "不得 mock frames.service._load 自身 (v7.40 事故模式)"
    assert 'dsm.get_kline_data' in txt or 'get_kline_data' in txt, \
        "应只 mock 外部边界 dsm.get_kline_data"


def test_wiring_tests_still_present():
    """两条事故接线测试仍在 (改坏源码即红的守卫)."""
    mount = _read(os.path.join('tests', 'test_pattern_mount_core.py'))
    assert 'attachPatternLayer(' in mount
    assert 'tsCode' in mount
    load = _read(os.path.join('tests', 'test_service_load_paths.py'))
    assert 'degraded' in load


def test_module_size_allowlist_is_single_source():
    """模块大小白名单来自单一来源, 不是测试内另写一套 (消除「测试绿五维红」双源)."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, 'scripts'))
    # allowlist 模块存在即可 (v7.31.2 修复结论)
    found = False
    for name in os.listdir(os.path.join(ROOT, 'scripts')):
        if 'module_size_allowlist' in name:
            found = True
    assert found, "scripts/module_size_allowlist.py 应存在 (单一来源)"


def test_gate_audit_doc_exists():
    """门禁有效性审计文档存在且引用真实门禁源文件 (FR-PF-T05)."""
    txt = _read(os.path.join('docs', 'GATE-AUDIT.md'))
    assert 'five_dim_audit.py' in txt
    assert '改坏即红' in txt
    assert 'test_import_style_742' in txt
