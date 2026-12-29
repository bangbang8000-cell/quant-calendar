#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.58.1 布局重叠审计（真实 CSS + 真实模板 DOM 结构，Playwright headless chromium）

背景（v7.58.0 现象）：
  重点跟踪 `.focus-row` 是 CSS grid。`.detail-split .focus-row` 与 ≤768px 媒体查询把
  各列显式放置到 grid-row/grid-column；v7.58 新增的 `.rt-row-quote` 没有放置规则，
  被自动放进第 2 行 28px 宽的状态列，且 `white-space: nowrap` 溢出绘制，压在
  「评分 xx」上（实机截图可见）。本脚本用真实 `frontend/css/app.css` + 模板同构 DOM
  做几何审计：取每个文字叶节点的 Range 客户区矩形，两两求交（>1px×1px 记重叠），
  并检测文字是否越出所在行容器右/下边界。

场景：
  - detector_sanity_legacy_focus : 未修复结构（score 与 rt-row-quote 同列自动落位）→ 必须检出重叠（验证检测器有效）
  - focus_detail_split / _narrow / focus_wide / focus_mobile : 当前模板结构 → 必须 0 重叠
  - history_footer / watchlist_quote / stock_strip : v7.58 其它接入点 → 必须 0 重叠

用法：
  python tests/e2e/layout_overlap_audit.py [--json-out path] [--screenshots dir]
退出码：0 全过 / 1 有失败 / 2 环境缺 Playwright
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FE = os.path.join(ROOT, "frontend")

CSS_FILES = {
    "/static/lib/element-plus.css": os.path.join(FE, "lib", "element-plus.css"),
    "/static/css/app.css": os.path.join(FE, "css", "app.css"),
}


LEGACY_DOM = False


def _focus_row(metrics_wrapped=None, with_signal=True, name="海利得", code="002206.SZ"):
    if metrics_wrapped is None:
        metrics_wrapped = not LEGACY_DOM
    """模板同构的 .focus-row（metrics_wrapped=True 为修复后结构：score+quote 收进 .focus-row-metrics）。"""
    tier = '<span class="focus-row-tier"><span class="el-tag el-tag--success el-tag--small">买入</span></span>'
    score = '<span class="focus-row-score" data-audit="score">评分 77.4</span>'
    sig = '<span class="rt-warn-tag" data-audit="signal">放量预警</span>' if with_signal else ""
    quote = ('<span class="rt-row-quote">'
             '<span class="is-up" data-audit="price">4.96</span>'
             '<span class="is-up" data-audit="pct">+1.74%</span>' + sig + '</span>')
    dir_ = '<span class="focus-row-dir" data-audit="dir">震荡</span>'
    head = (
        '<span class="focus-row-status"><span class="qc-status-dot is-success"></span></span>'
        '<span class="focus-row-name">%s <span class="color-secondary">(%s)</span></span>' % (name, code)
        + tier
    )
    if metrics_wrapped:
        body = '<span class="focus-row-metrics">' + score + quote + '</span>'
    else:
        body = score + quote
    return '<div class="focus-row">' + head + body + dir_ + '</div>'


# ---------------------------------------------------------------- 场景构造
def stage_legacy_focus():
    return ('<div class="detail-split" style="display:block;width:420px">'
            '<div class="detail-split-list">' + _focus_row(metrics_wrapped=False) + '</div></div>')


def stage_focus_split():
    return ('<div class="detail-split" style="display:block;width:420px">'
            '<div class="detail-split-list">'
            + _focus_row() + _focus_row(name="招商银行", code="600036.SH")
            + '</div></div>')


def stage_focus_split_narrow():
    return ('<div class="detail-split" style="display:block;width:320px">'
            '<div class="detail-split-list">' + _focus_row() + '</div></div>')


def stage_focus_wide():
    return ('<div class="card" style="width:1200px">' + _focus_row() + _focus_row(name="唐山港", code="601000.SH") + '</div>')


def stage_focus_mobile():
    return ('<div class="card" style="width:360px">' + _focus_row() + '</div>')


def stage_history_footer():
    item = (
        '<div class="ai-history-item"><div class="history-content"><div class="history-footer">'
        '<span class="history-time" data-audit="time">17:30</span>'
        '<span class="history-provider" data-audit="prov">bot</span>'
        '<span class="history-dims" data-audit="dims">9维度分析</span>'
        '<span class="rt-row-quote">'
        '<span class="is-up" data-audit="price">4.96</span>'
        '<span class="is-up" data-audit="pct">+1.74%</span>'
        '<span class="rt-warn-tag" data-audit="signal">放量预警</span></span>'
        '</div></div></div>'
    )
    return '<div class="detail-split" style="display:block;width:242px">' + item + '</div>'


def stage_watchlist_quote():
    item = (
        '<div class="watchlist-item">'
        '<div class="watchlist-info"><span class="wl-name">海利得 002206.SZ</span>'
        '<span class="wl-score">评分 77.4</span></div>'
        '<div class="watchlist-quote">'
        '<span class="quote-price" data-audit="price">4.96</span>'
        '<span class="quote-pct" data-audit="pct">+1.74%</span>'
        '<span class="quote-meta" data-audit="vr">量比 3.63</span>'
        '<span class="quote-meta" data-audit="rs">涨速 1.20%</span>'
        '<span class="rt-warn-tag" data-audit="signal">放量预警</span>'
        '<span class="quote-delay-tag" data-audit="delay">延迟</span>'
        '</div>'
        '<div class="watchlist-actions"><span class="wl-btn-label">详情</span></div>'
        '</div>'
    )
    return '<div class="detail-split" style="display:block;width:420px">' + item + '</div>'


def stage_stock_strip():
    inner = (
        '<div class="rt-stock-strip">'
        '<span class="rt-stock-title" data-audit="title">实时行情</span>'
        '<span class="rt-stock-price is-up" data-audit="price">4.96</span>'
        '<span class="rt-stock-pct is-up" data-audit="pct">+1.74%</span>'
        '<span class="quote-meta" data-audit="vr">量比 3.63</span>'
        '<span class="quote-meta" data-audit="rs">涨速 1.20%</span>'
        '<span class="rt-warn-tag" data-audit="signal">放量预警</span>'
        '<span class="rt-stock-time" data-audit="time">更新 14:35:02</span>'
        '</div>'
    )
    return '<div class="card" style="width:320px">' + inner + '</div>'


SCENARIOS = [
    # (名称, 构造, 期望是否检出重叠, 视口宽)
    ("detector_sanity_legacy_focus", stage_legacy_focus, True, 1280),
    ("focus_detail_split", stage_focus_split, False, 1280),
    ("focus_detail_split_narrow", stage_focus_split_narrow, False, 1280),
    ("focus_wide", stage_focus_wide, False, 1280),
    ("focus_mobile", stage_focus_mobile, False, 390),
    ("history_footer", stage_history_footer, False, 1280),
    ("watchlist_quote", stage_watchlist_quote, False, 1280),
    ("stock_strip", stage_stock_strip, False, 1280),
]

MEASURE_JS = r"""
() => {
  const root = document.getElementById('stage-root');
  const leaves = [...root.querySelectorAll('[data-audit]')];
  const items = leaves.map(el => {
    const range = document.createRange();
    range.selectNodeContents(el);
    let rects = [...range.getClientRects()].filter(r => r.width > 0 && r.height > 0);
    if (!rects.length) { const b = el.getBoundingClientRect(); rects = [b]; }
    rects = rects.map(r => ({x: r.x, y: r.y, w: r.width, h: r.height}));
    return {el, name: el.getAttribute('data-audit'), rects,
            overflowX: el.scrollWidth - el.clientWidth};
  });
  const overlaps = [];
  for (let i = 0; i < items.length; i++) {
    for (let j = i + 1; j < items.length; j++) {
      for (const a of items[i].rects) for (const b of items[j].rects) {
        const ix = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
        const iy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
        if (ix > 1 && iy > 1) overlaps.push({a: items[i].name, b: items[j].name, w: +ix.toFixed(1), h: +iy.toFixed(1)});
      }
    }
  }
  // 行容器边界溢出（文字绘制越过所在行 box）
  const rows = [...root.querySelectorAll('.focus-row, .history-footer, .watchlist-item, .rt-stock-strip')];
  const outOfBounds = [];
  for (const row of rows) {
    const rr = row.getBoundingClientRect();
    for (const it of items) {
      if (!row.contains(it.el)) continue;
      for (const r of it.rects) {
        if (r.x + r.w > rr.right + 1 || r.x < rr.left - 1 || r.y + r.h > rr.bottom + 1) {
          outOfBounds.push({item: it.name, row: row.className});
        }
      }
    }
  }
  const perItemOverflow = items.filter(i => i.overflowX > 1).map(i => ({name: i.name, overflowX: i.overflowX}));
  return {overlaps, outOfBounds, perItemOverflow};
}
"""


def build_html(stage_html):
    return (
        "<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
        "<link rel='stylesheet' href='http://qc.local/static/lib/element-plus.css'>"
        "<link rel='stylesheet' href='http://qc.local/static/css/app.css'>"
        "<style>body{margin:0;padding:16px;background:#fff;font-family:sans-serif}"
        "#stage-root{display:block}</style></head><body>"
        "<div id='stage-root'>" + stage_html + "</div></body></html>"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-out", default="")
    ap.add_argument("--screenshots", default="")
    ap.add_argument("--legacy-dom", action="store_true",
                    help="按 v7.58.0 模板结构（score/rt-row-quote 为 .focus-row 直属子项）渲染，用于复现修复前重叠")
    args = ap.parse_args()
    global LEGACY_DOM
    LEGACY_DOM = bool(args.legacy_dom)

    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # pragma: no cover
        print("SKIP: 未安装 Playwright:", e)
        return 2

    results = []
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--no-proxy-server"])
        for name, builder, expect_overlap, vw in SCENARIOS:
            ctx = browser.new_context(viewport={"width": vw, "height": 900})
            page = ctx.new_page()

            def _handle(route, _body=None):
                url = route.request.url
                path = url.split("qc.local", 1)[1].split("?", 1)[0]
                if path == "/harness.html":
                    return route.fulfill(status=200, content_type="text/html; charset=utf-8",
                                         body=build_html(builder()))
                if path in CSS_FILES and os.path.exists(CSS_FILES[path]):
                    return route.fulfill(status=200, content_type="text/css; charset=utf-8",
                                         body=open(CSS_FILES[path], "rb").read())
                return route.fulfill(status=404, body="")

            page.route("http://qc.local/**", _handle)
            page.goto("http://qc.local/harness.html", wait_until="load")
            page.wait_for_timeout(120)
            m = page.evaluate(MEASURE_JS)
            if args.screenshots:
                os.makedirs(args.screenshots, exist_ok=True)
                page.screenshot(path=os.path.join(args.screenshots, name + ".png"), full_page=True)
            detected = bool(m["overlaps"]) or bool(m["outOfBounds"])
            ok = detected if expect_overlap else (not detected and not m["perItemOverflow"])
            rec = {"scenario": name, "expect_overlap_legacy": expect_overlap,
                   "overlaps": m["overlaps"][:12], "outOfBounds": m["outOfBounds"][:12],
                   "perItemOverflow": m["perItemOverflow"][:12], "ok": ok}
            results.append(rec)
            print(("[PASS] " if ok else "[FAIL] ") + name
                  + " overlaps=%d outOfBounds=%d overflow=%d"
                  % (len(m["overlaps"]), len(m["outOfBounds"]), len(m["perItemOverflow"])))
            if m["overlaps"]:
                for o in m["overlaps"][:4]:
                    print("        overlap: %s x %s  (%sx%s px)" % (o["a"], o["b"], o["w"], o["h"]))
            if not ok:
                failures.append(name)
            ctx.close()
        browser.close()

    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
    print("RESULT:", "PASS" if not failures else "FAIL " + ",".join(failures))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
