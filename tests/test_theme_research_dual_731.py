# -*- coding: utf-8 -*-
"""v7.31 FR-B1：research-dark / research-light 双轨模式。

覆盖 TC-B1-01/02/03 的静态部分；对比度运行期由 test_theme_contrast 覆盖。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_tc_b1_01_dual_modes_registered():
    src = (ROOT / 'frontend/js/themes.js').read_text(encoding='utf-8')
    assert "'research-dark'" in src
    assert "'research-light'" in src


def test_tc_b1_02_mode_attribute_preserved():
    src = (ROOT / 'frontend/js/themes.js').read_text(encoding='utf-8')
    assert 'isResearch ? requested' in src
    assert "data-theme-mode" in src


def test_tc_b1_01_compact_density_injected():
    src = (ROOT / 'frontend/js/themes.js').read_text(encoding='utf-8')
    assert 'isResearch' in src
    assert "--qc-card-pad" in src
    assert "--qc-row-height" in src


def test_tc_b1_02_css_scope_present():
    css = (ROOT / 'frontend/css/themes.css').read_text(encoding='utf-8')
    assert 'data-theme-mode="research-dark"' in css
    assert 'data-theme-mode="research-light"' in css


def test_tc_b1_03_persisted_mode_keeps_research_name():
    src = (ROOT / 'frontend/js/themes.js').read_text(encoding='utf-8')
    assert 'const modeAttr = isResearch ? requested' in src
    assert "localStorage.setItem('quant_theme_mode', modeAttr)" in src
