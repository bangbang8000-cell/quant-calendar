# -*- coding: utf-8 -*-
"""v7.29 (FR-729-DS M2/M3): 组件契约与样板页接入断言"""
import io
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "tests"))
sys.path.insert(0, os.path.join(BASE, "scripts"))

FE = os.path.join(BASE, "frontend")
COMMON = os.path.join(FE, "src", "components", "common")
CSS = os.path.join(FE, "css", "components.css")

COMPONENTS = {
    "PageShell.vue": "qc-page-shell",
    "StatCard.vue": "qc-stat-card",
    "DataTable.vue": "qc-data-table",
    "ChartCard.vue": "qc-chart-card",
    "FilterBar.vue": "qc-filter-bar",
    "TaskProgress.vue": "qc-task-progress",
    "DialogShell.vue": "qc-dialog-shell",
}


def _read(path):
    return io.open(path, encoding="utf-8").read()


def test_component_files_and_names():
    for fn, name in COMPONENTS.items():
        path = os.path.join(COMMON, fn)
        assert os.path.exists(path), "缺少组件 %s" % fn
        src = _read(path)
        assert "name: '%s'" % name in src or 'name: "%s"' % name in src, "%s 的 name 不是 %s" % (fn, name)


def test_components_registered_globally():
    mainjs = _read(os.path.join(FE, "src", "main.js"))
    for fn, _name in COMPONENTS.items():
        key = fn.replace(".vue", "")
        assert "window.__quantComponents.%s =" % key in mainjs, "main.js 未注册 %s" % key


def test_contract_css_present():
    css = _read(CSS)
    for selector in (".qc-page-shell", ".qc-page-title", ".qc-stat", ".qc-stat.is-compact",
                     ".qc-table-wrap", ".qc-chart-card__body", ".qc-filter-bar",
                     ".qc-task__fill", ".qc-dialog-shell.is-md"):
        assert selector in css, "components.css 缺少契约样式 %s" % selector


def test_stat_card_semantics():
    src = _read(os.path.join(COMMON, "StatCard.vue"))
    for cls in ("is-up", "is-down", "is-flat"):
        assert cls in src, "StatCard 缺少涨跌语义类 %s" % cls
    assert "'+' + v" in src and "replace(/^-/, '')" in src, "StatCard 涨跌必须输出 +/- 符号"
    assert "this.placeholder" in src, "StatCard 空值应输出占位符"
    css = _read(CSS)
    assert ".qc-stat.is-compact .qc-stat__value" in css, "紧凑档必须收敛数值字号"
    assert "--qc-card-pad" in css, "卡片内边距必须读密度令牌"


def test_data_table_states_and_rows():
    src = _read(os.path.join(COMMON, "DataTable.vue"))
    for state in ("type=\"loading\"", "type=\"error\"", "type=\"empty\""):
        assert state in src, "DataTable 缺少四态: %s" % state
    assert "row-style" in src and "--qc-row-height" in src, "DataTable 行高必须读密度令牌"


def test_chart_card_aspect_and_aria():
    src = _read(os.path.join(COMMON, "ChartCard.vue"))
    assert "aspectRatio" in src, "ChartCard 必须按 aspect-ratio 自适应高度"
    assert "aria-label" in src, "ChartCard 必须提供 aria-label"
    assert "280px" not in src, "ChartCard 不得使用固定 280px"


def test_task_progress_events():
    src = _read(os.path.join(COMMON, "TaskProgress.vue"))
    assert "emits: ['cancel', 'retry', 'open']" in src, "TaskProgress 事件契约不完整"
    assert "progressbar" in src, "TaskProgress 必须提供 progressbar 角色"


def test_dialog_shell_size_scale():
    src = _read(os.path.join(COMMON, "DialogShell.vue"))
    assert "size: { type: String, default: 'md' }" in src
    css = _read(CSS)
    for size in ("sm", "md", "lg", "xl"):
        assert ".qc-dialog-shell.is-%s" % size in css, "缺少对话框尺寸档 %s" % size


def test_calendar_page_uses_contract_stat_cards():
    src = _read(os.path.join(FE, "js", "components", "calendar-page.js"))
    assert 'class="stat-card' not in src, "日历页仍有手写指标卡"
    assert src.count("<qc-stat-card") >= 4, "日历页指标卡未走 StatCard 契约"
    assert 'class="qc-density-compact"' in src, "日历页未声明紧凑密度"
    assert "qc711-" not in src, "日历页仍有版本前缀类"


def test_research_page_uses_contract_stat_cards():
    src = _read(os.path.join(FE, "js", "components", "research", "view-part1.js"))
    assert src.count("<qc-stat-card") >= 5, "研究页快速入口未走 StatCard 契约"
    assert 'qc-density-compact' in src, "研究页未声明紧凑密度"
    assert "qc711-" not in src, "研究页仍有版本前缀类"


def test_sample_pages_have_no_fixed_280_height():
    for rel in (("js", "components", "calendar-page.js"),
                ("js", "components", "research", "view-part1.js"),
                ("js", "components", "research", "view-part2.js")):
        src = _read(os.path.join(FE, *rel))
        assert "min-height: 280px" not in src and "min-height:280px" not in src, \
            "%s 仍用固定 280px 撑高" % rel[-1]
