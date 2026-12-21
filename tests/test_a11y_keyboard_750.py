# -*- coding: utf-8 -*-
"""
FR-754-V01 (P1): 14 套主题键盘可达与焦点可见"实跑"(去浏览器) —— 先红后绿门禁。

Node 探针 tests/a11y_keyboard_probe.js:
  - 以最小 DOM shim 执行运行期唯一权威 frontend/js/themes.js, 得到明/暗 × 7 色相 = 14 套令牌;
  - 解析 CSS 级联, 得出 :focus-visible / 触控目标 / sticky 遮挡静态计算结果。
本 pytest 对 14×4 矩阵逐项断言 (outline / 焦点环对比度 ≥3:1 / 目标 ≥24px / 焦点不被 sticky 遮挡)。
不依赖 Chromium, 可直接进 gate:unit 阻塞。
"""
import json
import os
import shutil
import subprocess
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(BASE, "frontend")
PROBE = os.path.join(BASE, "tests", "a11y_keyboard_probe.js")


def _run(css_dir=None, expect_ok=True):
    node = shutil.which("node")
    assert node, "未找到 node (CI 由 setup-node 安装)"
    env = os.environ.copy()
    if css_dir:
        env["QC_A11Y_CSS_DIR"] = css_dir
    else:
        env.pop("QC_A11Y_CSS_DIR", None)
    p = subprocess.run([node, PROBE], capture_output=True, text=True, timeout=120, env=env)
    if expect_ok:
        assert p.returncode == 0, "a11y_keyboard_probe.js 执行失败: %s" % p.stderr[:800]
        return json.loads(p.stdout)
    return p


def _lum(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _contrast(fg, bg):
    a, b = _lum(fg), _lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def test_runtime_matrix_covers_14_themes():
    data = _run()
    cfg = data["configs"]
    assert len(cfg) == 14, "应为 14 套运行期主题, 实际 %d" % len(cfg)
    for mode in ("light", "dark"):
        for hue in (45, 220, 0, 140, 270, 320, -1):
            assert ("%s:%s" % (mode, hue)) in cfg, "缺主题 %s:%s" % (mode, hue)


def test_14x4_keyboard_matrix_all_green():
    failures = []
    for name, row in _run()["configs"].items():
        if not row["focusVisible"]:
            failures.append("%s: :focus-visible outline 缺失/none" % name)
        for bg_name in ("canvas", "card"):
            c = _contrast(row["ring"], row[bg_name])
            if c < 3.0:
                failures.append("%s: 焦点环/底(%s) %.2f < 3.0" % (name, bg_name, c))
        if row["targetMinPx"] < 24:
            failures.append("%s: 触控目标 %dpx < 24px (WCAG 2.2 2.5.8)" % (name, row["targetMinPx"]))
        if not row["stickySafe"]:
            failures.append("%s: 焦点被 sticky 遮挡 (WCAG 2.4.11)" % name)
    assert not failures, "14×4 键盘矩阵未全绿 (%d 项):\n  %s" % (len(failures), "\n  ".join(failures[:20]))


def test_probe_is_browser_free_and_ci_blockable():
    with open(PROBE, encoding="utf-8") as f:
        src = f.read()
    assert "playwright" not in src.lower() and "chromium" not in src.lower(), \
        "V01 探针不得依赖浏览器"
    assert "QC_A11Y_CSS_DIR" in src, "探针应支持注入式 CSS 目录以验证改坏即红"


def test_negative_injection_removing_focus_visible_is_detected():
    """注入: 把所有 :focus-visible 改名 → 14 套必须全部失去焦点可见判定。"""
    with tempfile.TemporaryDirectory(prefix="qc-a11y-neg-") as tmp:
        for fn in os.listdir(os.path.join(FRONTEND, "css")):
            if not fn.endswith(".css"):
                continue
            with open(os.path.join(FRONTEND, "css", fn), encoding="utf-8") as f:
                css = f.read()
            with open(os.path.join(tmp, fn), "w", encoding="utf-8") as f:
                f.write(css.replace(":focus-visible", ":focus-visible-BROKEN"))
        data = _run(css_dir=tmp)
        bad = [n for n, row in data["configs"].items() if row["focusVisible"]]
        assert not bad, "移除 focus-visible 后仍判定可见: %s" % bad
        # 注入只会打掉 focusVisible 一项, 其它维度仍须可算 (证明不是探针整体崩溃)
        assert data["configs"]["light:45"]["targetMinPx"] >= 24
