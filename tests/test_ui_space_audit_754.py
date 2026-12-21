# -*- coding: utf-8 -*-
"""
FR-754-V02 (P2): 空间效率静态审计入 CI —— 先红后绿门禁。

把 tests/e2e/ui_layout_audit.py 的「拉伸率 / 无效空白卡」判据做 Node/DOM 静态版:
  - CSS: 卡片类选择器 min-height 相对内容基线(200px)的拉伸率;
  - 模板: 无文本绑定 / 无子组件 / 非骨架的卡片视为无效空白卡。
输出 reports/ui-audit/space-latest.json; 由 pytest 纳入 gate:unit (无需改 gate 脚本)。
"""
import json
import os
import shutil
import subprocess
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(BASE, "frontend")
PROBE = os.path.join(BASE, "tests", "space_probe.js")
REPORT = os.path.join(BASE, "reports", "ui-audit", "space-latest.json")


def _run(css_dir=None, expect_ok=True, report_path=None):
    node = shutil.which("node")
    assert node, "未找到 node"
    env = os.environ.copy()
    if css_dir:
        env["QC_SPACE_CSS_DIR"] = css_dir
    else:
        env.pop("QC_SPACE_CSS_DIR", None)
    if report_path:
        env["QC_SPACE_REPORT"] = report_path
    else:
        env.pop("QC_SPACE_REPORT", None)
    p = subprocess.run([node, PROBE], capture_output=True, text=True, timeout=120, env=env)
    if expect_ok:
        assert p.returncode == 0, "space_probe.js 执行失败: %s" % p.stderr[:800]
        return json.loads(p.stdout)
    return p


def test_space_report_exists_and_metrics_pass():
    if os.path.exists(REPORT):
        os.remove(REPORT)
    data = _run()
    assert os.path.exists(REPORT), "未产出 reports/ui-audit/space-latest.json"
    with open(REPORT, encoding="utf-8") as f:
        saved = json.load(f)
    assert saved["stretchRatio"] == data["stretchRatio"], "报告与stdout不一致"
    assert data["stretchRatio"] <= 1.2, "拉伸率 %.3f > 1.2" % data["stretchRatio"]
    assert data["blankRatio"] == 0 and data["blankCards"] == 0, \
        "无效空白卡 %d/%d" % (data["blankCards"], data["totalCards"])
    assert data["totalCards"] > 100, "静态 DOM 覆盖卡片数过少: %d" % data["totalCards"]


def test_probe_is_browser_free():
    with open(PROBE, encoding="utf-8") as f:
        src = f.read()
    assert "playwright" not in src.lower() and "chromium" not in src.lower(), \
        "V02 静态审计不得依赖浏览器"
    assert "QC_SPACE_CSS_DIR" in src, "探针应支持 CSS 注入以验证改坏即红"


def test_negative_injection_min_height_280_is_detected():
    """注入 min-height:280px 到卡片规则 → 拉伸率必须 >1.2 / verdict=FAIL。"""
    with tempfile.TemporaryDirectory(prefix="qc-space-neg-") as tmp:
        for fn in os.listdir(os.path.join(FRONTEND, "css")):
            if not fn.endswith(".css"):
                continue
            with open(os.path.join(FRONTEND, "css", fn), encoding="utf-8") as f:
                css = f.read()
            if fn == "components.css":
                css = css.replace("  min-height: 72px;\n  cursor: pointer;",
                                  "  min-height: 280px;\n  cursor: pointer;")
            with open(os.path.join(tmp, fn), "w", encoding="utf-8") as f:
                f.write(css)
        data = _run(css_dir=tmp, report_path=os.path.join(tmp, "space-injected.json"))
        assert data["maxCardMinPx"] == 280, "注入未生效: max=%s" % data["maxCardMinPx"]
        assert data["stretchRatio"] > 1.2, "注入后拉伸率仍达标: %.3f" % data["stretchRatio"]
        assert data["verdict"] == "FAIL", "注入后 verdict 未置 FAIL"
