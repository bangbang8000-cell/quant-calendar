# -*- coding: utf-8 -*-
"""R3（v7.36）二级页精修与品牌/动效契约。

覆盖：美林关键指标/结论、行情不可用指标、择时矩阵图例、智能评估指标收敛、
策略研究空值与快捷入口、运行监控健康仪表盘、品牌字标与动效令牌。
"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(BASE, "frontend")


def _read(rel):
    with open(os.path.join(FRONTEND, rel), encoding="utf-8") as fh:
        return fh.read()


def _join(*paths):
    return "".join(_read(p) for p in paths)


def test_merrill_conclusion_and_stage_metric():
    src = _join("js/components/strategies/view-part1.js", "js/components/strategies-page.js")
    assert "merrill-conclusion" in src, "美林标题区应有一句阶段结论"
    assert "merrillConclusion" in src, "阶段结论应由现有状态派生"
    assert "stageIndicator" in src and "merrill-stage-metric" in src, "四象限应补阶段关键指标"
    for key in ("pmi", "cpi", "gdp_growth", "m2_growth"):
        assert key in src, "阶段关键指标应取自现有 indicators: %s" % key


def test_merrill_active_state_and_timeline_legend():
    src = _read("js/components/strategies/view-part1.js")
    assert "'is-active': merrillData.stage === s.key" in src, "激活象限应使用 is-active 类"
    assert "merrill-timeline-legend" in src, "时间轴图例应常驻"
    css = _join("css/themes-pages.css", "css/components.css")
    assert ".merrill-stage-card.is-active" in css, "激活态应有金色描边+浅金底"
    assert "var(--brand-soft-bg)" in css or "var(--qc-primary-100)" in css


def test_market_unavailable_metric_reason():
    detail = _read("js/components/dialogs/index-detail.js")
    assert "指数不适用" not in detail, "指数总市值不应再用大号「指数不适用」占位"
    # v7.39 (FR-13): 指数弹窗不再渲染「总市值」卡（不适用 ≠ 空值），占位工具函数一并移除
    assert "总市值" not in detail, "指数弹窗不应再出现「总市值」卡"
    assert "indexNaText" not in detail
    charts = _read("js/charts.js")
    assert "总市值: ' + summary.total_mv_text" not in charts, "图表 tooltip 不应原样输出「指数不适用」"
    assert "不适用" in charts, "tooltip 应过滤不可用文案"


def test_timing_matrix_legend_and_empty_action():
    src = _read("js/components/overlay-radar.js")
    assert "qc711-legend-chip" in src, "择时图例应收敛为 4 个 chip"
    assert "查看口径" in src, "图例旁应有查看口径入口"
    assert "max-height" in src, "矩阵应设置最大高度以固定表头"
    assert "timing-matrix-empty" in src and "@click" in src, "矩阵空态应提供行动"


def test_ai_metric_cards_and_recommendation_action():
    view = _read("js/components/ai/view-part1.js")
    logic = _read("js/components/ai-page.js")
    assert "showAllAiStats" in view and "ai-more-stats" in view, "非核心指标应收进更多指标"
    assert "showAllAiStats" in logic, "更多指标开关应有状态"
    assert "applyRecommendation" in view and "applyRecommendation" in logic, "推荐卡应只留 1 个行动"
    assert "score-bar" in view, "评分分布应使用独立柱类"
    assert "is-low" in view, "低分柱应有红色描边标记"


def test_research_title_weekly_focus_and_empty_value():
    view = _read("js/components/research/view-part1.js")
    logic = _read("js/components/research-page.js")
    assert 'title="策略研究"' in view, "策略研究页标题应为「策略研究」"
    assert "本周研究重点" in view and "researchWeeklyFocus" in view, "标题下应有一句本周研究重点"
    assert "researchWeeklyFocus" in logic, "本周重点应由现有数据派生"
    assert "quick-entry-badge" in view, "快捷入口应有最近使用/推荐标记"
    assert "isRecentEntry" in view and "isRecentEntry" in logic, "最近使用应读取现有导航记录"
    assert "researchEmptyText" in view or "emptyText" in view, "空值应统一走灰「—」"


def test_ops_health_dashboard_and_empty_actions():
    view = _read("js/components/system/view-part1.js")
    logic = _read("js/components/system-page.js")
    assert "health-dashboard" in view, "运行监控顶部应有健康仪表盘"
    assert "healthDashboard" in view and "healthDashboard" in logic, "健康仪表盘应由现有 health 数据聚合"
    assert "qc-state-panel" in view, "新鲜度空态应改为 qc-state-panel"
    assert "text-sm-tertiary mt-8\" v-if=\"!freshnessData" not in view, "新鲜度空态不应保留裸文字"
    assert "qc-state-panel" in view and "运行自检" in view or "刷新" in view, "空态应有行动"


def test_brand_and_motion_tokens():
    css = _read("css/tokens.css")
    animations = _read("css/animations.css")
    assert "--qc-motion-fast" in css and "--qc-motion-base" in css and "--qc-motion-slow" in css, \
        "动效应有 fast/base/slow 三档令牌"
    assert "prefers-reduced-motion" in css or "prefers-reduced-motion" in animations, \
        "应支持减少动效"
    login = _read("index.html")
    assert "login-brand-pane" in login and "login-brand-visual" in login, \
        "登录页应有品牌视觉元素"
    sidebar = _read("src/components/Sidebar.vue")
    assert "qc-wordmark" in sidebar, "侧栏字标应使用 qc-wordmark"
