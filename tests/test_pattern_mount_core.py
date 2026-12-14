# -*- coding: utf-8 -*-
"""v7.40.1 (TC-740-U-12): 形态标注层挂载链路 Node 断言包装。

锁住 v7.40 的真实事故：标注层零件齐全但无人调用取数 → 图上永远无标注。
"""
import os
import subprocess

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_pattern_mount_core():
    """mount 必须取数、注入 series(id=qcPatternMarks)、建面板、命中缓存、丢弃区间外事件。"""
    script = os.path.join(BASE, "tests", "pattern_mount_core.test.js")
    res = subprocess.run(["node", script], capture_output=True, text=True, encoding="utf-8")
    assert res.returncode == 0, "Node 挂载链路断言失败:\n" + (res.stdout or "") + (res.stderr or "")
    assert "all assertions passed" in (res.stdout or "")


def test_kline_actually_triggers_pattern_layer():
    """charts.js 的渲染函数必须真的调用标注层，且 detail.js 必须传 tsCode。

    只断言"模块有 mount"不够——v7.40 就是模块齐全但没人调用。
    """
    with open(os.path.join(BASE, "frontend", "js", "charts.js"), encoding="utf-8") as f:
        charts = f.read()
    assert "attachPatternLayer(" in charts, "charts.js 缺少标注层调用入口"
    assert "mod.mount(chart, tsCode, period" in charts, "charts.js 未调用 pattern-marks.mount"
    # 必须出现在 renderKlineChart 内部（setOption 之后），而不是某个无人调用的函数里
    idx_setopt = charts.index("chart.setOption(option, true);")
    idx_call = charts.index("attachPatternLayer(chart, patCtx.tsCode, period")
    assert idx_call > idx_setopt, "标注层必须在 setOption 之后挂载（notMerge 会清掉旧 series）"

    with open(os.path.join(BASE, "frontend", "js", "app-logic", "detail.js"), encoding="utf-8") as f:
        detail = f.read()
    assert "tsCode: stockDetail.value.stock" in detail, "detail.js 未把 ts_code 传给 K 线渲染"
