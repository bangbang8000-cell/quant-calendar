# -*- coding: utf-8 -*-
"""v7.38 (UI-R7): 全站内容留白与间距规范化静态门禁"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSS_DIR = os.path.join(BASE, "frontend", "css")
JS_DIR = os.path.join(BASE, "frontend", "js", "components")


def _read(path):
    return open(path, encoding="utf-8").read()


def _css(name):
    return _read(os.path.join(CSS_DIR, name))


def _rule(css, selector):
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css, re.S)
    return m.group(1) if m else ""


def test_small_table_cell_padding():
    body = _rule(_css("components.css"), ".el-table--small .el-table__cell .cell")
    assert "padding-left: var(--qc-space-3)" in body
    assert "padding-right: var(--qc-space-3)" in body
    assert "!important" not in body


def test_shortterm_and_market_review_card_padding():
    css = _css("components.css")
    assert "--qc-space-4" in _rule(css, ".shortterm-page-root .card")
    assert "--qc-space-4" in _rule(css, ".market-review-card")


def test_matrix_card_padding():
    body = _rule(_css("components.css"), ".qc711-matrix-card")
    assert "padding-left: var(--qc-space-4)" in body


def test_date_list_padding():
    css = _css("layout.css")
    for sel in (".market-review-date-item", ".shortterm-date-item"):
        body = _rule(css, sel)
        assert "padding: var(--qc-space-2) var(--qc-space-4)" in body, sel
    assert "padding-left: var(--qc-space-4)" in _rule(
        css, ".market-review-date-item.is-active")
    assert "padding-left: var(--qc-space-4)" in _rule(
        css, ".shortterm-date-item.is-active")


def test_focus_row_gap():
    body = _rule(_css("layout.css"), ".focus-row")
    assert "row-gap: var(--qc-space-2)" in body
    assert "padding: var(--qc-space-2) var(--qc-space-4)" in body


def test_records_indent():
    body = _rule(_css("themes-pages.css"), ".records-indent")
    assert "padding: 4px 0 4px 16px" in body


def test_matrix_aggregate_and_chip():
    css = _css("themes-pages.css")
    agg = _rule(css, ".qc711-matrix-aggregate")
    assert "gap: var(--qc-space-2)" in agg
    assert "margin: var(--qc-space-2) 0 var(--qc-space-1)" in agg
    chip = _rule(css, ".qc711-agg-chip")
    assert "padding: var(--qc-space-1) var(--qc-space-3)" in chip


def test_date_group_header_padding():
    body = _rule(_css("themes-features.css"), ".date-group-header")
    assert "padding: var(--qc-space-2) var(--qc-space-4)" in body


def test_matrix_legend_and_contract_split():
    js = _read(os.path.join(JS_DIR, "overlay-radar.js"))
    assert 'class="qc711-note"' in js
    assert 'class="text-sm-tertiary"' in js
    assert "qc711-matrix-contract" not in js
    # 契约/模拟数据提示必须位于图例容器之后的独立行
    legend_pos = js.find('class="qc711-legend"')
    contract_pos = js.find('class="text-sm-tertiary"')
    assert legend_pos != -1 and contract_pos > legend_pos
