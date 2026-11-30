#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.27 (FR-2): 配置抽屉定位到菜单栏下方 — 源码守卫。

问题: AI 厂商 / 数据源编辑抽屉从视口顶部开始，顶部导航 (.qc-header, sticky, 56px)
把抽屉标题遮住。方案: 抽屉 append-to-body + 统一 --qc-drawer-top 起始偏移。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FE = os.path.join(ROOT, "frontend")

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _read(rel):
    with open(os.path.join(FE, rel), encoding="utf-8") as f:
        return f.read()


def test_ai_drawer_has_offset_props():
    src = _read("js/components/system/view-part1.js")
    assert "append-to-body" in src, "AI 抽屉须 append-to-body（否则被内容容器裁剪/定位错乱）"
    assert 'class="qc-config-drawer"' in src, "AI 抽屉须挂 qc-config-drawer 类"
    assert 'modal-class="qc-config-drawer-overlay"' in src, "AI 抽屉遮罩须挂 qc-config-drawer-overlay 类"


def test_datasource_drawer_has_offset_props():
    src = _read("js/components/system/view-part2.js")
    assert "append-to-body" in src, "数据源抽屉须 append-to-body"
    assert 'class="qc-config-drawer"' in src, "数据源抽屉须挂 qc-config-drawer 类"
    assert 'modal-class="qc-config-drawer-overlay"' in src, "数据源抽屉遮罩须挂 qc-config-drawer-overlay 类"


def test_drawer_css_variable_and_rules():
    tokens = _read("css/tokens.css")
    assert "--qc-drawer-top:" in tokens, "须在 tokens.css 定义 --qc-drawer-top 变量"
    assert "calc(var(--qc-space-4) + var(--qc-header-height))" in tokens, "桌面偏移应为 容器上边距 + 菜单栏高度"
    css = _read("css/components.css")
    assert ".qc-config-drawer-overlay" in css, "须有遮罩偏移规则"
    seg = css[css.find(".qc-config-drawer-overlay"):]
    assert "top: var(--qc-drawer-top)" in seg[:600], "遮罩须从菜单栏底部开始"
    assert "height: calc(100% - var(--qc-drawer-top))" in seg[:600], "遮罩高度须扣除顶部偏移"
    assert ".qc-config-drawer.el-drawer" in css, "抽屉本体类须落地"


def test_mobile_breakpoint_overrides_offset():
    css = _read("css/components.css")
    idx = css.find("@media (max-width: 768px)", css.find("--qc-drawer-top"))
    assert idx >= 0, "须有移动端断点覆盖 --qc-drawer-top"
    assert "64px" in css[idx:idx + 200], "移动端偏移应为 64px"


def test_compiled_app_css_contains_offset():
    """源码改动必须经 build_css 合入 app.css（否则线上仍是旧样式）。"""
    css = _read("css/app.css")
    assert "--qc-drawer-top:" in css
    assert ".qc-config-drawer-overlay" in css
