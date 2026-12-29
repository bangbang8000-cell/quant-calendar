# -*- coding: utf-8 -*-
"""v7.58.1 布局守卫（FR-7581-T01）

背景：v7.58.0 在重点跟踪行（CSS Grid，中栏/窄屏下子项**全部显式占格**）里直接插入了
未占格的 `.rt-row-quote`，被网格自动落到 28px 状态列，nowrap 溢出压在「评分」上。

三类断言锁住这类事故：
  1. 模板结构：`.focus-row` 直属子项固定白名单，`.rt-row-quote` 必须在 `.focus-row-metrics` 内；
  2. 全站约束：`.rt-row-quote` 只允许出现在可换行的白名单父容器内（重点跟踪 metrics / 评估历史 footer）；
  3. CSS 契约：`.focus-row-metrics` 具备 flex + wrap + min-width:0；`.detail-split` 与 `≤768px`
     下每个 `.focus-row` 直属子类都有显式 grid-row/grid-column；`.rt-signal-bar` / 自选报价块可换行。
"""
import os
import re

import pytest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FE = os.path.join(BASE, "frontend")
CSS_DIR = os.path.join(FE, "css")
JS_COMP_DIR = os.path.join(FE, "js", "components")

FOCUS_VIEW = os.path.join(JS_COMP_DIR, "focus-view.js")
HISTORY_RECORD = os.path.join(JS_COMP_DIR, "history-record.js")

# 允许作为 .focus-row 直属子项的类（顺序即布局顺序）
FOCUS_ROW_DIRECT_CLASSES = [
    "focus-row-status",
    "focus-row-name",
    "focus-row-tier",
    "focus-row-metrics",
    "focus-row-dir",
]
# 允许直接包含 .rt-row-quote 的父容器 class（都必须自带 flex-wrap 兜底）
RT_QUOTE_ALLOWED_PARENTS = {"focus-row-metrics", "history-footer"}

TAG_RE = re.compile(
    r'<(/?)([a-zA-Z][\w:-]*)((?:"[^"]*"|\'[^\']*\'|[^>"\'])*?)(/?)>', re.S)
VOID_TAGS = {"br", "hr", "img", "input", "meta", "link", "area", "base", "col", "embed", "source", "track", "wbr"}


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _classes(attrs):
    m = re.search(r'class="([^"]*)"', attrs)
    return m.group(1).split() if m else []


def _tree(src):
    """极简 HTML/Vue 模板树（节点含 tag/attrs/classes/parent/children）。模板无 <script>，够用。"""
    root = {"tag": "#root", "attrs": "", "classes": [], "parent": None, "children": []}
    stack = [root]
    for m in TAG_RE.finditer(src):
        closing, tag, attrs, selfclose = m.group(1), m.group(2).lower(), m.group(3), m.group(4)
        if closing:
            for i in range(len(stack) - 1, 0, -1):
                if stack[i]["tag"] == tag:
                    del stack[i:]
                    break
            continue
        node = {"tag": tag, "attrs": attrs, "classes": _classes(attrs),
                "parent": stack[-1], "children": []}
        stack[-1]["children"].append(node)
        if not selfclose and tag not in VOID_TAGS:
            stack.append(node)
    return root


def _walk(node):
    yield node
    for c in node["children"]:
        yield from _walk(c)


def _find_first(root, pred):
    for n in _walk(root):
        if pred(n):
            return n
    return None


def _focus_row_node():
    root = _tree(_read(FOCUS_VIEW))
    node = _find_first(root, lambda n: "focus-row" in n["classes"] and "focus-row-sm" not in n["classes"])
    assert node is not None, "focus-view.js 模板应包含 .focus-row"
    return node


# ---------------------------------------------------------------- 1. 模板结构
def test_focus_row_direct_children_whitelist():
    row = _focus_row_node()
    got = []
    for c in row["children"]:
        got.extend(cls for cls in c["classes"] if cls.startswith("focus-row-"))
    assert got == FOCUS_ROW_DIRECT_CLASSES, (
        ".focus-row 直属子项必须固定为 %s（新增子项须同步 CSS 显式占格并更新本白名单），实际 %s"
        % (FOCUS_ROW_DIRECT_CLASSES, got))
    assert all("rt-row-quote" not in c["classes"] for c in row["children"]), \
        "rt-row-quote 不得作为 .focus-row 直属子项（会落到 28px 状态列）"


def test_focus_row_metrics_holds_score_and_quote():
    row = _focus_row_node()
    metrics = next((c for c in row["children"] if "focus-row-metrics" in c["classes"]), None)
    assert metrics is not None, ".focus-row 应包含 .focus-row-metrics 子项"
    inner = []
    for c in metrics["children"]:
        inner.extend(c["classes"])
    assert "focus-row-score" in inner, ".focus-row-metrics 内应含 .focus-row-score"
    assert "rt-row-quote" in inner, ".focus-row-metrics 内应含 .rt-row-quote"


def test_rt_row_quote_only_in_allowed_parents():
    hits = 0
    for fn in sorted(os.listdir(JS_COMP_DIR)):
        if not fn.endswith(".js"):
            continue
        root = _tree(_read(os.path.join(JS_COMP_DIR, fn)))
        for n in _walk(root):
            if "rt-row-quote" not in n["classes"]:
                continue
            hits += 1
            parent = n["parent"]
            allowed = set(parent["classes"]) if parent else set()
            assert allowed & RT_QUOTE_ALLOWED_PARENTS, (
                "%s: .rt-row-quote 的父容器为 %s，只允许 %s（父容器必须 flex-wrap 且不参与显式 grid 占格）"
                % (fn, sorted(allowed), sorted(RT_QUOTE_ALLOWED_PARENTS)))
    assert hits >= 2, "应至少在重点跟踪与评估历史各出现 1 处 .rt-row-quote，实际 %d" % hits


# ---------------------------------------------------------------- 2. CSS 契约
def _rule(css, selector):
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css, re.S)
    return m.group(1) if m else ""


def test_focus_row_metrics_css_contract():
    css = _read(os.path.join(CSS_DIR, "layout.css"))
    base = _rule(css, ".focus-row-metrics")
    assert "display: flex" in base, ".focus-row-metrics 应为 flex 容器"
    assert "flex-wrap: wrap" in base, ".focus-row-metrics 必须可换行（防信号标签/窄宽叠字）"
    assert "min-width: 0" in base, ".focus-row-metrics 需 min-width:0 防 flex 子项撑破"
    ds = _rule(css, ".detail-split .focus-row-metrics")
    assert "grid-row: 2" in ds and "grid-column: 2" in ds, \
        ".detail-split 双栏模式必须显式放置 .focus-row-metrics 到 grid-row:2 / grid-column:2"


def _media_block(css, query, must_contain=".focus-row"):
    """按花括号配对取出含 must_contain 的 @media(query) 块正文（同一 query 可能有多个块）。"""
    for m in re.finditer(r"@media\s*\(\s*" + re.escape(query) + r"\s*\)\s*\{", css):
        i = m.end()
        depth = 1
        while i < len(css) and depth:
            if css[i] == "{":
                depth += 1
            elif css[i] == "}":
                depth -= 1
            i += 1
        body = css[m.end():i - 1]
        if must_contain in body:
            return body
    return ""


def test_focus_row_children_explicit_placement_both_modes():
    css = _read(os.path.join(CSS_DIR, "layout.css"))
    resp = _read(os.path.join(CSS_DIR, "responsive.css"))
    mobile_block = _media_block(resp, "max-width: 768px", ".focus-row")
    assert mobile_block, "responsive.css 应存在含 .focus-row 的 ≤768px 媒体查询块"
    for cls in FOCUS_ROW_DIRECT_CLASSES:
        ds = _rule(css, ".detail-split ." + cls)
        assert "grid-row" in ds and "grid-column" in ds, \
            ".detail-split .%s 缺少显式 grid-row/grid-column（未占格会被自动落位压字）" % cls
        mobile = _rule(mobile_block, "." + cls)
        assert "grid-row" in mobile and "grid-column" in mobile, \
            "≤768px 的 .%s 缺少显式 grid-row/grid-column" % cls


def test_realtime_blocks_wrap_fallback():
    tm = _read(os.path.join(CSS_DIR, "themes-market.css"))
    sig = _rule(tm, ".rt-signal-bar")
    assert "flex-wrap: wrap" in sig, ".rt-signal-bar 需 flex-wrap 兜底"
    wlq = _rule(tm, ".watchlist-quote")
    assert "flex-wrap: wrap" in wlq, ".watchlist-quote 需 flex-wrap 兜底"
    lay = _read(os.path.join(CSS_DIR, "layout.css"))
    dsq = _rule(lay, ".detail-split .watchlist-quote")
    assert "flex-wrap: wrap" in dsq, "双栏自选报价块需保持 flex-wrap: wrap"


def test_geometry_audit_script_present():
    script = os.path.join(BASE, "tests", "e2e", "layout_overlap_audit.py")
    assert os.path.isfile(script), "缺少几何审计脚本 tests/e2e/layout_overlap_audit.py"
    src = _read(script)
    for key in ("detector_sanity_legacy_focus", "focus_detail_split", "focus_mobile", "history_footer"):
        assert key in src, "几何审计脚本缺少场景 %s" % key
