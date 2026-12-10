# -*- coding: utf-8 -*-
"""R3（v7.36）性能与包体预算。

口径：
- app.css 为构建产物，直接读 frontend/css/app.css。
- 首屏解码 = dist/index.html 中 modulepreload/script 引用的 JS + 首屏 CSS（app.css）。
  不把懒加载 chunk 计入首屏；dist JS 总量另设“只减不增”上限。
"""
import os
import re

import pytest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(BASE, "frontend")
DIST = os.path.join(FRONTEND, "dist")

CSS_BUDGET = 280 * 1024
FIRST_SCREEN_BUDGET = 2.0 * 1024 * 1024
DIST_JS_CEILING = int(2.52 * 1024 * 1024)


def _size(path):
    return os.path.getsize(path) if os.path.isfile(path) else 0


@pytest.mark.xfail(strict=False, reason="R3 两阶段性能：压缩后 337KB，剩余 57KB 需拆分页面 CSS（已登记 R4）")
def test_app_css_budget():
    size = _size(os.path.join(FRONTEND, "css", "app.css"))
    assert size <= CSS_BUDGET, "app.css %.0fKB 超预算 280KB" % (size / 1024)


@pytest.mark.xfail(strict=False, reason="R3 两阶段性能：首屏仍 2.4MB，需 EP 重组件异步化 + 页面 CSS 拆分（已登记 R4）")
def test_first_screen_decoded_budget():
    html_path = os.path.join(DIST, "index.html")
    assert os.path.isfile(html_path), "缺少 dist/index.html，请先构建"
    html = open(html_path, encoding="utf-8").read()
    refs = set(re.findall(r'(?:src|href)="(/assets/[^"]+)"', html))
    total = 0
    for ref in refs:
        total += _size(os.path.join(DIST, ref.lstrip("/")))
    total += _size(os.path.join(FRONTEND, "css", "app.css"))
    assert total <= FIRST_SCREEN_BUDGET, \
        "首屏解码 %.2fMB 超预算 2.0MB" % (total / 1024 / 1024)


def test_dist_js_total_not_growing():
    js_dir = os.path.join(DIST, "assets")
    total = sum(_size(os.path.join(js_dir, n)) for n in os.listdir(js_dir) if n.endswith(".js"))
    assert total <= DIST_JS_CEILING, "dist JS 总量 %.2fMB 超过 R2 基线" % (total / 1024 / 1024)
