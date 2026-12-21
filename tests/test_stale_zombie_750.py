#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-750-O02 数据新鲜度僵尸态治理 — 先红后绿判据 (TC-750-O-04/05)。

纪律: grade_health_cycle / run_cycle 真跑; 仅注入外部数据源 (freshness/巡检 findings)。
本 FR 只做"可见可追", 不改数据管道、不灌数。
"""
from datetime import datetime, timedelta

NOW = datetime(2026, 12, 18, 10, 0, 0)


def _zombie_cycle(streak=1):
    d = {
        "asset_id": "strategy_holdings", "name": "策略持仓",
        "latest_date": "2026-10-20", "expected_latest": "2026-12-18",
        "pipeline": "策略持仓补数管道",
        "reason": "自愈动作已完成但复检仍 stale: 上游缺 12 月数据, 需补数",
        "unresolved_streak": streak,
    }
    return {
        "ts": NOW.isoformat(timespec="seconds"), "dry_run": False,
        "findings": [{"kind": "stale_asset", "severity": "warning", **d}],
        "findings_count": 1,
        "heal_attempted": 2, "heal_ok": 2, "heal_failed": 0, "resolved": 0,
        "still_affected": ["strategy_holdings"],
        "still_details": [d],
        "unresolved_streak": {"strategy_holdings": streak},
        "healthy": False,
    }


def test_still_alert_carries_asset_name_and_ownership():
    """判据①: still=1 → 标题含'自愈未解决资产'与资产名; message 含责任管道/日期。"""
    from reliability import alerts
    out = alerts.grade_health_cycle(_zombie_cycle(streak=1))
    still = [a for a in out if "自愈未解决资产" in a["title"]]
    assert still, out
    a = still[0]
    assert a["level"] == "warning"
    assert "策略持仓" in a["title"], f"标题需含具体资产名: {a['title']}"
    assert "2026-10-20" in a["message"]
    assert "策略持仓补数管道" in a["message"]


def test_consecutive_unresolved_escalates_critical():
    """判据④(负向): 连续 N 轮 resolved=0 → critical; 低于阈值仍 warning (改坏即红)。"""
    from reliability import alerts
    n = alerts.ZOMBIE_CRITICAL_STREAK
    assert isinstance(n, int) and n >= 2
    high = [a for a in alerts.grade_health_cycle(_zombie_cycle(streak=n))
            if "自愈未解决资产" in a["title"]]
    assert high and high[0]["level"] == "critical", "连续未解决应升级 critical"
    low = [a for a in alerts.grade_health_cycle(_zombie_cycle(streak=1))
           if "自愈未解决资产" in a["title"]]
    assert low and low[0]["level"] == "warning"


def test_zombie_report_is_readonly_and_actionable():
    """判据③: 只读查询列出 still 资产 / 最近数据日期 / 责任管道 / 期望补齐时间 / 原因。"""
    from reliability import heal
    rows = heal.stale_zombie_report(_zombie_cycle(streak=3))
    assert len(rows) == 1
    r = rows[0]
    assert r["asset_id"] == "strategy_holdings"
    assert r["latest_date"] == "2026-10-20"
    assert r["pipeline"] == "策略持仓补数管道"
    assert r["expected_latest"] == "2026-12-18"
    assert "补数" in r["reason"]
    assert r["unresolved_streak"] == 3


def test_run_cycle_annotates_and_counts_streak(tmp_path, monkeypatch):
    """端到端: run_cycle 真跑, 注入外部数据源造持续僵尸态 → 标注 + 轮次累计。"""
    import paths
    from reliability import freshness, heal

    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(heal, "ASSET_HEAL_PLAN", {})  # 外部动作配置: 不触发真实自愈
    finding = {"kind": "stale_asset", "severity": "warning",
               "asset_id": "strategy_holdings", "name": "策略持仓",
               "status": "stale", "stale_policy": "heal",
               "latest_date": "2026-10-20", "expected_latest": "2026-12-18"}
    monkeypatch.setattr(heal, "inspect", lambda now=None, calendar=None: [finding])
    post = {"items": [{"asset_id": "strategy_holdings", "status": "stale",
                       "latest_date": "2026-10-20", "expected_latest": "2026-12-18"}]}
    monkeypatch.setattr(freshness, "status_summary",
                        lambda now=None, calendar=None: dict(post))

    cycle = None
    for i in range(4):
        cycle = heal.run_cycle(now=NOW + timedelta(hours=i))
    assert cycle["still_affected"] == ["strategy_holdings"]
    assert cycle["unresolved_streak"]["strategy_holdings"] >= 4
    d = cycle["still_details"][0]
    assert d["latest_date"] == "2026-10-20"
    assert d["pipeline"] == "策略持仓补数管道"
    assert d["expected_latest"] == "2026-12-18"
