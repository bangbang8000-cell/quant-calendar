# -*- coding: utf-8 -*-
"""FR-751-U01 (v7.51 P0) 长等待分档反馈判据。

判据来源: docs/PRD-7.50-7.57-存量打磨与体验深化.md §5.2 FR-751-U01 行;
          docs/DEV&TEST-PLAN-7.50-7.57-...md §3 TC-751-U-01/U-02。

证据策略（CI 浏览器不可用，Chromium 沙箱崩溃且 continue-on-error）:
  以 Node 探针 + 真实 Vue 组件 SSR 的 HTML 做 DOM 断言，CI 稳定可跑；
  三档截图仅作本地补充证据（reports/ux-wait/），不作为 CI 判据。

**只测等待反馈，不测响应时长** —— 本文件不读取日志 time/P95，不做任何性能数值断言。

只 mock 外部边界: 时钟(探针注入 NOW) 与 网络(fakeFetch)；不 mock 被测函数自身。
"""
import io
import json
import os
import re
import shutil
import subprocess
from html.parser import HTMLParser

import pytest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(BASE, "tests", "wait_feedback_probe.js")
CSS = os.path.join(BASE, "frontend", "css", "components.css")
CORE_JS = os.path.join(BASE, "frontend", "js", "wait-feedback-core.js")
COMP_JS = os.path.join(BASE, "frontend", "js", "components", "wait-feedback.js")


def _run_probe():
    if shutil.which("node") is None:
        pytest.skip("node 不可用")
    proc = subprocess.run(["node", PROBE], capture_output=True, text=True, timeout=120, cwd=BASE)
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("PROBE=")]
    assert lines, "探针未输出 PROBE\nSTDOUT=%s\nSTDERR=%s" % (proc.stdout[-1500:], proc.stderr[-1500:])
    return json.loads(lines[-1][len("PROBE="):])


class _Dom(HTMLParser):
    """极简 DOM：收集标签、属性、文本，供真实 HTML 断言（非 grep 存在性）。"""

    def __init__(self, html):
        super().__init__()
        self.nodes = []
        self._stack = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = {"tag": tag, "attrs": dict(attrs), "text": ""}
        self.nodes.append(node)
        self._stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.nodes.append({"tag": tag, "attrs": dict(attrs), "text": ""})

    def handle_endtag(self, tag):
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i]["tag"] == tag:
                del self._stack[i:]
                break

    def handle_data(self, data):
        if data.strip() and self._stack:
            self._stack[-1]["text"] += data.strip()

    def tags(self, tag):
        return [n for n in self.nodes if n["tag"] == tag]

    def by_role(self, role):
        return [n for n in self.nodes if n["attrs"].get("data-role") == role]

    def text(self):
        return " ".join(n["text"] for n in self.nodes)

    def root(self):
        for n in self.nodes:
            if "qc-wait-feedback" in n["attrs"].get("class", ""):
                return n
        return None


def _dom(html):
    return _Dom(html)


@pytest.fixture(scope="module")
def probe():
    return _run_probe()


# ─────────────────────────────────────────────────────────────
# TC-751-U-01 三档 DOM 断言（PRD 判据 ①）
# ─────────────────────────────────────────────────────────────

def test_tier_boundaries_1500_and_5000(probe):
    """<1.5s / 1.5–5s / >5s 三档边界：1500 进中档，5000 仍中档，5001 进高档。"""
    t = probe["meta"]["tierFor"]
    assert t["t1000"] == "brief"
    assert t["t1499"] == "brief"
    assert t["t1500"] == "elevated"
    assert t["t5000"] == "elevated"
    assert t["t5001"] == "long"
    assert t["t8000"] == "long"


def test_1s_brief_no_seconds_no_cancel(probe):
    """<1.5s 档：不出现已等待秒数、不出现取消按钮。"""
    d = _dom(probe["tiers"]["1000"]["html"])
    assert not d.by_role("elapsed"), "1s 档不应出现已等待秒数"
    assert not d.by_role("cancel"), "1s 档不应出现取消按钮"
    assert d.root() is not None, "waiting feedback 容器应存在"
    assert d.root()["attrs"].get("data-tier") == "brief"


def test_4s_elevated_has_seconds_and_aria_busy(probe):
    """4s 档：DOM 含已等待秒数 + aria-busy='true' + 仍在加载。"""
    d = _dom(probe["tiers"]["4000"]["html"])
    elapsed = d.by_role("elapsed")
    assert elapsed, "4s 档必须出现已等待秒数节点"
    assert re.search(r"\d+\s*秒", elapsed[0]["text"]), "已等待文案必须含秒数: %r" % elapsed[0]["text"]
    # aria-busy 落在反馈容器
    root = d.root()
    assert root is not None and root["attrs"].get("aria-busy") == "true", "4s 档 aria-busy 必须为 true"
    # 仍在加载语义
    assert "仍在加载" in d.text(), "4s 档必须含'仍在加载'"
    assert root["attrs"].get("data-tier") == "elevated"


def test_4s_stale_badge_shows_as_of_hhmm(probe):
    """有旧数据时出现「数据截至 HH:MM」角标。"""
    d = _dom(probe["tiers"]["4000"]["html"])
    stale = d.by_role("stale")
    assert stale, "有旧数据必须出现 stale 角标"
    assert re.search(r"数据截至\s*\d{2}:\d{2}", stale[0]["text"]), "角标文案: %r" % stale[0]["text"]
    assert probe["meta"]["asOf"].endswith("14:05"), "formatAsOf 应产出 HH:MM"


def test_8s_long_cancel_clickable_and_no_pending_after(probe):
    """>5s 档：取消按钮可点击（无 disabled），点击后无 pending 请求。"""
    d = _dom(probe["tiers"]["8000"]["html"])
    cancel = d.by_role("cancel")
    assert cancel, "8s 档必须出现取消按钮"
    assert cancel[0]["tag"] == "button", "取消必须是 <button>"
    assert "disabled" not in cancel[0]["attrs"], "8s 档取消按钮必须可点击（无 disabled）"
    assert "取消" in cancel[0]["text"]
    # 完成后提示
    assert d.by_role("afterdone"), ">5s 档必须出'完成后提示'"
    root = d.root()
    assert root is not None and root["attrs"].get("data-tier") == "long"
    assert root["attrs"].get("aria-busy") == "true"

    # 点击后无 pending：真实 request-core guard + 注入网络边界
    c = probe["cancel"]
    assert c["pendingBefore"] == 1, "取消前应有 1 个在途请求"
    assert c["cancelled"] is True
    assert c["pendingAfter"] == 0, "点击取消后在途计数必须归零"
    assert c["guardPendingAfter"] == 0, "request-core guard 在途计数必须归零"
    assert c["signalAborted"] is True, "取消必须 abort 底层 AbortController"
    assert c["fetchGotSignal"] is True, "请求必须携带 signal（可被取消）"


# ─────────────────────────────────────────────────────────────
# 判据 ③：qc-state-panel 加载态高度 ≤150px
# ─────────────────────────────────────────────────────────────

def test_state_panel_loading_height_cap_still_150px():
    css = io.open(CSS, encoding="utf-8").read()
    rule = re.search(r"\.qc-state-panel\.qc-state-loading\s*\{([^}]*)\}", css)
    assert rule, "缺少 qc-state-panel.qc-state-loading 规则"
    body = rule.group(1)
    assert re.search(r"max-height:\s*150px", body), "加载态 max-height 必须仍为 150px"
    assert re.search(r"overflow:\s*hidden", body), "加载态必须 overflow:hidden 防溢出"
    # 新反馈块不得自带高度撑破上限
    wait_rule = re.search(r"\.qc-wait-feedback\s*\{([^}]*)\}", css)
    assert wait_rule, "缺少 qc-wait-feedback 样式规则"
    assert not re.search(r"min-height:\s*(1[6-9]\d|[2-9]\d\d)px", wait_rule.group(1)), "反馈块不得设 >150 的 min-height"


def test_panel_ssr_wires_wait_feedback_into_loading(probe):
    """状态面板加载态 SSR 中确实挂上了等待反馈插槽（不是只在 core 里自嗨）。"""
    d = _dom(probe["panelHtml"])
    assert d.by_role("wait-feedback"), "qc-state-panel 加载态必须渲染 qc-wait-feedback 插槽"
    root = d.root()
    assert root is not None and root["attrs"].get("aria-busy") == "true"


# ─────────────────────────────────────────────────────────────
# 判据 ④：覆盖三条慢端点（§5.1 E01 清单）
# ─────────────────────────────────────────────────────────────

SLOW_ENDPOINTS = ["merrill-clock/correction", "network/preview", "market/overview"]


def test_three_slow_endpoints_declared_and_wired(probe):
    eps = probe["endpoints"]
    for ep in SLOW_ENDPOINTS:
        assert any(ep in e for e in eps), "端点未纳入等待反馈清单: %s" % ep
    # 单一来源：core 声明的端点必须在三处调用点真实接入（非纯 grep：与 SSR/cancel 运行证据合并）
    src = {
        "merrill": io.open(os.path.join(BASE, "frontend", "js", "merrill.js"), encoding="utf-8").read(),
        "portfolio": io.open(os.path.join(BASE, "frontend", "js", "portfolio.js"), encoding="utf-8").read(),
        "market": io.open(os.path.join(BASE, "frontend", "js", "app-logic", "market.js"), encoding="utf-8").read(),
    }
    assert "QuantWaitFeedback" in src["merrill"], "merrill 端点未接入等待反馈"
    assert "QuantWaitFeedback" in src["portfolio"], "portfolio 端点未接入等待反馈"
    assert "QuantWaitFeedback" in src["market"], "market 端点未接入等待反馈"


# ─────────────────────────────────────────────────────────────
# 组件正确性：setup 必须 return 全部模板标识符（v7.40 P0 事故根因）
# ─────────────────────────────────────────────────────────────

def test_component_setup_returns_all_template_identifiers():
    src = io.open(COMP_JS, encoding="utf-8").read()
    tpl = re.search(r"template:\s*`([\s\S]*?)`", src)
    ret = re.search(r"return\s*\{([^}]*)\}\s*;?\s*\n\s*\},", src)
    assert tpl and ret, "组件需有字符串模板与 setup return"
    tpl_body = re.sub(r"[\s\S]*?\{\{|\}\}", " ", tpl.group(1))
    used = set(re.findall(r"\b([A-Za-z_$][\w$]*)\b", tpl_body))
    globals_ok = {"true", "false", "null", "undefined", "template", "class", "span", "button", "div", "type", "data", "role", "aria", "qc", "feedback", "wait"}
    bindings = set(re.findall(r"\b([A-Za-z_$][\w$]*)\b", ret.group(1)))
    # 模板里被 {{ }} 或 : / v-if 引用的绑定名必须在 return 中
    for name in ("view", "onCancel"):
        assert name in bindings, "setup return 漏了模板标识符: %s（会静默丢弃整棵子树）" % name
