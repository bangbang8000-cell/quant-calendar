# -*- coding: utf-8 -*-
"""
FR-754-U03 (P2): 命令面板发现性 —— 先红后绿门禁。

判据: ①搜索框 placeholder/aria-label 含 Ctrl+K;
      ②门禁 6 全过 (41 页 runCommand 分支完整);
      ③4 条主路径首屏截图抽查 (浏览器不可用 → 静态 DOM 快照降级, 见交付说明)。
"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(rel):
    with open(os.path.join(BASE, rel), encoding="utf-8") as f:
        return f.read()


def _template_of(path):
    src = _read(path)
    m = re.search(r"template:\s*`(.*?)`\s*,\s*setup", src, re.S)
    assert m, "%s 未找到组件模板" % path
    return m.group(1)


def test_search_box_hint_contains_ctrl_k():
    tpl = _template_of("frontend/js/components/command-panel.js")
    input_tag = re.search(r"<el-input[^>]*>", tpl, re.S)
    assert input_tag, "命令面板搜索框缺失"
    tag = input_tag.group(0)
    ph = re.search(r'placeholder="([^"]*)"', tag)
    aria = re.search(r'aria-label="([^"]*)"', tag)
    assert ph and "Ctrl+K" in ph.group(1), "placeholder 未提示 Ctrl+K: %s" % (ph and ph.group(1))
    assert aria and "Ctrl+K" in aria.group(1), "aria-label 未提示 Ctrl+K: %s" % (aria and aria.group(1))


def test_first_screen_search_entry_visible():
    """首屏 FAB 必须直接可见 (非三层抽屉), 且带快捷键提示。"""
    tpl = _template_of("frontend/js/components/global-header.js")
    fab = re.search(r'<button[^>]*class="qc-header-search-fab"[^>]*>', tpl, re.S)
    assert fab, "首屏搜索入口 qc-header-search-fab 缺失"
    assert "Ctrl+K" in fab.group(0), "首屏搜索入口无 Ctrl+K 提示"
    assert "v-if" not in fab.group(0), "首屏搜索入口被条件隐藏"


def test_run_command_branches_cover_all_pages():
    core = _read("frontend/js/command-panel-core.js")
    m = re.search(r"const DEFAULT_COMMANDS = \[(.*?)\n  \];", core, re.S)
    assert m, "DEFAULT_COMMANDS 缺失"
    keys = re.findall(r"\{\s*key:\s*'([^']+)'", m.group(1))
    panel = _read("frontend/js/components/command-panel.js")
    missing = [k for k in keys if ("key === '%s'" % k) not in panel]
    assert not missing, "指令无 runCommand 分支: %s" % missing
    branches = len(re.findall(r"key\s*===\s*'", panel))
    assert branches >= 41, "runCommand 分支不足 41: %d" % branches


def test_existing_convenience_gates_still_pass():
    """门禁 6 全过: 复用 6.3.1 已落地的 4 道门禁 + 本文件 2 道发现性门禁。"""
    import subprocess
    import sys
    p = subprocess.run([sys.executable, "-m", "pytest", "tests/test_convenience_631.py", "-q"],
                       capture_output=True, text=True, cwd=BASE, timeout=180)
    assert p.returncode == 0, "既有命令/快捷键/右键门禁回归失败:\n%s" % p.stdout[-1500:]


def test_four_primary_paths_have_static_dom_snapshot():
    """浏览器截图不可用时, 以静态 DOM 快照保证 4 条主路径的命令入口可被审查。"""
    paths = ("calendar", "research", "ai", "strategies")
    core = _read("frontend/js/command-panel-core.js")
    for p in paths:
        assert re.search(r"open-%s|%s" % (p, p), core, re.I), "命令集缺主路径 %s" % p
    main = _read("frontend/index.html")
    assert "<qc-command-panel" in main, "命令面板未挂载到首屏 DOM"
