#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-750-O01 告警送达闭环 — 先红后绿判据 (TC-750-O-01/02/03)。

纪律:
- 只 mock 外部边界 feishu_push.FeishuPusher (不触网);
- send_alert / grade_health_cycle / dispatch_health_cycle 全部真跑;
- 不配置任何真实 webhook, 测试 URL 为占位串。
"""
import json
import logging
from unittest.mock import patch

import pytest

# 占位 URL: 仅用于断言"适配器取到了配置", 绝不会真实请求 (Pusher 被替换)
_TEST_HOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/PLACEHOLDER-750-O01"


def _cycle():
    """一条会触发 still 告警的巡检摘要 (与真实 run_cycle 结构一致)。"""
    return {
        "healthy": False,
        "findings": [{
            "kind": "stale_asset", "severity": "warning",
            "asset_id": "strategy_holdings", "name": "策略持仓",
            "status": "stale", "stale_policy": "heal",
            "latest_date": "2026-10-20", "expected_latest": "2026-12-18",
        }],
        "findings_count": 1,
        "heal_attempted": 2, "heal_ok": 2, "heal_failed": 0, "resolved": 0,
        "still_affected": ["strategy_holdings"],
        "still_details": [{
            "asset_id": "strategy_holdings", "name": "策略持仓",
            "latest_date": "2026-10-20", "expected_latest": "2026-12-18",
            "pipeline": "策略持仓补数管道",
            "reason": "自愈动作已完成但复检仍 stale: 上游缺 12 月数据, 需补数",
            "unresolved_streak": 1,
        }],
        "unresolved_streak": {"strategy_holdings": 1},
        "heal_applied": False, "applied": [],
    }


class _RecordingPusher:
    """外部边界替身: 记录送达文本, 恒定返回成功。"""
    sent = []

    def __init__(self, webhook):
        self.webhook = webhook

    def send_text(self, text):
        _RecordingPusher.sent.append((self.webhook, text))
        return True


@pytest.fixture(autouse=True)
def _isolate_alert_state():
    """用例间隔离冷却窗口与送达记录 (新 API: reset_cooldown)。"""
    from reliability import alerts
    if hasattr(alerts, "reset_cooldown"):  # 红阶段兼容: 让具体断言先暴露
        alerts.reset_cooldown()
    _RecordingPusher.sent = []
    yield
    if hasattr(alerts, "reset_cooldown"):
        alerts.reset_cooldown()
    _RecordingPusher.sent = []


def _set_env(monkeypatch, tmp_path, hook):
    """把两个 webhook 载体都指向测试隔离目录。"""
    import paths
    from config import settings
    monkeypatch.setattr(paths, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "FEISHU_WEBHOOK_URL", hook)


def test_webhook_source_single_adapter(tmp_path, monkeypatch):
    """判据②: 两载体收敛到一处适配器; settings 为事实源, json 为兼容回退。"""
    import inspect
    from reliability import alerts

    src = inspect.getsource(alerts)
    assert src.count("FEISHU_WEBHOOK_URL") == 1, "配置字段只允许适配器一处读取"
    assert src.count("feishu_config.json") == 1, "兼容文件只允许适配器一处读取"

    _set_env(monkeypatch, tmp_path, _TEST_HOOK)
    assert alerts._resolve_webhook() == _TEST_HOOK, "settings 应为唯一事实源"

    from config import settings
    monkeypatch.setattr(settings, "FEISHU_WEBHOOK_URL", "")
    with open(tmp_path / "feishu_config.json", "w", encoding="utf-8") as f:
        json.dump({"webhook_url": _TEST_HOOK, "enabled": True}, f)
    assert alerts._resolve_webhook() == _TEST_HOOK, "json 应为兼容回退"


def test_dispatch_first_round_sent_ge_1(tmp_path, monkeypatch, caplog):
    """判据①: 注入测试 webhook + mock 外部 Pusher → 首轮 sent>=1, 日志'送达 N 条'。"""
    _set_env(monkeypatch, tmp_path, _TEST_HOOK)
    from reliability import alerts
    with patch("feishu_push.FeishuPusher", _RecordingPusher), \
         caplog.at_level(logging.INFO, logger="reliability.alerts"):
        sent = alerts.dispatch_health_cycle(_cycle(), "TC-750-O-01")
    assert sent >= 1, f"首轮应送达>=1, 实际 {sent}"
    infos = [r.getMessage() for r in caplog.records if r.levelno == logging.INFO]
    assert any("送达" in m and str(sent) in m for m in infos), infos
    assert _RecordingPusher.sent, "FeishuPusher 应收到送达文本"
    assert any("策略持仓" in text for _, text in _RecordingPusher.sent), "送达文本应含资产名 (O02-②)"


def test_empty_webhook_fail_loud_warning(tmp_path, monkeypatch, caplog):
    """判据④(负向): 清空 webhook → WARNING'告警通道未配置', 不得再 INFO'送达 0 条'。"""
    _set_env(monkeypatch, tmp_path, "")
    from reliability import alerts
    with caplog.at_level(logging.DEBUG, logger="reliability.alerts"):
        sent = alerts.dispatch_health_cycle(_cycle(), "TC-750-O-02")
    assert sent == 0
    msgs = [r.getMessage() for r in caplog.records]
    warns = [m for m in msgs if "告警通道未配置" in m]
    assert warns, f"期望 WARNING '告警通道未配置', 实际: {msgs}"
    assert not [m for m in msgs if "送达 0 条" in m], "不得再静默 INFO 送达 0 条"


def test_delivery_record_queryable(tmp_path, monkeypatch):
    """判据③: 送达结果落 event_delivery_log, GET /api/alerts/history 同源可查。"""
    import db
    import events
    db.init_db()
    db.migrate()
    _set_env(monkeypatch, tmp_path, _TEST_HOOK)
    from reliability import alerts
    with patch("feishu_push.FeishuPusher", _RecordingPusher):
        sent = alerts.dispatch_health_cycle(_cycle(), "TC-750-O-03")
    assert sent >= 1
    log = events.EventEngine(db_store=True).delivery_log(limit=20)
    hits = [r for r in log if r.get("channel") == "feishu_alert"]
    assert hits, f"event_delivery_log 未见飞书送达记录: {log}"
    assert "策略持仓" in (hits[0].get("title") or "")


def test_cooldown_retained_and_testable(tmp_path, monkeypatch):
    """判据④(可测): 冷却期去重保留; reset_cooldown 后可复测首轮。"""
    _set_env(monkeypatch, tmp_path, _TEST_HOOK)
    from reliability import alerts
    with patch("feishu_push.FeishuPusher", _RecordingPusher):
        first = alerts.send_alert("warning", "health", "重复标题", "m1")
        second = alerts.send_alert("warning", "health", "重复标题", "m2")
    assert (first, second) == (True, False)
    alerts.reset_cooldown()
    with patch("feishu_push.FeishuPusher", _RecordingPusher):
        third = alerts.send_alert("warning", "health", "重复标题", "m3")
    assert third is True
