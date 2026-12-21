# -*- coding: utf-8 -*-
"""
FR-754-U01 (P1): 降级态 reason 可见 —— 先红后绿门禁。

判据:
  ①mock 两级失败触发降级, DOM 文案同时含 reason code / 来源名 / 截至时间三要素;
  ②抽样 5 个降级端点文案逐字一致;
  ③REALTIME_DEGRADED_TEXT 从裸字符串改为文案表引用, 前端无硬编码裸提示。

静态/Node 探针实现, 不依赖 Chromium (浏览器 CI 沙箱不可用)。
"""
import json
import os
import subprocess
import shutil

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(BASE, "frontend")
PROBE = os.path.join(BASE, "tests", "degraded_copy_probe.js")

ENDPOINTS = (
    "/api/market/indices",
    "/api/market/quotes",
    "/api/watchlist/quotes",
    "/api/market/ws/quotes",
    "/api/strategies/consensus",
)

# 逐字基准: 与文案表实现相互独立, 防止「表自己证明自己」
EXPECTED = {
    "/api/market/indices": "降级提示：reason=UPSTREAM_UNREACHABLE · 来源=akshare · 截至=2026-10-20 15:00:00 · 上游数据源不可达",
    "/api/market/quotes": "降级提示：reason=UPSTREAM_UNREACHABLE · 来源=tushare · 截至=2026-10-20 15:00:05 · 上游数据源不可达",
    "/api/watchlist/quotes": "降级提示：reason=NON_TRADING_HOURS · 来源=本地缓存 · 截至=2026-10-20 11:30:00 · 非交易时段，暂不推送",
    "/api/market/ws/quotes": "降级提示：reason=STALE_DATA · 来源=本地缓存 · 截至=2026-10-20 14:55:00 · 数据陈旧，仅供参考",
    "/api/strategies/consensus": "降级提示：reason=SIMULATED_DATA · 来源=模拟数据 · 截至=2026-10-20 15:00:00 · 模拟数据，不作为实盘依据",
}


def _probe():
    node = shutil.which("node")
    assert node, "未找到 node (CI 由 setup-node 安装)"
    p = subprocess.run([node, PROBE], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, "degraded_copy_probe.js 执行失败: %s" % p.stderr[:600]
    return json.loads(p.stdout)


def _read(rel):
    with open(os.path.join(FRONTEND, rel), encoding="utf-8") as f:
        return f.read()


def test_probe_covers_five_degraded_endpoints():
    data = _probe()
    notices = data["endpoints"]
    assert tuple(sorted(notices)) == tuple(sorted(ENDPOINTS)), "降级端点覆盖不足: %s" % sorted(notices)
    for path, expected in EXPECTED.items():
        assert notices[path] == expected, "%s 文案不一致: %r != %r" % (path, notices[path], expected)


def test_two_level_failure_shows_three_elements():
    """mock 两级失败 (akshare → tushare 均失败) → reason code + 来源 + 时间戳同时可见。"""
    notice = _probe()["twoLevelFailure"]
    assert "reason=UPSTREAM_UNREACHABLE" in notice, "缺 reason code: %s" % notice
    assert "来源=tushare" in notice, "缺来源名: %s" % notice
    assert "截至=2026-10-20 15:00:05" in notice, "缺截至时间: %s" % notice
    assert "上游数据源不可达" in notice, "缺降级说明: %s" % notice


def test_dom_template_binds_degraded_notice():
    """模板必须有绑定点, 否则文案表只停在 Node 层, 用户仍看不到。"""
    tpl = _read("js/components/ai/view-part2.js")
    assert "degradedNotice" in tpl, "实时报价降级条未绑定 degradedNotice()"
    assert "rt-degraded-text" in tpl, "降级文案节点缺失"
    rt = _read("js/watchlist/realtime.js")
    assert "_degCopy" in rt and "notice" in rt, "realtime.js 未走统一文案表格式化"
    app = _read("js/app-logic.js")
    assert "degradedNotice" in app, "degradedNotice 未暴露给页面 setup"


def test_core_degraded_text_is_table_reference():
    core = _read("js/core.js")
    assert "const REALTIME_DEGRADED_TEXT = '数据不可达'" not in core, "core.js 仍为裸字符串"
    assert "REALTIME_DEGRADED_TEXT" in core and "degradedCopy" in core and "_dc()" in core, \
        "REALTIME_DEGRADED_TEXT 未改为文案表引用"
    # 实时降级链路 (core / lifecycle / realtime) 的裸提示只允许出现在单一来源文案表中
    banned = ("数据不可达", "非交易时段，暂不推送", "上游数据源不可达", "实时不可用，不刷新")
    chain = ("js/core.js", "js/realtime-lifecycle-core.js", "js/watchlist/realtime.js")
    offenders = []
    for rel in chain:
        with open(os.path.join(FRONTEND, rel), encoding="utf-8") as f:
            src = f.read()
        for word in banned:
            if word in src:
                offenders.append("%s: %s" % (rel, word))
    assert not offenders, "实时降级链路存在游离硬编码提示: %s" % offenders


def test_freshness_contract_field_names_aligned_with_backend():
    """与 FR-754-D01 共用 stale/as_of/reason 契约, 禁止另造字段名。"""
    f = _probe()["freshness"]
    h = f["holdings"]
    assert h["stale"] is True and h["as_of"] == "2026-10-20", h
    assert "最近数据" in h["reason"], h
    assert h["source"] == "策略持仓" and h["empty"] is False, h
    t = f["timingSignal"]
    assert t["stale"] is True and t["as_of"] == "2026-10-20", t
    assert t["empty"] is True and t["code"] == "TIMING_SIGNAL_MISSING", t
    src = _read("js/watchlist/realtime.js")
    table = _read("js/degraded-copy.js")
    assert "fromMessage" in src, "实时链路未消费 degrade 文案表解析"
    assert "freshness" in table and "fromFreshness" in table, "实时链路未消费后端 freshness 契约"


def test_degraded_copy_module_loaded_before_core():
    main = _read("src/main.js")
    # FR-752-A03: 文案表不得静态进首屏闭包, 必须走动态 import() 懒加载
    assert "import('../js/degraded-copy.js')" in main, "src/main.js 未动态装配 degraded-copy.js"
    assert "import '../js/degraded-copy.js'" not in main, "degraded-copy.js 不得静态 import 进首屏"
    assert main.index("import('../js/degraded-copy.js')") < main.index("import '../js/core.js'"), \
        "degraded-copy.js 懒加载通道应早于 core.js 字符串出现"
