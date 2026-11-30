#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.19 (T3.4 / FR-3): 择时信号矩阵重排

用户需求 ④：「择时雷达 择时信号矩阵需要重新考虑排版优化」。
8 个策略 × N 只自选股，旧版逐格渲染「动作标签 + 仓位百分比」：
列宽被文字撑开、8 列表头一起换行、右滚时标的列丢失、AI 悬浮球压住最后一列。
本文件把这些约束固化成断言。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FE = os.path.join(os.path.dirname(HERE), "frontend")


def _read(rel):
    with open(os.path.join(FE, rel), "r", encoding="utf-8") as f:
        return f.read()


def test_matrix_header_short_name_with_tooltip():
    """表头横排简称 + title 全名（全称会让 8 列一起换行/撑爆）"""
    src = _read("js/components/overlay-radar.js")
    assert "shortStrategyName" in src, "应有策略简称函数"
    assert '<template #header>' in src, "表头应走 #header 插槽以支持简称"
    assert ':title="st.name"' in src, "简称必须带 hover 全名"
    assert "min-width=\"62\"" in src, "策略列宽保持 62px（v7.27 FR-1 收窄，给标的列让宽）"


def test_matrix_first_column_fixed_and_avoid_fab():
    """首列横向滚动固定 + 右侧 56px 避让悬浮球"""
    src = _read("js/components/overlay-radar.js")
    assert 'label="标的" width="168" fixed="left"' in src, "标的列应 fixed=left（右滚不丢标的）"
    css = _read("css/components.css")
    assert ".qc711-matrix-card { padding-right: 56px; }" in css, "矩阵卡右侧应留 56px 避让 AI 悬浮球"
    assert "@media (max-width: 1024px)" in css, "窄屏应收回避让（否则内容被挤）"


def test_matrix_cell_text_label():
    """v7.21: 单元格统一为后端下发的「动作·强度档」单标签

    旧版「色点 + 仓位条 + 百分比」把 buy/add/hold 都渲成 100%;
    v7.20 改成彩色标签 + 外置强中弱后仍不统一; 现由后端 display 字段一标签承载,
    并配同源图例。此断言锁定新契约, 防止回退。
    """
    src = _read("js/components/overlay-radar.js")
    # v7.26 (FR-12): 类名改由 S.signalClass 统一产出 (四档 + 描边), 仍只渲染后端 display 文案
    assert "S.signalClass(" in src and ".display" in src, "单元格应渲染统一 display 文案"
    assert "qc711-sig-band" not in src, "外置强/中/弱 span 应移除"
    assert "matrix.legend" in src, "图例须由后端同源下发"
    assert "cellTitle(" in src, "应有 tooltip 函数承载仓位系数/判定理由"
    assert "qc711-dot" not in src and "qc711-bar" not in src, "旧色点+仓位条渲染应移除"
    assert "cellBarWidth" not in src, "仓位条换算函数应移除"
    assert "<el-tag" not in src.split("qc711-matrix-tools")[1].split("平均仓位")[0], \
        "策略单元格仍不应使用 el-tag（用轻量 span 标签避免撑宽）"
    css = _read("css/components.css")
    # v7.26 (FR-12): 持有拆出 hold 档 (+ 加仓/减仓描边)
    assert ".qc711-sig.tone-up" in css and ".qc711-sig.tone-down" in css \
        and ".qc711-sig.tone-hold" in css and ".qc711-sig.tone-flat" in css, \
        "文字标签需按 up/down/hold/flat 四档分色"
    assert ".qc711-sig-band" not in css, "外置强度档样式应移除"


def test_matrix_sort_and_filter():
    """默认按平均仓位倒序 + 仅看有信号筛选"""
    src = _read("js/components/overlay-radar.js")
    assert "matrixSortMode" in src and "matrixOnlySignaled" in src
    assert "const matrixRows = computed" in src, "排序/筛选应产出 matrixRows，模板直接消费"
    assert ':data="matrixRows"' in src, "表格数据源应为排序后的行"
    seg = src[src.find("const matrixRows = computed"):]
    seg = seg[:1600]   # computed 体较长，切片要够覆盖排序分支
    assert "be - ae" in seg, "应按平均仓位倒序（仓位大的先看）"
    assert "exposure > 0" in seg, "「仅看有信号」应以 exposure>0 判定（持有=有仓位）"


def test_v727_matrix_single_line_widths():
    """v7.27 (FR-1): 标的列加宽到 168、平均仓位收到 76、代码名称同行且不换行。"""
    src = _read("js/components/overlay-radar.js")
    assert 'label="平均仓位" width="76"' in src, "平均仓位列应收到 76px"
    assert 'class="qc711-sym-cell"' in src, "代码 + 名称应包在同行容器内"
    assert ':title="p.row.name"' in src, "名称超长时须带 title 全名"
    css = _read("css/components.css")
    assert ".qc711-matrix-table .cell {" in css, "矩阵单元格应有统一样式"
    seg = css[css.find(".qc711-matrix-table .cell {"):]
    seg = seg[:200]
    assert "white-space: nowrap" in seg, "矩阵单元格必须 nowrap（防止代码/名称折行）"
    assert ".qc711-sym-cell" in css and ".qc711-name" in css, "同行容器与省略号样式须落地"
    assert "text-overflow: ellipsis" in css

