#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.27 (FR-7): 健康与告警 — 交易日历健康项 / 通知铃铛系统通知 / 失败率口径。"""
import asyncio
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def test_health_detail_exposes_trading_calendar():
    src = _read("backend/api/v1/system.py")
    assert 'result["trading_calendar"]' in src
    assert "import trading_calendar" in src
    # 前端健康摘要需展示日历项
    fe = _read("frontend/js/components/system/view-part2b.js")
    assert "healthDetail.trading_calendar" in fe
    assert "交易日历" in fe


def test_trading_calendar_status_shape(tmp_path, monkeypatch):
    import trading_calendar as tc
    monkeypatch.setattr(tc, "_cache_dir", lambda: str(tmp_path))
    monkeypatch.setattr(tc, "_fetch_from_sources", lambda year: (set(), ""))
    tc._mem.clear()
    try:
        st = tc.status()
        assert set(("cache_dir", "loaded_years", "disk_years", "degraded")) <= set(st)
    finally:
        tc._mem.clear()


def test_log_system_notice_roundtrip(tmp_path, monkeypatch):
    import db
    monkeypatch.setattr(db, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(db, "DB_FILE", str(tmp_path / "app.db"))
    assert db.init_db() is True
    db.migrate()  # 事件引擎表由增量迁移建立(与 main 启动路径一致)
    import events
    assert events.log_system_notice("夜间任务 0 行", "目标日 2026-11-30 持仓行数=0", ok=False) is True
    log = events.EventEngine(db_store=True).delivery_log(limit=5)
    assert any(r.get("event_type") == "system_notice" for r in log)
    row = [r for r in log if r.get("event_type") == "system_notice"][0]
    assert row.get("user") in (None, "")
    assert "0 行" in (row.get("title") or "")


def test_system_notice_visible_in_bell_for_non_admin(monkeypatch):
    import api.v1.alerts as A

    class _Eng:
        def __init__(self, *a, **k):
            pass

        def delivery_log(self, limit=50):
            return [
                {"user": "admin", "title": "仅管理员"},
                {"user": None, "title": "系统通知"},
            ]

    monkeypatch.setattr("events.EventEngine", _Eng)
    res = asyncio.run(A.history(limit=8, user={"username": "guest", "role": "guest"}))
    titles = [r["title"] for r in res["history"]]
    assert "系统通知" in titles
    assert "仅管理员" not in titles


def test_failure_rate_source_guard():
    tasks = _read("backend/scheduler/_strategy_tasks.py")
    # 补齐失败/0 行均写通知铃铛
    assert "_alert_bell" in tasks
    # 非交易日跳过发生在统计/记录之前(不拉低成功率)
    skip_idx = tasks.find("非交易日(")
    record_idx = tasks.find('_record_task_run("strategy_run"')
    assert 0 <= skip_idx < record_idx, "非交易日跳过必须在记录任务结果之前"
