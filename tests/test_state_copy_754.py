# -*- coding: utf-8 -*-
"""
FR-754-U02 (P1): 四态文案统一表 —— 先红后绿门禁。

判据:
  ①门禁扫描 10 个二级页: state.* 引用率 100%、零游离硬编码、5 语 key 集合一致;
  ②REGEN 指纹同步通过 (在自验证阶段实跑 QC_PARITY_REGEN=1)。

单一来源: frontend/js/state-copy.js (loading/empty/error/offline/degraded × 5 语)。
"""
import json
import os
import shutil
import subprocess

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(BASE, "frontend")
PROBE = os.path.join(BASE, "tests", "state_copy_probe.js")

LOCALES = ("zh-CN", "en", "ja", "ko", "zh-TW")
STATES = ("loading", "empty", "error", "offline", "degraded")
PAGES = (
    "ai/view-part1.js", "ai/view-part2.js", "calendar-page.js", "focus-view.js",
    "research/view-part1.js", "research/view-part2.js", "shortterm/view-part1.js",
    "shortterm/view-part2.js", "strategies/view-part1.js", "system/view-part1.js",
)
CANONICAL = tuple(k for s in STATES for k in ("state.%s" % s, "state.%s.desc" % s))


def _probe():
    node = shutil.which("node")
    assert node, "未找到 node"
    p = subprocess.run([node, PROBE], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, "state_copy_probe.js 执行失败: %s" % p.stderr[:600]
    return json.loads(p.stdout)


def _read(rel):
    with open(os.path.join(BASE, rel), encoding="utf-8") as f:
        return f.read()


def test_state_copy_table_valid_five_states_five_locales():
    data = _probe()
    assert data["validate"]["ok"], "state-copy 自检失败: %s" % data["validate"]["errors"]
    for locale in LOCALES:
        keys = tuple(sorted(data["copy"][locale]))
        assert keys == tuple(sorted(CANONICAL)), "%s key 集合不一致: %s" % (locale, keys)
    key_sets = [tuple(sorted(data["copy"][l])) for l in LOCALES]
    assert len(set(key_sets)) == 1, "5 语 key 集合不一致"


def test_locale_packages_delegate_to_single_source():
    """规范 10 个 key 只允许出现在 state-copy.js, 语言包必须委托, 不得再抄一份。"""
    data = _probe()
    assert data["delegation"]["all"], "语言包未全部委托 state-copy: %s" % data["delegation"]["missing"]
    for locale in LOCALES:
        src = _read("frontend/js/locales/%s.js" % locale)
        offenders = [k for k in CANONICAL if ("'%s'" % k) in src]
        assert not offenders, "%s.js 仍有硬编码规范 key: %s" % (locale, offenders)


def test_ten_secondary_pages_state_refs_100_percent():
    data = _probe()
    pages = data["pages"]
    assert tuple(sorted(pages)) == tuple(sorted(PAGES)), "10 页扫描范围不符: %s" % sorted(pages)
    bad = []
    for page in PAGES:
        row = pages[page]
        if row["panels"] == 0:
            continue
        if row["compliant"] != row["panels"]:
            bad.append("%s %d/%d" % (page, row["compliant"], row["panels"]))
        assert not row["hardcoded"], "%s 仍有游离硬编码状态文案: %s" % (page, row["hardcoded"])
    assert not bad, "state.* 引用率非 100%%: %s" % bad


def test_page_level_copy_overrides_removed():
    research = _read("frontend/js/components/research-page.js")
    assert "function researchEmptyText" not in research, "researchEmptyText 局部覆盖未删除"
    view = _read("frontend/js/components/research/view-part1.js")
    assert "strategiesErrorText" not in view, "strategiesErrorText 局部覆盖仍在模板中"


def test_state_panel_defaults_from_table():
    """组件默认值也必须来自单一来源, 否则页面不传 title 时又回到裸文案。"""
    src = _read("frontend/js/state-panel-core.js")
    assert "state-copy" in src, "state-panel-core.js 未引用 state-copy 单一来源"
    main = _read("frontend/src/main.js")
    assert "import('../js/state-copy.js')" in main, "state-copy.js 应走动态 import() 懒加载 (FR-752-A03)"
    assert "import '../js/state-copy.js'" not in main, "state-copy.js 不得静态进首屏闭包"
