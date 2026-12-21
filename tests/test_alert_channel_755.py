#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-755-O01 告警通道自身可观测 + cycle_id 关联 — 先红后绿判据 (TC-755-O-01/02)。

只 mock 外部边界 feishu_push.FeishuPusher; dispatch_health_cycle / run_cycle 真跑。
"""
import logging
from datetime import datetime, timedelta
from unittest.mock import patch

WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/PLACEHOLDER-755-O01"


def _cycle(cycle_id="cyc-FIXED-755"):
    return {
        "cycle_id": cycle_id,
        "healthy": False,
        "findings": [{
            "kind": "stale_asset", "severity": "warning",
            "asset_id": "strategy_holdings", "name": "策略持仓",
            "status": "stale", "stale_policy": "heal",
            "latest_date": "2026-10-20", "expected_latest": "2026-12-18",
        }],
        "findings_count": 1, "heal_attempted": 0, "heal_ok": 0, "heal_failed": 0,
        "resolved": 0, "still_affected": ["strategy_holdings"],
        "still_details": [], "unresolved_streak": {"strategy_holdings": 1},
        "heal_applied": False, "applied": [],
    }


class _RecordingPusher:
    sent = []

    def __init__(self, webhook):
        self.webhook = webhook

    def send_text(self, text):
        _RecordingPusher.sent.append(text)
        return True


def _setup(monkeypatch, tmp_path, hook=""):
    import paths
    from config import settings
    from reliability import alerts
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "FEISHU_WEBHOOK_URL", hook)
    alerts.reset_cooldown()
    alerts.reset_channel_state()
    _RecordingPusher.sent = []
    return alerts


def _fault_events(*cycle_ids):
    """只取本用例自己 cycle_id 的故障事件 (会话级 DB 共享, 按 cycle_id 归属, 避免跨用例串扰)。"""
    import events
    rows = [r for r in events.EventEngine(db_store=True).delivery_log(limit=200)
            if r.get("channel") == "alert_channel_fault"]
    if cycle_ids:
        rows = [r for r in rows
                if any(c and c in (r.get("title") or "") for c in cycle_ids)]
    return rows


def _clear_fault_events():
    """清掉本类事件 (会话共享 DB), 保证用例互不污染。"""
    import db
    conn = db.get_conn()
    try:
        conn.execute("DELETE FROM event_delivery_log WHERE channel='alert_channel_fault'")
        conn.commit()
    finally:
        conn.close()


def test_cycle_id_propagates_from_heal_to_alert_logs(tmp_path, monkeypatch, caplog):
    """判据②: 同一轮巡检的 heal 日志与 alerts 日志带同一个 cycle_id, 可 grep 关联。"""
    from datetime import datetime as _dt
    from reliability import freshness, heal
    alerts = _setup(monkeypatch, tmp_path, hook="")
    monkeypatch.setattr(heal, "ASSET_HEAL_PLAN", {})
    finding = {"kind": "stale_asset", "severity": "warning",
               "asset_id": "strategy_holdings", "name": "策略持仓",
               "status": "stale", "stale_policy": "heal",
               "latest_date": "2026-10-20", "expected_latest": "2026-12-18"}
    monkeypatch.setattr(heal, "inspect", lambda now=None, calendar=None: [finding])
    post = {"items": [{"asset_id": "strategy_holdings", "status": "stale",
                       "latest_date": "2026-10-20", "expected_latest": "2026-12-18"}]}
    monkeypatch.setattr(freshness, "status_summary", lambda now=None, calendar=None: dict(post))

    with caplog.at_level(logging.DEBUG, logger="reliability"):
        cycle = heal.run_cycle(now=_dt(2026, 12, 18, 10, 0, 0), cycle_id="cyc-TEST-755")
        assert cycle["cycle_id"] == "cyc-TEST-755"
        alerts.dispatch_health_cycle(cycle, "unit detail")

    heal_msgs = [r.getMessage() for r in caplog.records if r.name == "reliability.heal"]
    alert_msgs = [r.getMessage() for r in caplog.records if r.name == "reliability.alerts"]
    assert any("cyc-TEST-755" in m for m in heal_msgs), heal_msgs
    assert any("cyc-TEST-755" in m for m in alert_msgs), alert_msgs


def test_run_cycle_generates_unique_cycle_id(tmp_path, monkeypatch):
    from reliability import freshness, heal
    _setup(monkeypatch, tmp_path, hook="")
    monkeypatch.setattr(heal, "ASSET_HEAL_PLAN", {})
    monkeypatch.setattr(heal, "inspect", lambda now=None, calendar=None: [])
    monkeypatch.setattr(freshness, "status_summary",
                        lambda now=None, calendar=None: {"items": []})
    c1 = heal.run_cycle(now=datetime(2026, 12, 18, 10, 0, 0))
    c2 = heal.run_cycle(now=datetime(2026, 12, 18, 10, 5, 0))
    assert c1.get("cycle_id") and c2.get("cycle_id")
    assert c1["cycle_id"] != c2["cycle_id"], "每轮巡检应生成唯一 cycle_id"


def test_channel_fault_after_consecutive_zero_rounds(tmp_path, monkeypatch, caplog):
    """判据①(负向): 分级>0 且送达=0 持续 N 轮 → 触发「告警通道故障」事件; 未达阈值不误报。"""
    import db
    db.init_db()
    db.migrate()
    _clear_fault_events()
    alerts = _setup(monkeypatch, tmp_path, hook="")
    n = alerts.ALERT_CHANNEL_FAILURE_ROUNDS
    assert isinstance(n, int) and n >= 2
    t0 = datetime(2026, 12, 18, 10, 0, 0)
    for i in range(n - 1):
        alerts.dispatch_health_cycle(_cycle(f"cyc-zero-{i}"), "d",
                                     now=t0 + timedelta(minutes=i))
    assert not _fault_events(), "未达阈值不得误报告警通道故障"
    with caplog.at_level(logging.CRITICAL, logger="reliability.alerts"):
        alerts.dispatch_health_cycle(_cycle("cyc-zero-hit"), "d",
                                     now=t0 + timedelta(minutes=n))
    hits = _fault_events()
    assert hits, "分级>0 且送达=0 连续 N 轮应触发告警通道故障事件"
    assert "告警通道故障" in (hits[0].get("title") or "")
    assert any("告警通道故障" in r.getMessage() for r in caplog.records)
    assert any("cyc-zero-hit" in r.getMessage() for r in caplog.records)


def test_channel_fault_after_24h_zero_delivery(tmp_path, monkeypatch):
    """判据①: 连续 24h 无成功送达且存在分级告警 → 触发告警通道故障。"""
    import db
    db.init_db()
    db.migrate()
    _clear_fault_events()
    alerts = _setup(monkeypatch, tmp_path, hook="")
    assert alerts.ALERT_CHANNEL_FAILURE_SECONDS == 24 * 3600
    t0 = datetime(2026, 12, 18, 10, 0, 0)
    alerts.dispatch_health_cycle(_cycle("cyc-h0"), "d", now=t0)
    assert not _fault_events()
    alerts.dispatch_health_cycle(_cycle("cyc-h1"), "d", now=t0 + timedelta(hours=25))
    assert _fault_events(), "24h 持续零送达应触发告警通道故障事件"


def test_channel_state_resets_after_successful_delivery(tmp_path, monkeypatch):
    from config import settings
    alerts = _setup(monkeypatch, tmp_path, hook="")
    t0 = datetime(2026, 12, 18, 10, 0, 0)
    alerts.dispatch_health_cycle(_cycle("cyc-a"), "d", now=t0)
    alerts.dispatch_health_cycle(_cycle("cyc-b"), "d", now=t0 + timedelta(minutes=1))
    assert alerts.channel_state().get("zero_rounds") == 2
    monkeypatch.setattr(settings, "FEISHU_WEBHOOK_URL", WEBHOOK)
    with patch("feishu_push.FeishuPusher", _RecordingPusher):
        sent = alerts.dispatch_health_cycle(_cycle("cyc-c"), "d", now=t0 + timedelta(minutes=2))
    assert sent >= 1
    st = alerts.channel_state()
    assert st.get("zero_rounds") == 0
    assert not st.get("fault_reported")
