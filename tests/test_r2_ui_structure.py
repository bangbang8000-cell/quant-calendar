# -*- coding: utf-8 -*-
"""R2（v7.35）页面系统化结构契约。

覆盖：移动 5+更多、设置左导航/吸底保存、日历三段式收敛、短线标签与骨架、
概览 KPI/时间轴、图表统一字号、监控空态行动。
"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(BASE, "frontend")


def _read(rel):
    with open(os.path.join(FRONTEND, rel), encoding="utf-8") as fh:
        return fh.read()


def test_mobile_nav_five_entries_with_more():
    src = _read("src/components/MobileNav.vue")
    m = re.search(r"const TABS = \[(.*?)\n\]", src, re.S)
    assert m, "MobileNav 应定义 TABS"
    keys = re.findall(r"key: '([^']+)'", m.group(1))
    assert keys == ["strategies", "calendar", "shortterm", "ops", "__more__"], \
        "R2 底栏应为 4 主域 + 更多，实际 %s" % keys
    assert "moreActive" in src and "openDrawer()" in src, "更多应打开完整抽屉"


def test_settings_uses_original_vertical_layout():
    """2026-12-09 用户复核：平台设置不要左侧分组菜单，恢复纵向卡片布局。"""
    src = _read("js/components/system/view-part1.js")
    logic = _read("js/components/system-page.js")
    assert "settings-nav-rail" not in src and "SETTINGS_GROUPS" not in logic, \
        "设置页不应再有左侧分组导航"
    full = "".join(
        _read("js/components/system/%s" % f)
        for f in os.listdir(os.path.join(FRONTEND, "js/components/system"))
        if f.startswith("view-part") and f.endswith(".js")
    )
    assert "settings-savebar" not in full and "settingsDirty" not in full, \
        "设置页不应再有吸底保存栏"
    assert "system-page-root qc-density-compact" in src, "应保留原纵向页面根容器"


def test_calendar_provenance_hidden_and_summary_strip():
    src = _read("js/components/calendar-page.js")
    assert "cal-provenance-bar" not in src, "口径信息不应常驻"
    assert 'openStrategyCard' in src, "应保留策略口径入口"
    assert "cal-pool-strip is-summary" in src, "四个策略小卡应合并为一行摘要"
    assert "cal-pool-card" not in src, "旧四卡结构应移除"


def test_shortterm_tabs_skeleton_and_condition_fold():
    tabs = _read("src/components/TopTabs.vue")
    assert "currentPage.value === 'shortterm' ? 5" in tabs, "短线二级标签最多 5 个"
    st = _read("js/components/shortterm/view-part1.js")
    assert "shortterm-date-skeleton" in st, "日期列表加载应使用骨架"
    assert "showAllConditions" in st, "明日验证条件应默认折叠"
    assert "加载中…" not in st, "不应再有纯文字加载"


def test_overview_kpi_hint_and_timeline():
    src = _read("js/components/strategies/view-part1.js")
    assert src.count("qc-stat__hint") == 4, "4 张 KPI 卡都应有说明"
    assert 'class="time-axis"' in src, "时间范围应使用时间轴"
    assert "time-coverage-bar" not in src, "旧进度条隐喻应移除"


def test_chart_theme_font_sizes():
    src = _read("js/echarts-theme.js")
    assert src.count("fontSize: 12") >= 4, "轴/图例/提示框应统一 12px"
    assert "type: 'dashed'" in src, "网格线应弱化"


def test_monitoring_empty_has_action():
    src = _read("js/components/system/view-part1.js")
    assert 'title="暂无数据源健康数据"' in src, "监控空态应有标题"
    assert 'action-text="刷新"' in src and "@action=" in src, "空态应提供行动"


def test_settings_layout_css():
    css = _read("css/components.css")
    assert ".settings-nav-rail" not in css and ".settings-savebar" not in css, \
        "设置左导航/吸底保存样式应随布局回退移除"
    assert ".cal-pool-strip.is-summary" in css
    assert ".time-axis" in css
