# -*- coding: utf-8 -*-
"""v7.40 (TC-740-U-06/U-08): 形态标注层 Node 断言包装。"""
import os
import subprocess

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_pattern_marks_core():
    """方向箭头+缩写、同根合并、实心/空心、越界丢弃、涨跌配色。"""
    script = os.path.join(BASE, "tests", "pattern_marks_core.test.js")
    res = subprocess.run(["node", script], capture_output=True, text=True, encoding="utf-8")
    assert res.returncode == 0, "Node 形态标注断言失败:\n" + (res.stdout or "") + (res.stderr or "")
    assert "all assertions passed" in (res.stdout or "")


def test_pattern_marks_registered():
    """charts.js 必须把标注层挂到 __quantModules.charts，app-logic 经此调用。"""
    p = os.path.join(BASE, "frontend", "js", "charts.js")
    with open(p, encoding="utf-8") as f:
        src = f.read()
    assert "attachPatternEvents" in src
    assert "loadPatterns" in src
    assert "/api/market/patterns/" in src
