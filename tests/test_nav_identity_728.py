# -*- coding: utf-8 -*-
"""v7.28.1 缺陷回归: 一级菜单「成员级」归属。

背景:
  v7.28 把「策略共识榜」从 strategies 迁到 calendar 菜单下, 但内部渲染坐标仍是
  page=strategies/sub=consensus。旧激活态判定只看 page (activePages.indexOf),
  导致 page=strategies 同时命中两个一级 → 侧栏粘连高亮, 顶栏/标题跳到策略概览。
  修复: nav-merge-core 增加 memberOwner/activePrimary/primaryActive, 以 (page, sub) 判定。

另: v7.28.1「系统配置」与「基础配置」合并 — system.feature 不再作为二级成员,
   旧深链经 LEGACY_SUB 重定向到 system.config。
"""
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FE = os.path.join(ROOT, "frontend")


def _node(expr):
    src = os.path.join(FE, "js", "nav-merge-core.js")
    prelude = "var window = global;\nwindow.__core = require(%s);\n" % json.dumps(src)
    script = prelude + "process.stdout.write(JSON.stringify((function(){" + expr + "})()));"
    r = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, f"node 执行失败: {r.stderr[:400]}"
    return json.loads(r.stdout)


def test_consensus_member_owner_is_calendar():
    """共识榜(内部坐标 strategies/consensus)必须归属量化日历。"""
    out = _node(r"""
      var N = window.__core;
      return {
        owner: N.memberOwner('strategies', 'consensus'),
        active: N.activePrimary('strategies', 'consensus'),
        calActive: N.primaryActive('calendar', 'strategies', 'consensus'),
        stratActive: N.primaryActive('strategies', 'strategies', 'consensus')
      };
    """)
    assert out["owner"] == "calendar"
    assert out["active"] == "calendar"
    assert out["calActive"] is True
    assert out["stratActive"] is False, "策略概览不得与量化日历同时高亮"


def test_strategies_members_still_own_strategies():
    out = _node(r"""
      var N = window.__core;
      return {
        overview: N.activePrimary('strategies', 'overview'),
        timing: N.activePrimary('strategies', 'timing'),
        noSub: N.activePrimary('strategies', ''),
        ownerNoSub: N.memberOwner('strategies', '')
      };
    """)
    assert out["overview"] == "strategies"
    assert out["timing"] == "strategies"
    # 无 sub: 按落地成员判定 → 策略概览首成员是 strategies
    assert out["noSub"] == "strategies"
    assert out["ownerNoSub"] == "strategies"


def test_calendar_and_other_primaries_unaffected():
    out = _node(r"""
      var N = window.__core;
      return {
        cal: N.activePrimary('calendar', 'calendar'),
        pool: N.activePrimary('calendar', 'pool'),
        research: N.activePrimary('research', 'research-history'),
        ops: N.activePrimary('ops', 'execution'),
        system: N.activePrimary('system', 'config')
      };
    """)
    assert out == {
        "cal": "calendar", "pool": "calendar", "research": "research",
        "ops": "ops", "system": "system",
    }


def test_system_feature_merged_into_config():
    """v7.28.1: 基础配置并入系统配置 — 旧深链 #system/feature 重定向到 config。"""
    out = _node(r"""
      var N = window.__core;
      var sys = N.primaryByKey('system');
      return {
        keys: sys.members.map(function (m) { return m.key; }),
        legacy: N.legacyToNew('system', 'feature'),
        normalized: N.normalize('system', 'feature'),
        hash: N.toHash('system', 'feature')
      };
    """)
    assert "feature" not in out["keys"], "基础配置不再作为独立二级成员"
    assert "config" in out["keys"]
    assert out["legacy"] == {"primary": "system", "subKey": "config"}
    assert out["normalized"] == {"page": "system", "sub": "config"}
    assert out["hash"] == "#system/config"
